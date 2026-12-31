"""
Daily Study, Exam Papers & Government Exam News Service for Pariksha Copilot.

Provides:
- Daily AI-generated study plans (Gemini / OpenCode / Kilo free tiers) with a
  deterministic offline fallback.
- Public government exam news, study material & previous-year paper feeds
  fetched from the web with a deterministic curated fallback.
- Exam deadline tracking and per-user daily progress / streak persistence.
"""

import hashlib
import json
import os
import re
import socket
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from html import unescape
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from backend.db_models import DailyPlanProgress, ExamDeadline, SessionLocal, StudyTask


# ==============================================================
# DETERMINISTIC HELPERS
# ==============================================================

def _parse_date(date_str: Optional[str]) -> date:
    if date_str:
        try:
            return datetime.fromisoformat(str(date_str).strip().replace("Z", "+00:00")).date()
        except ValueError:
            try:
                return date.fromisoformat(str(date_str).strip())
            except ValueError:
                pass
    return datetime.utcnow().date()


def _seed_pick(seed: str, span: int) -> int:
    if span <= 0:
        return 0
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % span


def _env_flag(name: str, default: bool = True) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off", ""}


def _clean_text(value: Optional[str], limit: int = 600) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", str(value))
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def _slug_id(prefix: str, title: str, salt: str = "") -> str:
    digest = hashlib.sha1(f"{salt}:{title}".encode("utf-8")).hexdigest()[:10]
    return f"{prefix}-{digest}"


# ==============================================================
# DAILY STUDY PLAN (AI + DETERMINISTIC FALLBACK)
# ==============================================================

SUBJECT_TOPICS: Dict[str, List[Tuple[str, str]]] = {
    "securities": [
        ("Securities Law", "SEBI Act 1992 & Powers of the Board"),
        ("DBMS", "Normalization (3NF/BCNF) & SQL Joins"),
        ("Reasoning", "Puzzles, Seating Arrangement & Syllogisms"),
        ("Banking Awareness", "Monetary Policy & RBI Instruments"),
        ("English", "Reading Comprehension & Cloze Test"),
    ],
    "upsc": [
        ("Polity", "Fundamental Rights & DPSP Revisions"),
        ("Economy", "Budget, Fiscal Policy & Economic Survey"),
        ("CSAT", "Quantitative Aptitude & Data Interpretation"),
        ("Current Affairs", "Government Schemes & International Relations"),
        ("Answer Writing", "GS Mains PYQ Structure & Keywords"),
    ],
    "ssc": [
        ("Quantitative Aptitude", "Time, Speed, Distance & Work"),
        ("Reasoning", "Analogy, Coding-Decoding & Series"),
        ("English", "Grammar Rules & Error Spotting"),
        ("General Awareness", "Static GK & Polity Capsule"),
        ("Practice", "Previous Year Tier-1 Question Set"),
    ],
    "gate": [
        ("Data Structures", "Trees, Heaps & Graph Traversals"),
        ("DBMS", "Transactions, Indexing & Normalization"),
        ("Operating Systems", "Scheduling, Deadlocks & Paging"),
        ("Computer Networks", "TCP/IP, Routing & Subnetting"),
        ("Aptitude", "Numerical Ability & Discrete Math"),
    ],
    "default": [
        ("Aptitude", "Quantitative Aptitude Speed Drills"),
        ("Reasoning", "Logical Reasoning & Data Sufficiency"),
        ("Core Subject", "High-Weight Syllabus Concept Revision"),
        ("English", "Vocabulary, Grammar & Comprehension"),
        ("Current Affairs", "National & Exam-Specific Current Affairs"),
    ],
}

PLAN_SLOTS = ["07:00", "09:30", "12:00", "15:30", "18:30", "20:30"]


def _subject_bank(exam: str) -> List[Tuple[str, str]]:
    lower = (exam or "").lower()
    if "gate" in lower:
        return SUBJECT_TOPICS["gate"]
    if "upsc" in lower or "ias" in lower or "civil" in lower:
        return SUBJECT_TOPICS["upsc"]
    if "ssc" in lower or "rrb" in lower or "railway" in lower or "cgl" in lower:
        return SUBJECT_TOPICS["ssc"]
    if any(k in lower for k in ("sebi", "rbi", "ibps", "bank", "nabard", "insurance")):
        return SUBJECT_TOPICS["securities"]
    return SUBJECT_TOPICS["default"]


