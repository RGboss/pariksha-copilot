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


def test_daily_module(monkeypatch):
    """Verifies daily study plan, progress, exam news/feed and deadline tracking."""
    monkeypatch.setenv("DAILY_AI_ENABLED", "0")
    monkeypatch.setenv("DAILY_LIVE_FETCH", "0")

    with TestClient(app) as client:
        uid = uuid.uuid4().hex[:8]
        signup = client.post("/api/auth/signup", json={
            "name": "Daily Aspirant",
            "email": f"daily.suite.{uid}@portal.in",
            "password": "Password123!",
            "target_exam": "SEBI Grade A (IT Stream)",
        })
        assert signup.status_code == 200, signup.text
        headers = {"Authorization": f"Bearer {signup.json()['token']}"}
        day = "2030-01-15"

        # 1. Deterministic daily plan (AI disabled -> curated fallback)
        plan_res = client.get("/api/daily/plan", params={"date": day}, headers=headers)
        assert plan_res.status_code == 200, plan_res.text
        plan = plan_res.json()
        assert plan["provider"] == "fallback"
        assert plan["ai_used"] is False
        assert plan["exam"] == "SEBI Grade A (IT Stream)"
        assert len(plan["sessions"]) >= 4
        assert plan["total_minutes"] > 0
        assert plan["plan"]["date"] == day
        first_ids = [s["id"] for s in plan["sessions"]]

        plan_again = client.get("/api/daily/plan", params={"date": day}, headers=headers).json()
        assert [s["id"] for s in plan_again["sessions"]] == first_ids
        assert [s["title"] for s in plan_again["sessions"]] == [s["title"] for s in plan["sessions"]]

        # Public (tokenless) plan still works
        public_plan = client.get("/api/daily/plan", params={"date": day, "exam": "UPSC CSE"})
        assert public_plan.status_code == 200
        assert public_plan.json()["exam"] == "UPSC CSE"

        # 2. Progress tracking + persistence in next plan call
        first_session = plan["sessions"][0]["id"]
        prog_res = client.post(
            "/api/daily/plan/progress",
            headers=headers,
            json={"item_id": first_session, "completed": True, "date": day},
        )
        assert prog_res.status_code == 200, prog_res.text
        prog = prog_res.json()
        assert prog["completed"] is True
        assert prog["progress"]["completed_sessions"] >= 1
        assert prog["progress"]["completion_rate"] > 0
        assert prog["progress"]["streak_days"] >= 1

        refreshed = client.get("/api/daily/plan", params={"date": day}, headers=headers).json()
        first_after = next(s for s in refreshed["sessions"] if s["id"] == first_session)
        assert first_after["completed"] is True
        assert refreshed["progress"]["completed_sessions"] == 1

        # 3. Gov exam news, study material & previous papers feed (deterministic fallback)
        news_res = client.get("/api/daily/news", params={"date": day, "limit": 12})
        assert news_res.status_code == 200, news_res.text
        news = news_res.json()
        assert news["source"] == "curated"
        assert news["count"] >= 6
        types = {item["type"] for item in news["items"]}
        assert {"news", "material", "paper"}.issubset(types)
        for item in news["items"]:
            assert item["title"] and item["summary"] and item["url"].startswith("http")
        news_again = client.get("/api/daily/news", params={"date": day, "limit": 12}).json()
        assert [i["id"] for i in news_again["items"]] == [i["id"] for i in news["items"]]

        materials = client.get(
            "/api/daily/news", params={"date": day, "category": "material", "limit": 10}
        ).json()
        assert materials["items"]
        assert all(i["type"] == "material" for i in materials["items"])

        # 4. Deadlines: official list + custom deadline + user isolation
        deadlines = client.get(
            "/api/daily/deadlines", params={"date": day}, headers=headers
        ).json()
        assert deadlines["status"] == "success"
        assert deadlines["count"] >= 5
        days_lefts = [d["days_left"] for d in deadlines["deadlines"]]
        assert days_lefts == sorted(days_lefts)
        assert all(v >= 0 for v in days_lefts)

        create_res = client.post(
            "/api/daily/deadlines",
            headers=headers,
            json={
                "title": "My SEBI Mock Test",
                "exam_name": "SEBI Grade A",
                "deadline_date": "2030-01-20",
                "description": "Full-length CBT mock",
            },
        )
        assert create_res.status_code == 200, create_res.text
        custom = create_res.json()["deadline"]
        assert custom["deadline_date"] == "2030-01-20"
        assert custom["source"] == "user"

        with_custom = client.get(
            "/api/daily/deadlines", params={"date": day}, headers=headers
        ).json()
        match = next(d for d in with_custom["deadlines"] if d["id"] == custom["id"])
        assert match["days_left"] == 5
        assert match["urgency"] == "critical"

        # Another user must not see this custom deadline
        uid2 = uuid.uuid4().hex[:8]
        other = client.post("/api/auth/signup", json={
            "name": "Other Aspirant",
            "email": f"daily.other.{uid2}@portal.in",
            "password": "Password123!",
            "target_exam": "RBI Grade B",
        }).json()
        other_headers = {"Authorization": f"Bearer {other['token']}"}
        other_deadlines = client.get(
            "/api/daily/deadlines", params={"date": day}, headers=other_headers
        ).json()
        assert all(d["id"] != custom["id"] for d in other_deadlines["deadlines"])

        # Delete custom deadline
        del_res = client.delete(f"/api/daily/deadlines/{custom['id']}", headers=headers)
        assert del_res.status_code == 200
        assert client.delete(f"/api/daily/deadlines/{custom['id']}", headers=headers).status_code == 404

        # Invalid deadline payload rejected
        bad = client.post(
            "/api/daily/deadlines",
            headers=headers,
            json={"title": "Bad Date", "deadline_date": "not-a-date"},
        )
        assert bad.status_code == 422
