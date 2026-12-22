import uuid

from fastapi.testclient import TestClient

from main import app


def test_server_endpoints():
    with TestClient(app) as client:
        uid = uuid.uuid4().hex[:8]
        signup_res = client.post("/api/auth/signup", json={
            "name": "Server Suite User",
            "email": f"server.suite.{uid}@portal.in",
            "password": "Password123!",
            "target_exam": "SEBI Grade A"
        })
        assert signup_res.status_code == 200, signup_res.text
        token = signup_res.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        print("--- RUNNING FULL SYSTEM & RAG VERIFICATION TESTS ---")

        # 1. Stats
        s = client.get("/api/stats").json()
        assert s["stages"] > 0 and s["chapters"] > 0
        print("1. Stats API:", s)

        # 2. Stages
        st = client.get("/api/stages").json()["stages"]
        total_chapters = sum(len(x["chapters"]) for x in st)
        assert total_chapters > 0
        print(f"2. Stages API: {len(st)} stages, {total_chapters} chapters loaded.")

        # 3. Chapter 2 (Normalization)
        ch2_res = client.get("/api/chapters/ch-2")
        assert ch2_res.status_code == 200, ch2_res.text
        ch2 = ch2_res.json()
        assert ch2["title"] and ch2["lecture_notes"]
        print(
            f"3. Chapter 2: '{ch2['title']}', Length: {len(ch2['lecture_notes'])} chars, "
            f"{len(ch2['checkpoints'])} checkpoints, {len(ch2['quiz'])} quiz questions."
        )

        # 4. Search
        search_res = client.get("/api/search", params={"q": "banker"}).json()
        assert "chapters" in search_res and "questions" in search_res
        assert len(search_res["chapters"]) + len(search_res["questions"]) > 0
        print(
            f"4. Search API ('banker'): Found {len(search_res['chapters'])} matching chapters "
            f"and {len(search_res['questions'])} questions."
        )

        # 5. Documents List
        docs_res = client.get("/api/documents", headers=headers).json()
        docs = docs_res.get("documents", [])
        print(f"5. Documents API: {len(docs)} documents indexed in the library.")
        for d in docs:
            fname = d.get("original_filename") or d.get("filename", "Unknown")
            print(f"   - [{d['category']}] {fname} ({d.get('page_count', 0)} pgs, {d.get('chunk_count', 0)} chunks)")

        # 6. Workspace Available PDFs
        ws_res = client.get("/api/documents/workspace-available", headers=headers)
        assert ws_res.status_code == 200, ws_res.text
        ws = ws_res.json()
        print(f"6. Workspace Scan API: Found {len(ws['available'])} available study PDFs ready for one-click import.")

        # 7. Settings Status
        sett = client.get("/api/settings/status").json()
        assert "gemini_api_configured" in sett and "chat_model" in sett
        print(f"7. Settings API: Gemini Key Configured = {sett['gemini_api_configured']}, Model = {sett['chat_model']}")

        # 8. Chat RAG Query (Test on indexed DBMS notes)
        chat_payload = {
            "query": "Explain BCNF and 3NF difference according to the uploaded study materials",
            "document_id": docs[0]["id"] if docs else None,
            "model": "offline-curriculum"
        }
        chat_res = client.post("/api/chat", json=chat_payload, headers=headers)
        assert chat_res.status_code == 200, chat_res.text
        chat_data = chat_res.json()
        assert chat_data["answer"]
        print(
            f"8. Chatbot RAG API: Received answer of {len(chat_data['answer'])} chars, "
            f"Sources cited: {len(chat_data['sources'])}."
        )
        if chat_data["sources"]:
            src = chat_data["sources"][0]
            print(f"   Source 1: Page {src['page']} (Doc: {src['document_id'][:8]}...)")

        # 9. Static Frontend
        html_res = client.get("/")
        assert html_res.status_code == 200
        html = html_res.text
        assert len(html) > 0
        print(f"9. Static Frontend: Served index.html ({len(html)} bytes).")

        print("--- ALL 9 TEST CHECKS PASSED PERFECTLY ---")