def _deterministic_sessions(date_str: str, exam: str, daily_hours: float) -> List[Dict[str, Any]]:
    bank = list(_subject_bank(exam))
    rotation = _seed_pick(f"{date_str}:{exam}:subjects", len(bank))
    rotated = bank[rotation:] + bank[:rotation]

    total_minutes = int(round(max(1.0, min(16.0, daily_hours)) * 60))
    session_count = 5 if total_minutes >= 180 else 4
    if total_minutes < 90:
        session_count = 3

    ratios = [0.16, 0.24, 0.20, 0.24, 0.16][:session_count]
    ratio_sum = sum(ratios) or 1.0

    sessions: List[Dict[str, Any]] = []
    for idx in range(session_count):
        subject, topic = rotated[idx % len(rotated)]
        duration = max(15, int(round((total_minutes * ratios[idx] / ratio_sum) / 5.0)) * 5)
        if idx == 0:
            title = f"Warm-up Active Recall: {topic}"
            task_type = "warmup"
        elif idx == session_count - 1:
            title = f"Daily Revision + 20 MCQ Self-Test: {subject}"
            task_type = "revision"
        elif idx == 2:
            title = f"CBT Timed Practice Set: {subject}"
            task_type = "practice"
        else:
            title = f"Concept Deep Dive: {topic}"
            task_type = "concept"
        sessions.append({
            "id": f"{date_str}-{idx + 1}",
            "title": title,
            "subject": subject,
            "topic": topic,
            "duration_minutes": duration,
            "start_time": PLAN_SLOTS[idx],
            "task_type": task_type,
        })
    return sessions


def _build_plan_prompt(exam: str, date_str: str, daily_hours: float) -> str:
    return (
        "You are an expert Indian government exam mentor. Create a daily study plan.\n"
        f"Target exam: {exam}\nDate: {date_str}\nAvailable study time: {daily_hours} hours.\n"
        "Return ONLY valid JSON with keys: focus (short string), sessions (array of 4-5 objects "
        "with title, subject, topic, duration_minutes, start_time in HH:MM, task_type in "
        "[warmup, concept, practice, revision]), tips (array of 3 short strings)."
    )


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        parsed = json.loads(cleaned[start:end + 1])
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _ai_plan_providers() -> List[Dict[str, str]]:
    providers: List[Dict[str, str]] = []
    try:
        from backend.chroma_rag import get_effective_api_key
        gemini_key = get_effective_api_key()
    except Exception:
        gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if gemini_key and gemini_key not in {"your_gemini_api_key_here", "changeme"}:
        providers.append({
            "name": "gemini",
            "kind": "gemini",
            "api_key": gemini_key,
            "model": os.environ.get("DAILY_PLAN_GEMINI_MODEL", "gemini-2.5-flash"),
        })
    opencode_key = (os.environ.get("OPENCODE_API_KEY") or "").strip()
    if opencode_key:
        providers.append({
            "name": "opencode",
            "kind": "openai",
            "api_key": opencode_key,
            "model": os.environ.get("OPENCODE_MODEL", "opencode/grok-code"),
            "base_url": os.environ.get("OPENCODE_BASE_URL", "https://opencode.ai/zen/v1"),
            "display_url": os.environ.get("OPENCODE_CHAT_URL", ""),
        })
    kilo_key = (os.environ.get("KILO_API_KEY") or os.environ.get("KILOCODE_API_KEY") or "").strip()
    if kilo_key:
        providers.append({
            "name": "kilo",
            "kind": "openai",
            "api_key": kilo_key,
            "model": os.environ.get("KILO_MODEL", "kilo/grok-code"),
            "base_url": os.environ.get("KILO_BASE_URL", "https://api.kilo.ai/v1"),
            "display_url": os.environ.get("KILO_CHAT_URL", ""),
        })
    return providers


def _http_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: float) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def _call_gemini(provider: Dict[str, str], prompt: str, timeout: float) -> str:
    model = provider["model"]
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={provider['api_key']}"
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 1400},
    }
    data = _http_json(url, body, {}, timeout)
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = ((candidates[0].get("content") or {}).get("parts") or [])
    return "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))


