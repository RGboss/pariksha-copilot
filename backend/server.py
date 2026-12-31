"""
Government Exam Preparation Platform - Unified FastAPI Application Server
With Full User Authentication, Account Creation & Isolated User Data
"""
import os
import shutil
import uuid
import json
import time
import logging
import urllib.parse
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import IntegrityError

# Load environment
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(dotenv_path=ENV_PATH, override=True)

from backend.db_models import (
    SessionLocal, User, Document as DocModel, StudyPlan as PlanModel,
    ChatHistory as ChatModel, UserSession,
    Flashcard, Quiz, QuizAttempt, StudyTask,
    hash_password, verify_password, create_user_session,
    get_user_from_token, delete_user_session, seed_demo_user, init_db,
    normalize_target_exams
)
from backend.chroma_rag import (
    rag_service, compute_file_hash,
    set_request_api_key, reset_request_api_key, get_request_api_key, get_effective_api_key
)
from backend.flashcards_service import (
    generate_flashcards_from_doc, review_flashcard, get_user_flashcards
)
from backend.quiz_service import (
    generate_quiz_from_doc, submit_quiz_attempt, get_user_quizzes
)
from backend.planner_service import (
    create_task, get_tasks, toggle_task, delete_task, get_planner_stats
)
from backend.daily_service import (
    get_daily_plan as build_daily_plan,
    set_session_progress,
    get_daily_news,
    get_daily_deadlines,
    create_deadline,
    delete_deadline,
)

_RESERVED_LOG_ATTRS = {
    "args", "asctime", "created", "exc_info", "exc_text", "filename",
    "funcName", "levelname", "levelno", "lineno", "module", "msecs",
    "message", "msg", "name", "pathname", "process", "processName",
    "relativeCreated", "stack_info", "thread", "threadName", "taskName",
}


class JsonLogFormatter(logging.Formatter):
    """Formats log records as single-line structured JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _RESERVED_LOG_ATTRS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def _configure_logging() -> logging.Logger:
    logger = logging.getLogger("pariksha")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)
    logger.propagate = False
    return logger


logger = _configure_logging()

app = FastAPI(
    title="Government Exam Preparation Platform & AI Tutor",
    version="2.3.0",
    description="Full-stack AI platform with PostgreSQL, Multi-Model Selection, PyMuPDF Analysis, and Token-Optimized ChromaDB RAG."
)

@app.on_event("startup")
def on_startup():
    """Ensure database schema is verified and seeded on application startup."""
    init_db()
    logger.info("application_startup", extra={"event": "startup"})

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def structured_request_logging(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    started = time.perf_counter()

    # Resolve a per-request Gemini API key (BYOK header or saved user setting).
    header_key = (
        request.headers.get("X-Gemini-Api-Key")
        or request.headers.get("X-Google-Api-Key")
        or ""
    ).strip()
    key_source = "header" if header_key else None
    if not header_key:
        token_value = None
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token_value = auth_header.split(" ", 1)[1].strip()
        if not token_value:
            token_value = request.query_params.get("token")
        if token_value:
            try:
                user_for_key = get_user_from_token(token_value)
                if user_for_key and getattr(user_for_key, "gemini_api_key", None):
                    header_key = user_for_key.gemini_api_key.strip()
                    key_source = "user_setting" if header_key else None
            except Exception:
                pass
    if not header_key:
        key_source = "server" if get_effective_api_key() else "none"
    request.state.gemini_key_source = key_source
    key_ctx_token = set_request_api_key(header_key)

    try:
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            logger.exception(
                "request_failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": duration_ms,
                },
            )
            raise
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response
    finally:
        reset_request_api_key(key_ctx_token)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "unhandled_exception",
        extra={"method": request.method, "path": request.url.path},
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again later."},
    )

@app.get("/health")
def root_health():
    """Root health check endpoint for Docker container healthchecks."""
    return {"status": "healthy"}

@app.get("/api/health")
def health_check():
    """Health check endpoint for platform monitoring."""
    return {"status": "ok", "app": "pariksha-copilot", "version": "2.3.0"}

APP_DEBUG_APK_CANDIDATES = [
    os.path.join(BASE_DIR, "android-app", "app", "build", "outputs", "apk", "debug", "app-debug.apk"),
    os.path.join(BASE_DIR, "release", "app-debug.apk"),
    os.path.join(BASE_DIR, "app-debug.apk"),
    os.path.join(BASE_DIR, "release", "pariksha-copilot.apk"),
]

RELEASE_APK_CANDIDATES = [
    os.path.join(BASE_DIR, "release", "pariksha-copilot.apk"),
    *APP_DEBUG_APK_CANDIDATES,
]


def _serve_apk(candidates: List[str]) -> FileResponse:
    for apk_path in candidates:
        if os.path.exists(apk_path):
            return FileResponse(
                path=apk_path,
                filename="pariksha-copilot.apk",
                media_type="application/vnd.android.package-archive",
            )
    raise HTTPException(status_code=404, detail="Android APK not found on server")


@app.get("/download/app-debug.apk")
def download_android_apk():
    """Serves the debug APK, falling back to the release APK when missing."""
    return _serve_apk(APP_DEBUG_APK_CANDIDATES)


@app.get("/api/download/apk")
def download_latest_apk():
    """Serves the latest Pariksha Copilot Android APK for mobile devices."""
    return _serve_apk(RELEASE_APK_CANDIDATES)

UPLOADS_DIR = os.environ.get("UPLOAD_DIR", os.path.join(BASE_DIR, "uploads"))
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Mount uploads directory for static file access
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

# Load curriculum and question banks for progressive learning
CURRICULUM_PATH = os.path.join(BASE_DIR, "data", "curriculum.json")
CURRICULUM = {"stages": []}
if os.path.exists(CURRICULUM_PATH):
    try:
        with open(CURRICULUM_PATH, "r", encoding="utf-8") as f:
            CURRICULUM = json.load(f)
    except Exception as e:
        print(f"[Server] Warning reading curriculum.json: {e}")

QUESTION_BANK_PATH = os.path.join(BASE_DIR, "data", "extracted_qas.json")
QUESTION_BANK = []
if os.path.exists(QUESTION_BANK_PATH):
    try:
        with open(QUESTION_BANK_PATH, "r", encoding="utf-8") as f:
            QUESTION_BANK = json.load(f)
    except Exception as e:
        print(f"[Server] Warning reading extracted_qas.json: {e}")

# ==============================================================
# PYDANTIC SCHEMAS
# ==============================================================

class SignupRequest(BaseModel):
    name: str
    email: str
    password: str
    target_exam: Optional[str] = "SEBI Grade A (IT Stream)"
    target_exams: Optional[List[str]] = None
    gemini_api_key: Optional[str] = None

    @field_validator("target_exams", mode="before")
    @classmethod
    def parse_target_exams(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

class LoginRequest(BaseModel):
    email: str
    password: str

class StrategyRequest(BaseModel):
    exam_name: str
    daily_hours: float = 4.0
    prep_level: str = "Intermediate"
    model: Optional[str] = None

class ChatRequest(BaseModel):
    mode: str = "document"  # "document" or "general"
    document_id: Optional[str] = None
    category: Optional[str] = None
    query: Optional[str] = None
    message: Optional[str] = None
    model: Optional[str] = None

    def get_query_text(self) -> str:
        return (self.query or self.message or "").strip()

class UserUpdateRequest(BaseModel):
    name: Optional[str] = None
    target_exam: Optional[str] = None
    target_exams: Optional[List[str]] = None
    preferred_model: Optional[str] = None
    gemini_api_key: Optional[str] = None

    @field_validator("target_exams", mode="before")
    @classmethod
    def parse_target_exams(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

class ApiKeyUpdate(BaseModel):
    api_key: str

class GenerateFlashcardsRequest(BaseModel):
    document_id: Optional[str] = None
    topic: Optional[str] = None
    count: Optional[int] = Field(default=5, ge=1, le=50)
    category: Optional[str] = "High-Yield Facts"

class ReviewFlashcardRequest(BaseModel):
    rating: Literal["again", "hard", "good", "easy"]

class GenerateQuizRequest(BaseModel):
    document_id: Optional[str] = None
    topic: Optional[str] = None
    exam_name: Optional[str] = "Competitive Exam"
    question_count: Optional[int] = Field(default=5, ge=1, le=50)

class SubmitQuizRequest(BaseModel):
    answers: Dict[str, int]
    time_spent_seconds: Optional[int] = Field(default=0, ge=0)

class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = ""
    category: Optional[str] = "Revision"
    priority: Optional[str] = "High"
    due_date: Optional[str] = None

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return value
        try:
            datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("due_date must be a valid ISO 8601 date or datetime") from exc
        return value.strip()

class DailyProgressRequest(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=120)
    completed: bool = True
    date: Optional[str] = None

class CreateDeadlineRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    deadline_date: str = Field(..., min_length=8, max_length=40)
    exam_name: Optional[str] = "General"
    description: Optional[str] = ""
    category: Optional[str] = "Custom"

    @field_validator("deadline_date")
    @classmethod
    def validate_deadline_date(cls, value: str) -> str:
        raw = value.strip()
        if not raw:
            raise ValueError("deadline_date is required")
        try:
            datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            try:
                datetime.strptime(raw[:10], "%Y-%m-%d")
            except ValueError as exc:
                raise ValueError("deadline_date must be a valid ISO 8601 date") from exc
        return raw

# ==============================================================
# AUTHENTICATION DEPENDENCY & HELPERS
# ==============================================================

def get_current_user(request: Request) -> User:
    """Extracts bearer session token and validates user session."""
    auth_header = request.headers.get("Authorization")
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    if not token:
        token = request.query_params.get("token")

    if token:
        user = get_user_from_token(token)
        if user:
            return user

    raise HTTPException(status_code=401, detail="Authentication required. Please sign in.")

def get_optional_user(request: Request) -> Optional[User]:
    """Tolerant user extractor for public endpoints."""
    try:
        return get_current_user(request)
    except Exception:
        return None

# ==============================================================
# AUTHENTICATION & ACCOUNT ENDPOINTS
# ==============================================================

@app.post("/api/auth/signup")
def signup(req: SignupRequest):
    session = SessionLocal()
    try:
        email = req.email.strip().lower()
        if not email or "@" not in email or "." not in email:
            raise HTTPException(status_code=400, detail="Please enter a valid email address.")
        if len(req.password) < 6:
            raise HTTPException(status_code=400, detail="Password must be at least 6 characters long.")

        existing = session.query(User).filter(User.email == email).first()
        if existing:
            raise HTTPException(status_code=400, detail="An account with this email already exists.")

        pw_hash, salt = hash_password(req.password)
        selected_exams = normalize_target_exams(req.target_exams)
        if not selected_exams:
            selected_exams = normalize_target_exams(req.target_exam) or ["SEBI Grade A (IT Stream)"]
        new_user = User(
            id=str(uuid.uuid4()),
            name=req.name.strip() or "Aspirant",
            email=email,
            password_hash=pw_hash,
            salt=salt,
            target_exam=", ".join(selected_exams),
            gemini_api_key=(req.gemini_api_key or "").strip() or None
        )
        session.add(new_user)
        session.commit()
        session.refresh(new_user)
        user_dict = new_user.to_dict()

        token = create_user_session(new_user.id, session=session)
        return {
            "token": token,
            "user": user_dict
        }
    except IntegrityError:
        session.rollback()
        logger.warning(
            "signup_integrity_conflict",
            extra={"event": "signup_duplicate_email", "email": req.email.strip().lower()},
        )
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    finally:
        session.close()

@app.post("/api/auth/login")
def login(req: LoginRequest):
    session = SessionLocal()
    try:
        email = req.email.strip().lower()
        user = session.query(User).filter(User.email == email).first()
        if not user or not user.password_hash or not user.salt:
            raise HTTPException(status_code=401, detail="Invalid email or password.")

        if not verify_password(req.password, user.salt, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password.")

        user_dict = user.to_dict()
        token = create_user_session(user.id, session=session)
        return {
            "token": token,
            "user": user_dict
        }
    finally:
        session.close()

@app.post("/api/auth/logout")
def logout(request: Request):
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        delete_user_session(token)
    return {"status": "logged_out"}

@app.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {"user": current_user.to_dict()}

@app.get("/api/user")
def get_user_profile(current_user: User = Depends(get_current_user)):
    return current_user.to_dict()

@app.put("/api/user")
def update_user_profile(req: UserUpdateRequest, current_user: User = Depends(get_current_user)):
    session = SessionLocal()
    try:
        user = session.query(User).filter(User.id == current_user.id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        if req.name:
            user.name = req.name.strip()
        if req.target_exams is not None:
            selected_exams = normalize_target_exams(req.target_exams)
            if selected_exams:
                user.target_exam = ", ".join(selected_exams)
        elif req.target_exam:
            selected_exams = normalize_target_exams(req.target_exam)
            user.target_exam = ", ".join(selected_exams) if selected_exams else req.target_exam.strip()
        if req.preferred_model:
            user.preferred_model = req.preferred_model.strip()
        if req.gemini_api_key is not None:
            cleaned_key = req.gemini_api_key.strip()
            user.gemini_api_key = cleaned_key or None
        session.commit()
        session.refresh(user)
        return user.to_dict()
    finally:
        session.close()

# ==============================================================
# EXAM STRATEGY AI AGENT (USER-ISOLATED)
# ==============================================================

@app.post("/api/strategy/generate")
def generate_strategy(req: StrategyRequest, current_user: User = Depends(get_current_user)):
    session = SessionLocal()
    try:
        selected_model = req.model or getattr(current_user, "preferred_model", None) or "gemini-2.5-flash"
        strategy_md = rag_service.generate_exam_strategy(
            exam_name=req.exam_name,
            daily_hours=req.daily_hours,
            prep_level=req.prep_level,
            model=selected_model
        )

        plan = PlanModel(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            exam_name=req.exam_name,
            daily_hours=req.daily_hours,
            prep_level=req.prep_level,
            strategy_markdown=strategy_md
        )
        session.add(plan)
        session.commit()
        session.refresh(plan)
        return plan.to_dict()
    finally:
        session.close()

@app.get("/api/strategy/history")
def get_strategy_history(current_user: User = Depends(get_current_user)):
    session = SessionLocal()
    try:
        plans = session.query(PlanModel).filter(
            PlanModel.user_id == current_user.id
        ).order_by(PlanModel.created_at.desc()).limit(10).all()
        return [p.to_dict() for p in plans]
    finally:
        session.close()

# ==============================================================
# PDF RESOURCE MANAGER & EMBEDDED VIEWER (USER-ISOLATED)
# ==============================================================

@app.get("/api/documents")
def list_documents(
    category: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    session = SessionLocal()
    try:
        query = session.query(DocModel).filter(DocModel.user_id == current_user.id)
        if category and category != "all":
            query = query.filter(DocModel.category == category)
        if search:
            query = query.filter(DocModel.original_filename.ilike(f"%{search}%"))
        docs = query.order_by(DocModel.uploaded_at.desc()).all()
        return {"documents": [d.to_dict() for d in docs], "total": len(docs)}
    finally:
        session.close()

@app.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form("Study Material"),
    current_user: User = Depends(get_current_user)
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    session = SessionLocal()
    try:
        doc_id = str(uuid.uuid4())
        safe_filename = f"{doc_id[:8]}_{file.filename.replace(' ', '_')}"
        safe_category = category.replace(" ", "_").replace("/", "_")

        user_upload_dir = os.path.join(UPLOADS_DIR, current_user.id, safe_category)
        os.makedirs(user_upload_dir, exist_ok=True)
        file_dest = os.path.join(user_upload_dir, safe_filename)

        with open(file_dest, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = os.path.getsize(file_dest)
        file_hash = compute_file_hash(file_dest)

        # Index in ChromaDB with user isolation and deep PyMuPDF analysis
        index_res = rag_service.index_document(
            doc_id=doc_id,
            file_path=file_dest,
            category=category,
            original_filename=file.filename,
            user_id=current_user.id
        )

        page_count = index_res.get("page_count", 1) or 1
        chunk_count = index_res.get("chunk_count", 0)
        toc_json = json.dumps(index_res.get("toc", []))
        extracted_chars = index_res.get("total_chars", 0)

        # Auto-generate Quick Summary
        selected_model = getattr(current_user, "preferred_model", None) or "gemini-2.5-flash"
        summary = rag_service.generate_quick_summary(
            file_path=file_dest,
            filename=file.filename,
            category=category,
            model=selected_model
        )

        doc = DocModel(
            id=doc_id,
            user_id=current_user.id,
            filename=safe_filename,
            original_filename=file.filename,
            file_path=file_dest,
            category=category,
            summary=summary,
            vector_collection_id="gov_exam_rag_docs",
            page_count=page_count,
            file_size=file_size,
            file_hash=file_hash,
            toc_json=toc_json,
            chunk_count=chunk_count,
            extracted_chars=extracted_chars
        )
        session.add(doc)
        session.commit()
        session.refresh(doc)
        return doc.to_dict()
    finally:
        session.close()

@app.get("/api/documents/{doc_id}/raw")
def get_document_raw(doc_id: str, request: Request):
    # Allow token from query param or header for <iframe> embedded viewers
    token = request.query_params.get("token")
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1].strip()

    user = get_user_from_token(token) if token else None
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized.")

    session = SessionLocal()
    try:
        doc = session.query(DocModel).filter(
            DocModel.id == doc_id,
            DocModel.user_id == user.id
        ).first()
        if not doc or not os.path.exists(doc.file_path):
            raise HTTPException(status_code=404, detail="Document file not found.")
        
        encoded_filename = urllib.parse.quote(doc.original_filename)
        return FileResponse(
            path=doc.file_path,
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename*=UTF-8''{encoded_filename}"}
        )
    finally:
        session.close()

@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str, current_user: User = Depends(get_current_user)):
    session = SessionLocal()
    try:
        doc = session.query(DocModel).filter(
            DocModel.id == doc_id,
            DocModel.user_id == current_user.id
        ).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")

        # 1. Delete physical file from disk
        if os.path.exists(doc.file_path):
            try:
                os.remove(doc.file_path)
            except Exception as e:
                print(f"[Server] Warning removing file {doc.file_path}: {e}")

        # 2. Purge vector chunks from ChromaDB
        rag_service.delete_document_vectors(doc_id)

        # 3. Delete database record
        session.delete(doc)
        session.commit()
        return {"status": "success", "deleted_id": doc_id}
    finally:
        session.close()

# ==============================================================
# WORKSPACE PDF SCANNER & 1-CLICK IMPORTER
# ==============================================================

@app.get("/api/documents/workspace-available")
def get_available_workspace_pdfs(current_user: User = Depends(get_current_user)):
    workspace_root = os.path.dirname(BASE_DIR)
    available = []
    
    for root, dirs, files in os.walk(workspace_root):
        if "prep_platform" in root or ".git" in root or "node_modules" in root:
            continue
        for f in files:
            if f.lower().endswith(".pdf"):
                full_path = os.path.join(root, f)
                rel_path = os.path.relpath(full_path, workspace_root)
                size_kb = round(os.path.getsize(full_path) / 1024, 1)

                cat = "Study Material"
                lower = f.lower()
                if "question" in lower or "mcq" in lower or "mock" in lower or "qna" in lower:
                    cat = "Question Bank"
                elif "syllabus" in lower or "strategy" in lower or "pattern" in lower:
                    cat = "Syllabus & Pattern"
                elif "previous" in lower or "pyq" in lower or "solved" in lower:
                    cat = "Previous Year Paper"

                available.append({
                    "filename": f,
                    "rel_path": rel_path,
                    "full_path": full_path,
                    "size_kb": size_kb,
                    "suggested_category": cat
                })

    return {"available": available, "total": len(available)}

@app.post("/api/documents/import-workspace")
async def import_workspace_document(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    content_type = request.headers.get("content-type", "")
    full_path = None
    category = "Study Material"

    if "application/json" in content_type:
        try:
            body = await request.json()
            full_path = body.get("full_path") or body.get("rel_path") or body.get("relative_path")
            category = body.get("category", "Study Material")
        except Exception:
            pass

    if not full_path:
        try:
            form = await request.form()
            full_path = form.get("full_path") or form.get("rel_path") or form.get("relative_path")
            category = form.get("category", "Study Material")
        except Exception:
            pass

    if not full_path:
        raise HTTPException(status_code=400, detail="Missing full_path or rel_path parameter.")

    workspace_root = os.path.dirname(BASE_DIR)
    if not os.path.isabs(full_path):
        full_path = os.path.abspath(os.path.join(workspace_root, full_path))

    if not os.path.exists(full_path) or not full_path.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail=f"Specified workspace file does not exist or is not a PDF: {full_path}")

    session = SessionLocal()
    try:
        filename = os.path.basename(full_path)
        doc_id = str(uuid.uuid4())
        safe_filename = f"{doc_id[:8]}_{filename.replace(' ', '_')}"
        safe_category = category.replace(" ", "_").replace("/", "_")

        user_upload_dir = os.path.join(UPLOADS_DIR, current_user.id, safe_category)
        os.makedirs(user_upload_dir, exist_ok=True)
        dest_path = os.path.join(user_upload_dir, safe_filename)

        shutil.copy2(full_path, dest_path)
        file_size = os.path.getsize(dest_path)
        file_hash = compute_file_hash(dest_path)

        # Index in ChromaDB with user isolation and deep PyMuPDF analysis
        index_res = rag_service.index_document(
            doc_id=doc_id,
            file_path=dest_path,
            category=category,
            original_filename=filename,
            user_id=current_user.id
        )

        page_count = index_res.get("page_count", 1) or 1
        chunk_count = index_res.get("chunk_count", 0)
        toc_json = json.dumps(index_res.get("toc", []))
        extracted_chars = index_res.get("total_chars", 0)

        selected_model = getattr(current_user, "preferred_model", None) or "gemini-2.5-flash"
        summary = rag_service.generate_quick_summary(
            file_path=dest_path,
            filename=filename,
            category=category,
            model=selected_model
        )

        doc = DocModel(
            id=doc_id,
            user_id=current_user.id,
            filename=safe_filename,
            original_filename=filename,
            file_path=dest_path,
            category=category,
            summary=summary,
            vector_collection_id="gov_exam_rag_docs",
            page_count=page_count,
            file_size=file_size,
            file_hash=file_hash,
            toc_json=toc_json,
            chunk_count=chunk_count,
            extracted_chars=extracted_chars
        )
        session.add(doc)
        session.commit()
        session.refresh(doc)
        return doc.to_dict()
    finally:
        session.close()

# ==============================================================
# RAG-POWERED AI CHATBOT (USER-ISOLATED)
# ==============================================================

@app.post("/api/chat")
def chat_with_ai(req: ChatRequest, current_user: User = Depends(get_current_user)):
    query_text = req.get_query_text()
    if not query_text:
        raise HTTPException(status_code=400, detail="Query or message is required.")

    session = SessionLocal()
    try:
        # Save user message
        user_msg = ChatModel(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            document_id=req.document_id,
            role="user",
            content=query_text
        )
        session.add(user_msg)
        session.commit()

        # Determine Model Preference
        selected_model = req.model or getattr(current_user, "preferred_model", None) or "gemini-2.5-flash"

        # Execute Query with User Scoping & Model Selection
        if req.mode == "general":
            res = rag_service.answer_general_mentor_query(query_text, model=selected_model)
        else:
            res = rag_service.answer_rag_query(
                query=query_text,
                doc_id=req.document_id,
                category=req.category,
                user_id=current_user.id,
                model=selected_model
            )

        token_usage = res.get("token_usage", {})
        total_tokens = token_usage.get("total_tokens", 0)

        # Save assistant message with citation metadata & token metrics
        assistant_msg = ChatModel(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            document_id=req.document_id,
            role="assistant",
            content=res["answer"],
            sources_json=json.dumps(res.get("sources", [])),
            model=res.get("model", selected_model),
            token_count=total_tokens
        )
        session.add(assistant_msg)
        session.commit()

        return {
            "answer": res["answer"],
            "response": res["answer"],
            "sources": res.get("sources", []),
            "model": res.get("model", selected_model),
            "token_usage": token_usage,
            "mode": req.mode
        }
    finally:
        session.close()

@app.get("/api/chat/history")
def get_chat_history(
    document_id: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    session = SessionLocal()
    try:
        query = session.query(ChatModel).filter(ChatModel.user_id == current_user.id)
        if document_id:
            query = query.filter(ChatModel.document_id == document_id)
        else:
            query = query.filter(ChatModel.document_id.is_(None))
        messages = query.order_by(ChatModel.timestamp.asc()).all()
        return {"messages": [m.to_dict() for m in messages]}
    finally:
        session.close()

@app.delete("/api/chat/history")
def clear_chat_history(
    document_id: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    session = SessionLocal()
    try:
        query = session.query(ChatModel).filter(ChatModel.user_id == current_user.id)
        if document_id:
            query = query.filter(ChatModel.document_id == document_id)
        else:
            query = query.filter(ChatModel.document_id.is_(None))
        query.delete(synchronize_session=False)
        session.commit()
        return {"status": "cleared"}
    finally:
        session.close()

# ==============================================================
# SETTINGS, MODELS & API KEY
# ==============================================================

@app.get("/api/models")
def get_available_models():
    """Returns supported AI models and token efficiency catalog."""
    return {
        "models": rag_service.get_supported_models(),
        "default": "gemini-2.5-flash"
    }

@app.get("/api/settings/status")
def get_settings_status(request: Request):
    active_key = get_effective_api_key()
    is_active = bool(active_key) and active_key != "YOUR_GEMINI_API_KEY_HERE" and len(active_key) > 10
    masked = f"{active_key[:6]}...{active_key[-4:]}" if active_key and len(active_key) > 10 else None
    key_source = getattr(request.state, "gemini_key_source", None) or ("server" if active_key else "none")
    server_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    user = get_optional_user(request)
    return {
        "gemini_api_configured": is_active,
        "masked_key": masked,
        "key_source": key_source,
        "using_personal_key": key_source in {"header", "user_setting"},
        "server_key_configured": bool(server_key) and server_key != "YOUR_GEMINI_API_KEY_HERE" and len(server_key) > 10,
        "embedding_model": rag_service.embedding_model,
        "chat_model": rag_service.active_chat_model,
        "candidate_models": rag_service.candidate_models,
        "target_exams": normalize_target_exams(user.target_exam) if user else [],
    }

@app.get("/api/settings")
def get_settings_compat(request: Request):
    """Compatibility settings endpoint returning AI status and profile exams."""
    return get_settings_status(request)


@app.put("/api/settings")
def update_settings_compat(req: UserUpdateRequest, current_user: User = Depends(get_current_user)):
    return update_user_profile(req, current_user)


@app.post("/api/settings/api-key")
def update_api_key(req: ApiKeyUpdate, current_user: User = Depends(get_current_user)):
    key = req.api_key.strip()
    if len(key) < 15:
        raise HTTPException(status_code=400, detail="Invalid Gemini API key.")
    
    os.environ["GEMINI_API_KEY"] = key
    rag_service._load_client()
    return {"status": "updated", "gemini_configured": rag_service.is_configured()}

# ==============================================================
# FLASHCARDS & ACTIVE RECALL (SPACED REPETITION)
# ==============================================================

@app.post("/api/flashcards/generate")
def create_flashcards(req: GenerateFlashcardsRequest, current_user: User = Depends(get_current_user)):
    """Generates structured revision flashcards from a document or syllabus topic."""
    cards = generate_flashcards_from_doc(
        user_id=current_user.id,
        document_id=req.document_id,
        topic=req.topic,
        count=req.count or 5,
        category=req.category or "High-Yield Facts"
    )
    return {"status": "success", "flashcards": cards, "count": len(cards)}

@app.get("/api/flashcards")
def list_flashcards(
    document_id: Optional[str] = None,
    due_only: bool = False,
    current_user: User = Depends(get_current_user)
):
    """Lists flashcards belonging to the current authenticated aspirant."""
    cards = get_user_flashcards(
        user_id=current_user.id,
        document_id=document_id,
        due_only=due_only
    )
    return {"flashcards": cards, "total": len(cards)}

@app.post("/api/flashcards/{card_id}/review")
def review_single_flashcard(
    card_id: str,
    req: ReviewFlashcardRequest,
    current_user: User = Depends(get_current_user)
):
    """Processes Leitner box progression for a flashcard based on recall rating."""
    updated = review_flashcard(
        user_id=current_user.id,
        card_id=card_id,
        rating=req.rating
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Flashcard not found.")
    return {"status": "success", "flashcard": updated}

@app.get("/api/flashcards/export")
def export_flashcards_markdown(
    document_id: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """Exports flashcard decks in structured Markdown format for offline study."""
    cards = get_user_flashcards(user_id=current_user.id, document_id=document_id)
    lines = ["# 🗂️ High-Yield Study Flashcards Deck", f"**Aspirant:** {current_user.name}", f"**Exam:** {current_user.target_exam}", f"**Exported:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", ""]
    for i, c in enumerate(cards, 1):
        lines.append(f"### Card {i}: {c['category']} ({c['difficulty']})")
        lines.append(f"**Q:** {c['front_prompt']}")
        lines.append(f"**A:** {c['back_answer']}")
        lines.append(f"*Mastery Box: {c['mastery_level']}/5 | Total Reviews: {c['review_count']}*\n---")
    return {"markdown": "\n".join(lines)}

# ==============================================================
# MOCK QUIZ & PYQ ASSESSMENT ENGINE (CBT SIMULATOR)
# ==============================================================

@app.post("/api/quiz/generate")
def create_quiz(req: GenerateQuizRequest, current_user: User = Depends(get_current_user)):
    """Generates a timed Computer-Based Test (CBT) mock exam from syllabus/docs."""
    quiz = generate_quiz_from_doc(
        user_id=current_user.id,
        document_id=req.document_id,
        topic=req.topic,
        exam_name=req.exam_name or current_user.target_exam,
        question_count=req.question_count or 5
    )
    if not quiz:
        raise HTTPException(status_code=500, detail="Failed to generate quiz.")
    return {"status": "success", "quiz": quiz}

@app.get("/api/quiz")
def list_quizzes(current_user: User = Depends(get_current_user)):
    """Lists all quizzes and user score reports."""
    quizzes = get_user_quizzes(user_id=current_user.id)
    return {"quizzes": quizzes, "total": len(quizzes)}

@app.post("/api/quiz/{quiz_id}/submit")
def submit_quiz(
    quiz_id: str,
    req: SubmitQuizRequest,
    current_user: User = Depends(get_current_user)
):
    """Submits answer sheet, grades with explanations, and records attempt."""
    result = submit_quiz_attempt(
        user_id=current_user.id,
        quiz_id=quiz_id,
        answers=req.answers,
        time_spent_seconds=req.time_spent_seconds or 0
    )
    if not result:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return {"status": "success", "attempt": result, **result}

# ==============================================================
# STUDY PLANNER, REVISION CHECKLIST & STATS
# ==============================================================

@app.get("/api/planner/tasks")
def list_tasks(current_user: User = Depends(get_current_user)):
    """Retrieves all daily study tasks and revision items."""
    tasks = get_tasks(user_id=current_user.id)
    return {"tasks": tasks, "total": len(tasks)}

@app.post("/api/planner/tasks")
def add_task(req: CreateTaskRequest, current_user: User = Depends(get_current_user)):
    """Adds a new study or revision task."""
    due = None
    if req.due_date:
        try:
            due = datetime.fromisoformat(req.due_date.replace("Z", "+00:00"))
        except Exception:
            due = None
    task = create_task(
        user_id=current_user.id,
        title=req.title,
        description=req.description or "",
        category=req.category or "Revision",
        priority=req.priority or "High",
        due_date=due
    )
    return {"status": "success", "task": task}

@app.post("/api/planner/tasks/{task_id}/toggle")
def toggle_single_task(task_id: str, current_user: User = Depends(get_current_user)):
    """Toggles completion state of a task."""
    task = toggle_task(user_id=current_user.id, task_id=task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    return {"status": "success", "task": task}

@app.delete("/api/planner/tasks/{task_id}")
def remove_task(task_id: str, current_user: User = Depends(get_current_user)):
    """Deletes a study task."""
    ok = delete_task(user_id=current_user.id, task_id=task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Task not found.")
    return {"status": "success", "deleted_id": task_id}

@app.get("/api/planner/stats")
def planner_statistics(current_user: User = Depends(get_current_user)):
    """Returns study metrics, completion rate, and current streak."""
    stats = get_planner_stats(user_id=current_user.id)
    return stats

# ==============================================================
# DAILY STUDY, EXAM PAPERS & GOV EXAM NEWS MODULE
# ==============================================================

@app.get("/api/daily/plan")
def daily_study_plan(
    request: Request,
    date: Optional[str] = None,
    exam: Optional[str] = None,
    daily_hours: float = Query(default=4.0, ge=1.0, le=16.0),
):
    """Returns a daily AI/fallback study plan merged with the user's progress."""
    user = get_optional_user(request)
    exam_name = (exam or (user.target_exam if user else None) or "SEBI Grade A (IT Stream)").strip()
    return build_daily_plan(
        user_id=user.id if user else None,
        exam=exam_name,
        date_str=date,
        daily_hours=daily_hours,
    )