def _call_openai_compatible(provider: Dict[str, str], prompt: str, timeout: float) -> str:
    url = provider.get("display_url") or (provider["base_url"].rstrip("/") + "/chat/completions")
    body = {
        "model": provider["model"],
        "messages": [
            {"role": "system", "content": "You output strict JSON for exam study plans only."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 1400,
    }
    data = _http_json(url, body, {"Authorization": f"Bearer {provider['api_key']}"}, timeout)
    choices = data.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    return str(message.get("content") or "")


def _generate_ai_plan(exam: str, date_str: str, daily_hours: float) -> Optional[Tuple[str, Dict[str, Any]]]:
    if not _env_flag("DAILY_AI_ENABLED", True):
        return None
    prompt = _build_plan_prompt(exam, date_str, daily_hours)
    timeout = float(os.environ.get("DAILY_AI_TIMEOUT_SECONDS", "8"))
    for provider in _ai_plan_providers():
        try:
            if provider["kind"] == "gemini":
                raw = _call_gemini(provider, prompt, timeout)
            else:
                raw = _call_openai_compatible(provider, prompt, timeout)
            parsed = _extract_json_object(raw)
            if not parsed:
                continue
            raw_sessions = parsed.get("sessions")
            if not isinstance(raw_sessions, list) or len(raw_sessions) < 2:
                continue
            sessions: List[Dict[str, Any]] = []
            for idx, item in enumerate(raw_sessions[:6]):
                if not isinstance(item, dict):
                    continue
                title = _clean_text(item.get("title"), 200)
                if not title:
                    continue
                try:
                    duration = int(item.get("duration_minutes") or 0)
                except Exception:
                    duration = 0
                sessions.append({
                    "id": f"{date_str}-{len(sessions) + 1}",
                    "title": title,
                    "subject": _clean_text(item.get("subject"), 80) or "Revision",
                    "topic": _clean_text(item.get("topic"), 160) or title,
                    "duration_minutes": max(10, min(240, duration or 40)),
                    "start_time": _clean_text(item.get("start_time"), 10) or PLAN_SLOTS[idx % len(PLAN_SLOTS)],
                    "task_type": _clean_text(item.get("task_type"), 30) or "concept",
                })
            if len(sessions) < 2:
                continue
            tips = []
            raw_tips = parsed.get("tips")
            if isinstance(raw_tips, list):
                tips = [_clean_text(t, 180) for t in raw_tips if _clean_text(t, 180)][:4]
            focus = _clean_text(parsed.get("focus"), 240) or f"High-yield revision sprint for {exam}"
            return provider["name"], {
                "focus": focus,
                "sessions": sessions,
                "tips": tips,
            }
        except Exception:
            continue
    return None


def _default_plan(exam: str, date_str: str, daily_hours: float) -> Dict[str, Any]:
    sessions = _deterministic_sessions(date_str, exam, daily_hours)
    seed = f"{date_str}:{exam}"
    tips_pool = [
        "Use active recall: close notes and write down formulas before checking.",
        "Take a 5-minute walk after every 45 minutes of focused study.",
        "Log every wrong MCQ in your error notebook and revise it tonight.",
        "Attempt the timed practice set without pausing to build exam stamina.",
        "Revise today's concepts for 10 minutes right before sleeping.",
    ]
    start = _seed_pick(seed + ":tips", len(tips_pool))
    tips = (tips_pool[start:] + tips_pool[:start])[:3]
    primary = sessions[0]["subject"] if sessions else "Revision"
    return {
        "focus": f"{primary} + full-syllabus momentum for {exam}",
        "sessions": sessions,
        "tips": tips,
    }


def _progress_for_user(user_id: str, date_str: str) -> Dict[str, Any]:
    session = SessionLocal()
    try:
        rows = session.query(DailyPlanProgress).filter(
            DailyPlanProgress.user_id == user_id,
            DailyPlanProgress.plan_date == date_str,
        ).all()
        done_ids = {r.item_id for r in rows if r.completed}
        streak_dates = {
            r.plan_date for r in session.query(DailyPlanProgress).filter(
                DailyPlanProgress.user_id == user_id,
                DailyPlanProgress.completed == 1,
            ).all()
        }
        streak = 0
        cursor = _parse_date(date_str)
        while cursor.isoformat() in streak_dates:
            streak += 1
            cursor -= timedelta(days=1)
        return {"completed_item_ids": done_ids, "streak_days": streak}
    finally:
        session.close()


def _format_progress(sessions: List[Dict[str, Any]], done_ids: set, streak_days: int, date_str: str) -> Dict[str, Any]:
    total = len(sessions)
    completed = sum(1 for s in sessions if s["id"] in done_ids)
    percent = round((completed / total * 100.0), 1) if total else 0.0
    return {
        "date": date_str,
        "total_sessions": total,
        "completed_sessions": completed,
        "pending_sessions": max(0, total - completed),
        "completion_rate": percent,
        "completed_item_ids": sorted(done_ids),
        "streak_days": streak_days,
    }


def get_daily_plan(
    user_id: Optional[str],
    exam: str,
    date_str: Optional[str] = None,
    daily_hours: float = 4.0,
) -> Dict[str, Any]:
    day = _parse_date(date_str)
    day_str = day.isoformat()
    exam_name = (exam or "SEBI Grade A (IT Stream)").strip()
    hours = max(1.0, min(16.0, float(daily_hours or 4.0)))
    actor = user_id or "guest"

    provider = "fallback"
    ai_result = _generate_ai_plan(exam_name, day_str, hours)
    if ai_result:
        provider, base = ai_result
    else:
        base = _default_plan(exam_name, day_str, hours)

    sessions = [dict(s) for s in base["sessions"]]
    progress_raw = _progress_for_user(actor, day_str)
    done_ids = progress_raw["completed_item_ids"]
    for sess in sessions:
        sess["completed"] = sess["id"] in done_ids

    progress = _format_progress(sessions, done_ids, progress_raw["streak_days"], day_str)
    total_minutes = sum(int(s.get("duration_minutes", 0)) for s in sessions)
    tips = base.get("tips") or []
    focus = base.get("focus") or f"Daily study plan for {exam_name}"

    plan_obj = {
        "date": day_str,
        "exam": exam_name,
        "focus": focus,
        "sessions": sessions,
        "tips": tips,
        "total_minutes": total_minutes,
        "provider": provider,
    }
    return {
        "status": "success",
        "date": day_str,
        "exam": exam_name,
        "provider": provider,
        "generated_by": provider,
        "ai_used": provider != "fallback",
        "focus": focus,
        "sessions": sessions,
        "tips": tips,
        "total_minutes": total_minutes,
        "estimated_hours": round(total_minutes / 60.0, 1),
        "progress": progress,
        "plan": plan_obj,
    }


def set_session_progress(
    user_id: Optional[str],
    item_id: str,
    completed: bool = True,
    date_str: Optional[str] = None,
) -> Dict[str, Any]:
    day_str = _parse_date(date_str).isoformat()
    actor = user_id or "guest"
    session = SessionLocal()
    try:
        row = session.query(DailyPlanProgress).filter(
            DailyPlanProgress.user_id == actor,
            DailyPlanProgress.plan_date == day_str,
            DailyPlanProgress.item_id == item_id,
        ).first()
        now = datetime.utcnow()
        if row:
            row.completed = 1 if completed else 0
            row.completed_at = now if completed else None
        else:
            row = DailyPlanProgress(
                user_id=actor,
                plan_date=day_str,
                item_id=item_id,
                completed=1 if completed else 0,
                completed_at=now if completed else None,
            )
            session.add(row)
        session.commit()
        session.refresh(row)
        result = row.to_dict()
    finally:
        session.close()

    progress_raw = _progress_for_user(actor, day_str)
    done_ids = progress_raw["completed_item_ids"]
    session_count = 5
    progress = {
        "date": day_str,
        "total_sessions": session_count,
        "completed_sessions": len([i for i in done_ids if i.startswith(f"{day_str}-")]),
        "pending_sessions": max(0, session_count - len([i for i in done_ids if i.startswith(f"{day_str}-")])),
        "completion_rate": round((len([i for i in done_ids if i.startswith(f"{day_str}-")]) / session_count) * 100.0, 1),
        "completed_item_ids": sorted(done_ids),
        "streak_days": progress_raw["streak_days"],
    }
    return {"date": day_str, "item_id": item_id, "completed": bool(completed), "record": result, "progress": progress}


# ==============================================================
# GOV EXAM NEWS / STUDY MATERIAL / PAPERS (LIVE + FALLBACK)
# ==============================================================

CURATED_NEWS: List[Dict[str, Any]] = [
    {
        "title": "SEBI Grade A 2026 Notification: Phase I & Phase II Exam Pattern Explained",
        "summary": "SEBI has outlined the Phase I objective test and Phase II descriptive + IT stream papers. Candidates should focus on securities law, accounting, and IT fundamentals.",
        "source": "SEBI Official",
        "url": "https://www.sebi.gov.in/careers.html",
        "category": "Gov Exam News",
        "exam_tags": ["SEBI Grade A", "RBI Grade B"],
        "type": "news",
    },
    {
        "title": "RBI Grade B Prelims: High-Weight General Awareness Topics for 2026",
        "summary": "Monetary policy tools, banking sector reforms, financial inclusion, and Union Budget updates dominate the recent RBI Grade B objective paper.",
        "source": "RBI Official",
        "url": "https://www.rbi.org.in/Scripts/BS_Careers.aspx",
        "category": "Gov Exam News",
        "exam_tags": ["RBI Grade B", "NABARD Grade A"],
        "type": "news",
    },
    {
        "title": "UPSC Civil Services Prelims: CSAT Qualifying Strategy & Time Management",
        "summary": "Clear CSAT comfortably by practising comprehension, basic numeracy, and logical reasoning sets with a strict 2-minute-per-question cap.",
        "source": "UPSC Official",
        "url": "https://www.upsc.gov.in/",
        "category": "Gov Exam News",
        "exam_tags": ["UPSC CSE", "State PSC"],
        "type": "news",
    },
    {
        "title": "IBPS SO 2026: IT Officer Scale-I Professional Knowledge Syllabus Update",
        "summary": "The professional knowledge section emphasises DBMS, networking, operating systems, data structures, and information security fundamentals.",
        "source": "IBPS Official",
        "url": "https://www.ibps.in/",
        "category": "Gov Exam News",
        "exam_tags": ["IBPS SO", "SBI SO"],
        "type": "news",
    },
    {
        "title": "SSC CGL Tier I: Latest Question Paper Pattern & Sectional Timing",
        "summary": "Tier I now expects balanced speed across Reasoning, General Awareness, Quantitative Aptitude, and English. Aim for 95%+ accuracy in the first 45 minutes.",
        "source": "SSC Official",
        "url": "https://ssc.gov.in/",
        "category": "Gov Exam News",
        "exam_tags": ["SSC CGL", "RRB NTPC"],
        "type": "news",
    },
    {
        "title": "NABARD Grade A: Agriculture & Rural Development Section Strategy",
        "summary": "Revise rural development schemes, agriculture economics basics, and recent government initiatives along with monetary policy updates.",
        "source": "NABARD Official",
        "url": "https://www.nabard.org/careers.aspx",
        "category": "Gov Exam News",
        "exam_tags": ["NABARD Grade A"],
        "type": "news",
    },
]

CURATED_MATERIALS: List[Dict[str, Any]] = [
    {
        "title": "DBMS Normalization One-Page Revision Sheet (1NF to BCNF)",
        "summary": "Functional dependencies, candidate keys, partial and transitive dependencies with exam-style examples for IT officer and GATE papers.",
        "source": "Pariksha Study Desk",
        "url": "https://nptel.ac.in/courses/106105175",
        "category": "Study Material",
        "exam_tags": ["SEBI Grade A", "IBPS SO", "GATE CSE"],
        "type": "material",
    },
    {
        "title": "Monetary Policy & RBI Instruments Capsule",
        "summary": "Repo rate, reverse repo, CRR, SLR, OMO, MSF, and LAF operations explained with current policy corridor concepts.",
        "source": "RBI Publications",
        "url": "https://www.rbi.org.in/FinancialEducation/Home.aspx",
        "category": "Study Material",
        "exam_tags": ["RBI Grade B", "SEBI Grade A", "NABARD Grade A"],
        "type": "material",
    },
    {
        "title": "SEBI Act 1992 & PIT Regulations 2015 Key Provisions",
        "summary": "Powers of SEBI, Securities Appellate Tribunal, UPSI definition, trading window norms, and disclosure obligations for exams.",
        "source": "SEBI Regulations",
        "url": "https://www.sebi.gov.in/legal/regulations.html",
        "category": "Study Material",
        "exam_tags": ["SEBI Grade A"],
        "type": "material",
    },
    {
        "title": "Logical Reasoning Shortcuts: Seating Arrangement & Puzzles",
        "summary": "Step-by-step elimination framework and arrangement templates to solve 5-question puzzle sets in under 6 minutes.",
        "source": "Pariksha Study Desk",
        "url": "https://www.ssc.gov.in/",
        "category": "Study Material",
        "exam_tags": ["SSC CGL", "IBPS SO", "RRB NTPC"],
        "type": "material",
    },
    {
        "title": "Indian Polity Quick Notes: Fundamental Rights & DPSP",
        "summary": "Article-wise mapping, landmark amendments, writ jurisdiction, and directive principles for UPSC and State PSC revision.",
        "source": "Pariksha Study Desk",
        "url": "https://www.upsc.gov.in/",
        "category": "Study Material",
        "exam_tags": ["UPSC CSE", "State PSC"],
        "type": "material",
    },
]

CURATED_PAPERS: List[Dict[str, Any]] = [
    {
        "title": "SEBI Grade A Phase I Previous Year Paper (IT Stream)",
        "summary": "Memory-based question paper covering Quantitative Aptitude, Reasoning, English, General Awareness, and IT/CS concepts.",
        "source": "SEBI PYQ Archive",
        "url": "https://www.sebi.gov.in/careers.html",
        "category": "Previous Papers",
        "exam_tags": ["SEBI Grade A"],
        "type": "paper",
    },
    {
        "title": "RBI Grade B Phase I Previous Year Paper with Answer Key",
        "summary": "Full-length objective paper with solutions covering General Awareness, English, Quantitative Aptitude, and Reasoning.",
        "source": "RBI PYQ Archive",
        "url": "https://www.rbi.org.in/Scripts/BS_Careers.aspx",
        "category": "Previous Papers",
        "exam_tags": ["RBI Grade B"],
        "type": "paper",
    },
    {
        "title": "IBPS SO IT Officer Scale-I Previous Year Professional Knowledge Paper",
        "summary": "Previous year professional knowledge questions on DBMS, Networking, OS, Software Engineering, and Web Technologies.",
        "source": "IBPS PYQ Archive",
        "url": "https://www.ibps.in/",
        "category": "Previous Papers",
        "exam_tags": ["IBPS SO", "SBI SO"],
        "type": "paper",
    },
    {
        "title": "SSC CGL Tier I Previous Year Paper (Shift-Wise PDF)",
        "summary": "Shift-wise question paper with answer keys for practicing speed and accuracy under the 60-minute Tier I window.",
        "source": "SSC PYQ Archive",
        "url": "https://ssc.gov.in/",
        "category": "Previous Papers",
        "exam_tags": ["SSC CGL", "RRB NTPC"],
        "type": "paper",
    },
    {
        "title": "UPSC Prelims GS Paper I Previous Year Questions",
        "summary": "Topic-wise segmented past questions on Polity, Economy, Environment, History, and Geography with explanation hints.",
        "source": "UPSC PYQ Archive",
        "url": "https://www.upsc.gov.in/",
        "category": "Previous Papers",
        "exam_tags": ["UPSC CSE"],
        "type": "paper",
    },
]

DEFAULT_NEWS_FEEDS = [
    "https://www.pib.gov.in/RssMain.aspx?ModId=6&Regid=3&lang=1",
]

_live_cache: Dict[str, Any] = {"key": "", "ts": 0.0, "items": []}


def _parse_rss_feed(xml_text: str, feed_url: str) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        root = ET.fromstring(xml_text.encode("utf-8", errors="replace"))
    except Exception:
        return items
    host = urlparse(feed_url).netloc.replace("www.", "") or "Public Feed"
    entries = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag in ("item", "entry"):
            entries.append(elem)
    for entry in entries[:25]:
        title = ""
        link = ""
        summary = ""
        published = ""
        for child in list(entry):
            ctag = child.tag.split("}")[-1].lower()
            if ctag == "title" and not title:
                title = _clean_text(child.text, 220)
            elif ctag == "link":
                if child.text and child.text.strip():
                    link = link or child.text.strip()
                else:
                    link = link or (child.attrib.get("href") or "")
            elif ctag in ("description", "summary") and not summary:
                summary = _clean_text(child.text, 400)
            elif ctag in ("pubdate", "published", "updated") and not published:
                published = _clean_text(child.text, 60)
        if not title or not link:
            continue
        combined = f"{title} {summary}".lower()
        if any(k in combined for k in ("exam", "recruit", "syllabus", "admit card", "result", "vacancy", "upsc", "ssc", "ibps", "rbi", "sebi", "bank", "notification", "paper", "study", "scheme", "education")):
            if any(k in combined for k in ("paper", "previous year", "question", "admit card", "answer key")):
                item_type = "paper"
                category = "Previous Papers"
            elif any(k in combined for k in ("syllabus", "study", "preparation", "notes", "course")):
                item_type = "material"
                category = "Study Material"
            else:
                item_type = "news"
                category = "Gov Exam News"
        else:
            item_type = "news"
            category = "Gov Exam News"
        items.append({
            "id": _slug_id(item_type, title, feed_url),
            "title": title,
            "summary": summary or f"Latest update from {host}.",
            "source": host,
            "url": link,
            "category": category,
            "exam_tags": ["Government Exams"],
            "published_at": published or datetime.utcnow().strftime("%Y-%m-%d"),
            "type": item_type,
            "from_web": True,
        })
    return items


def fetch_live_exam_updates(force_refresh: bool = False) -> List[Dict[str, Any]]:
    if not _env_flag("DAILY_LIVE_FETCH", True):
        return []
    feeds_env = os.environ.get("DAILY_NEWS_FEEDS")
    if feeds_env is not None:
        feeds = [f.strip() for f in feeds_env.split(",") if f.strip()]
    else:
        feeds = list(DEFAULT_NEWS_FEEDS)
    if not feeds:
        return []

    cache_key = "|".join(feeds)
    now = time.time()
    if (
        not force_refresh
        and _live_cache["key"] == cache_key
        and now - _live_cache["ts"] < 900
    ):
        return list(_live_cache["items"])

    timeout = float(os.environ.get("DAILY_NEWS_TIMEOUT_SECONDS", "3"))
    collected: List[Dict[str, Any]] = []
    seen_titles = set()
    for feed in feeds:
        try:
            req = Request(
                feed,
                headers={"User-Agent": "ParikshaCopilot/2.3 (+https://pariksha.local)"},
            )
            with urlopen(req, timeout=timeout) as resp:
                xml_text = resp.read(400_000).decode("utf-8", errors="replace")
            for item in _parse_rss_feed(xml_text, feed):
                key = item["title"].strip().lower()
                if key in seen_titles:
                    continue
                seen_titles.add(key)
                collected.append(item)
        except (Exception, socket.timeout):
            continue

    _live_cache.update({"key": cache_key, "ts": now, "items": collected})
    return collected


def _curated_items(date_str: str) -> List[Dict[str, Any]]:
    def rotate(pool: List[Dict[str, Any]], count: int, namespace: str) -> List[Dict[str, Any]]:
        if not pool:
            return []
        offset = _seed_pick(f"{date_str}:{namespace}", len(pool))
        rotated = pool[offset:] + pool[:offset]
        output = []
        for item in rotated[:count]:
            entry = dict(item)
            entry["id"] = _slug_id(item["type"], item["title"], date_str)
            entry["published_at"] = f"{date_str} 09:00 IST"
            entry["from_web"] = False
            output.append(entry)
        return output

    return (
        rotate(CURATED_NEWS, 4, "news")
        + rotate(CURATED_MATERIALS, 3, "material")
        + rotate(CURATED_PAPERS, 3, "paper")
    )


def get_daily_news(
    date_str: Optional[str] = None,
    limit: int = 12,
    category: Optional[str] = None,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    day_str = _parse_date(date_str).isoformat()
    live = fetch_live_exam_updates(force_refresh=force_refresh)
    curated = _curated_items(day_str)

    seen_titles = set()
    combined: List[Dict[str, Any]] = []
    for item in live + curated:
        key = item["title"].strip().lower()
        if key in seen_titles:
            continue
        seen_titles.add(key)
        combined.append(item)

    if category:
        wanted = category.strip().lower()
        if wanted in {"material", "materials", "study material", "study_material"}:
            combined = [i for i in combined if i.get("type") == "material"]
        elif wanted in {"paper", "papers", "previous papers", "pyq"}:
            combined = [i for i in combined if i.get("type") == "paper"]
        elif wanted in {"news", "gov exam news"}:
            combined = [i for i in combined if i.get("type") == "news"]
        else:
            combined = [
                i for i in combined
                if wanted in i.get("category", "").lower()
                or wanted in " ".join(i.get("exam_tags", [])).lower()
                or wanted in i.get("title", "").lower()
            ]

    limited = combined[:max(1, int(limit))]
    return {
        "status": "success",
        "date": day_str,
        "source": "live+curated" if live else "curated",
        "live_items": len(live),
        "count": len(limited),
        "items": limited,
        "news": [i for i in limited if i.get("type") == "news"],
        "study_materials": [i for i in limited if i.get("type") == "material"],
        "papers": [i for i in limited if i.get("type") == "paper"],
    }


# ==============================================================
# DEADLINES TRACKING
# ==============================================================

DEADLINE_TEMPLATES: List[Tuple[str, str, int, str]] = [
    ("SEBI Grade A", "SEBI Grade A Phase I CBT", 7, "Application & Admit Card"),
    ("RBI Grade B", "RBI Grade B Phase I Objective Test", 14, "Exam"),
    ("IBPS SO", "IBPS SO Prelims Exam", 22, "Exam"),
    ("SSC CGL", "SSC CGL Tier I Exam", 35, "Exam"),
    ("UPSC CSE", "UPSC CSE Prelims", 49, "Exam"),
    ("RRB NTPC", "RRB NTPC CBT 1", 63, "Exam"),
]


def _official_deadlines(base_day: date) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for exam_name, title, offset, category in DEADLINE_TEMPLATES:
        deadline_day = base_day + timedelta(days=offset)
        urgency = "critical" if offset <= 7 else "high" if offset <= 15 else "medium" if offset <= 30 else "low"
        items.append({
            "id": _slug_id("deadline", f"{exam_name}:{title}", base_day.isoformat()),
            "title": title,
            "exam_name": exam_name,
            "deadline_date": deadline_day.isoformat(),
            "days_left": offset,
            "urgency": urgency,
            "category": category,
            "description": f"Important date for {exam_name} aspirants. Plan revision and mock tests accordingly.",
            "source": "official",
        })
    return items


def get_daily_deadlines(
    user_id: Optional[str] = None,
    date_str: Optional[str] = None,
    upcoming_only: bool = True,
    exam: Optional[str] = None,
) -> Dict[str, Any]:
    day = _parse_date(date_str)
    day_str = day.isoformat()
    official = _official_deadlines(day)

    custom: List[Dict[str, Any]] = []
    if user_id:
        session = SessionLocal()
        try:
            rows = session.query(ExamDeadline).filter(ExamDeadline.user_id == user_id).all()
            for row in rows:
                d = row.to_dict()
                try:
                    deadline_day = date.fromisoformat(strip_time_part(d["deadline_date"]))
                except Exception:
                    continue
                days_left = (deadline_day - day).days
                if upcoming_only and days_left < 0:
                    continue
                d["days_left"] = days_left
                d["urgency"] = (
                    "overdue" if days_left < 0
                    else "critical" if days_left <= 7
                    else "high" if days_left <= 15
                    else "medium" if days_left <= 30
                    else "low"
                )
                d["source"] = "user"
                custom.append(d)
        finally:
            session.close()

    items = official + custom
    if exam:
        needle = exam.strip().lower()
        items = [
            i for i in items
            if needle in i.get("exam_name", "").lower() or needle in i.get("title", "").lower()
        ]
    if upcoming_only:
        items = [i for i in items if i.get("days_left", 0) >= 0]
    items.sort(key=lambda i: i.get("days_left", 99999))

    return {
        "status": "success",
        "date": day_str,
        "count": len(items),
        "upcoming_count": sum(1 for i in items if i.get("days_left", 0) >= 0),
        "deadlines": items,
    }


def strip_time_part(value: str) -> str:
    return str(value).strip().replace("Z", "+00:00").split(" ")[0].split("T")[0]


def create_deadline(
    user_id: Optional[str],
    title: str,
    deadline_date: str,
    exam_name: str = "General",
    description: str = "",
    category: str = "Custom",
) -> Dict[str, Any]:
    normalized = strip_time_part(deadline_date)
    try:
        parsed_day = date.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError("deadline_date must be an ISO date (YYYY-MM-DD)") from exc
    session = SessionLocal()
    try:
        row = ExamDeadline(
            user_id=user_id,
            title=title.strip(),
            exam_name=(exam_name or "General").strip(),
            deadline_date=parsed_day.isoformat(),
            description=(description or "").strip(),
            category=(category or "Custom").strip(),
            source_url="",
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        d = row.to_dict()
        today = datetime.utcnow().date()
        days_left = (parsed_day - today).days
        d["days_left"] = days_left
        d["urgency"] = (
            "overdue" if days_left < 0
            else "critical" if days_left <= 7
            else "high" if days_left <= 15
            else "medium" if days_left <= 30
            else "low"
        )
        return d
    finally:
        session.close()


def delete_deadline(user_id: Optional[str], deadline_id: str) -> bool:
    if not user_id:
        return False
    session = SessionLocal()
    try:
        row = session.query(ExamDeadline).filter(
            ExamDeadline.id == deadline_id,
            ExamDeadline.user_id == user_id,
        ).first()
        if not row:
            return False
        session.delete(row)
        session.commit()
        return True
    finally:
        session.close()