@app.post("/api/daily/plan/progress")
@app.post("/api/daily/progress")
def update_daily_plan_progress(req: DailyProgressRequest, request: Request):
    """Marks a daily plan session complete/incomplete and tracks study streak."""
    user = get_optional_user(request)
    result = set_session_progress(
        user_id=user.id if user else None,
        item_id=req.item_id,
        completed=req.completed,
        date_str=req.date,
    )
    return {"status": "success", **result}


@app.get("/api/daily/news")
def daily_exam_news(
    date: Optional[str] = None,
    limit: int = Query(default=12, ge=1, le=40),
    category: Optional[str] = None,
    refresh: bool = False,
):
    """Fetches public gov exam news, study material and previous papers with fallback."""
    return get_daily_news(
        date_str=date,
        limit=limit,
        category=category,
        force_refresh=refresh,
    )


@app.get("/api/daily/deadlines")
def daily_exam_deadlines(
    request: Request,
    date: Optional[str] = None,
    upcoming_only: bool = True,
    exam: Optional[str] = None,
):
    """Lists official and user-tracked exam deadlines with days remaining."""
    user = get_optional_user(request)
    return get_daily_deadlines(
        user_id=user.id if user else None,
        date_str=date,
        upcoming_only=upcoming_only,
        exam=exam,
    )


@app.post("/api/daily/deadlines")
def add_exam_deadline(req: CreateDeadlineRequest, request: Request):
    """Adds a user-tracked exam deadline."""
    user = get_optional_user(request)
    try:
        deadline = create_deadline(
            user_id=user.id if user else None,
            title=req.title,
            deadline_date=req.deadline_date,
            exam_name=req.exam_name or "General",
            description=req.description or "",
            category=req.category or "Custom",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "success", "deadline": deadline}


@app.delete("/api/daily/deadlines/{deadline_id}")
def remove_exam_deadline(deadline_id: str, request: Request):
    """Deletes a user-tracked exam deadline."""
    user = get_optional_user(request)
    deleted = delete_deadline(user.id if user else None, deadline_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Deadline not found.")
    return {"status": "success", "deleted_id": deadline_id}


# ==============================================================
# CURRICULUM & QUESTIONS PRESERVATION (PUBLIC)
# ==============================================================

@app.get("/api/stats")
def get_platform_stats():
    stages = CURRICULUM.get("stages", [])
    chapter_total = sum(len(s.get("chapters", [])) for s in stages)
    return {
        "stages": len(stages),
        "chapters": chapter_total,
        "questions": len(QUESTION_BANK),
        "documents": len([f for f in os.listdir(UPLOADS_DIR) if not f.startswith(".")]) if os.path.isdir(UPLOADS_DIR) else 0,
    }


@app.get("/api/search")
def search_curriculum(q: str = Query(..., min_length=1), limit: int = Query(default=50, ge=1, le=100)):
    term = q.strip().lower()
    matching_chapters = []
    for stage in CURRICULUM.get("stages", []):
        for chapter in stage.get("chapters", []):
            haystack = f"{chapter.get('title', '')} {chapter.get('lecture_notes', '')}".lower()
            if term in haystack:
                matching_chapters.append({
                    "id": chapter.get("id"),
                    "title": chapter.get("title"),
                    "stage": stage.get("title"),
                })
    matching_questions = [
        item for item in QUESTION_BANK
        if term in json.dumps(item, ensure_ascii=False).lower()
    ][:limit]
    return {
        "query": q,
        "chapters": matching_chapters[:limit],
        "questions": matching_questions,
    }


@app.get("/api/curriculum")
def get_curriculum():
    return CURRICULUM

@app.get("/api/stages")
def get_stages():
    return {"stages": CURRICULUM.get("stages", [])}

@app.get("/api/chapters/{chapter_id}")
def get_chapter(chapter_id: str):
    for s in CURRICULUM.get("stages", []):
        for ch in s.get("chapters", []):
            if ch.get("id") == chapter_id:
                return ch
    raise HTTPException(status_code=404, detail="Chapter not found.")

@app.get("/api/questions")
def get_questions(category: Optional[str] = None, limit: int = 50, offset: int = 0):
    filtered = QUESTION_BANK
    if category and category != "all":
        filtered = [x for x in filtered if x.get("category", "").lower() == category.lower()]
    return {
        "total": len(filtered),
        "limit": limit,
        "offset": offset,
        "questions": filtered[offset: offset + limit]
    }

# ==============================================================
# STATIC MOUNT & ROOT ROUTE
# ==============================================================

FRONTEND_DIST = os.path.join(BASE_DIR, "frontend", "dist")
STATIC_LEGACY = os.path.join(BASE_DIR, "static")

if os.path.exists(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend_spa(full_path: str):
        # Exclude /api, /health, /docs, /openapi.json which are matched by route precedence
        potential_file = os.path.join(FRONTEND_DIST, full_path)
        if full_path and os.path.isfile(potential_file):
            return FileResponse(potential_file)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
elif os.path.exists(STATIC_LEGACY):
    app.mount("/static", StaticFiles(directory=STATIC_LEGACY), name="static")

    @app.get("/{full_path:path}")
    def serve_legacy_spa(full_path: str):
        potential_file = os.path.join(STATIC_LEGACY, full_path)
        if full_path and os.path.isfile(potential_file):
            return FileResponse(potential_file)
        return FileResponse(os.path.join(STATIC_LEGACY, "index.html"))
