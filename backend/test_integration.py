import uuid

import pytest
from fastapi.testclient import TestClient
from pymongo.errors import PyMongoError

from database import applications, documents, users
from database import client as mongo
from main import app

client = TestClient(app)
PASSWORD = "password123"


@pytest.fixture(scope="module", autouse=True)
def need_mongo():
    try:
        mongo.admin.command("ping")
    except PyMongoError:
        pytest.skip("MongoDB is not running")

def make_user(role):
    email = f"{uuid.uuid4().hex[:8]}@example.com"
    client.post("/register", json={"email": email, "password": PASSWORD})
    users.update_one({"email": email}, {"$set": {"role": role}})
    response = client.post("/login", json={"email": email, "password": PASSWORD})
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    return email, headers


def upload(headers, application_id, filename="cv.pdf", content_type="application/pdf"):
    return client.post(
        f"/applications/{application_id}/documents",
        headers=headers,
        data={"document_type": "cv", "notes": "test"},
        files=[("files", (filename, b"%PDF-1.4 test", content_type))],
    )


def test_applicant_uploads_and_reviewer_approves():
    applicant_email, applicant = make_user("applicant")
    reviewer_email, reviewer = make_user("reviewer")
    try:
        application_id = client.post("/applications", headers=applicant).json()["id"]

        uploaded = upload(applicant, application_id)
        assert uploaded.status_code == 201
        document_id = uploaded.json()[0]["id"]

        mine = client.get("/applications", headers=applicant).json()
        assert mine[0]["documents"][0]["status"] == "Submitted"
        assert "ocr_confidence" in mine[0]["documents"][0]

        review = client.patch(
            f"/review/documents/{document_id}",
            headers=reviewer,
            json={"status": "Approved", "comment": "ok"},
        )
        assert review.status_code == 200

        detail = client.get(f"/review/applications/{application_id}", headers=reviewer)
        assert detail.json()["documents"][0]["status"] == "Approved"
    finally:
        for email in (applicant_email, reviewer_email):
            users.delete_one({"email": email})
        applications.delete_many({"owner": applicant_email})
        documents.delete_many({"owner": applicant_email})


def test_applicant_deletes_own_account_and_data():
    email, headers = make_user("applicant")
    application_id = client.post("/applications", headers=headers).json()["id"]
    assert upload(headers, application_id).status_code == 201

    response = client.delete("/me", headers=headers)
    assert response.status_code == 200
    assert users.find_one({"email": email}) is None
    assert applications.count_documents({"owner": email}) == 0
    assert documents.count_documents({"owner": email}) == 0


def test_only_applicants_can_delete_their_own_account():
    email, headers = make_user("reviewer")
    try:
        assert client.delete("/me", headers=headers).status_code == 403
        assert users.find_one({"email": email}) is not None
    finally:
        users.delete_one({"email": email})


def test_wrong_file_type_is_refused():
    email, applicant = make_user("applicant")
    try:
        application_id = client.post("/applications", headers=applicant).json()["id"]
        response = upload(applicant, application_id, "notes.txt", "text/plain")
        assert response.status_code == 400
    finally:
        users.delete_one({"email": email})
        applications.delete_many({"owner": email})


def test_applicant_cannot_use_review_routes():
    email, applicant = make_user("applicant")
    try:
        response = client.get("/review/applications", headers=applicant)
        assert response.status_code == 403
    finally:
        users.delete_one({"email": email})

def test_admin_changes_role_but_not_own():
    admin_email, admin = make_user("admin")
    user_email, _ = make_user("applicant")
    try:
        own = client.patch(
            f"/admin/users/{admin_email}/role", headers=admin, json={"role": "reviewer"}
        )
        assert own.status_code == 400

        changed = client.patch(
            f"/admin/users/{user_email}/role", headers=admin, json={"role": "reviewer"}
        )
        assert changed.status_code == 200
        assert users.find_one({"email": user_email})["role"] == "reviewer"
    finally:
        for email in (admin_email, user_email):
            users.delete_one({"email": email})


def test_upload_still_works_when_ocr_fails():
    email, applicant = make_user("applicant")
    try:
        application_id = client.post("/applications", headers=applicant).json()["id"]
        response = upload(applicant, application_id)
        assert response.status_code == 201
        stored = documents.find_one({"owner": email})
        assert stored["ocr_status"] == "failed"
        assert stored["ocr_text"] == ""
    finally:
        users.delete_one({"email": email})
        applications.delete_many({"owner": email})
        documents.delete_many({"owner": email})


def test_upload_stores_the_ocr_result(monkeypatch):
    ocr = pytest.importorskip("ocr")
    monkeypatch.setattr(
        ocr, "read_document", lambda data, filename: ocr.OcrResult(text="Hello", confidence=91.46)
    )
    email, applicant = make_user("applicant")
    try:
        application_id = client.post("/applications", headers=applicant).json()["id"]
        upload(applicant, application_id)
        stored = documents.find_one({"owner": email})
        assert stored["ocr_status"] == "done"
        assert stored["ocr_text"] == "Hello"
        assert stored["ocr_confidence"] == 91.5
    finally:
        users.delete_one({"email": email})
        applications.delete_many({"owner": email})
        documents.delete_many({"owner": email})

def test_analysis_result_is_saved_with_the_document(monkeypatch):
    import analysis

    monkeypatch.setattr(
        analysis,
        "run_prompt",
        lambda name, **values: {"type": "cv", "confidence": 0.8, "name": "Anna"},
    )
    monkeypatch.setattr(analysis, "search_knowledge", lambda query, limit=3: [])
    inserted = documents.insert_one(
        {"owner": "analysis-test@example.com", "ocr_status": "done", "ocr_text": "Anna CV"}
    )
    try:
        analysis.analyze_document(str(inserted.inserted_id))
        stored = documents.find_one({"_id": inserted.inserted_id})
        assert stored["ai_status"] == "done"
        assert stored["ai_result"]["type"] == "cv"
        assert stored["ai_result"]["fields"]["name"] == "Anna"
        assert stored["ai_result"]["verification"]["status"] == "needs_review"
    finally:
        documents.delete_one({"_id": inserted.inserted_id})

def test_reviewer_sees_the_ai_result():
    applicant_email, applicant = make_user("applicant")
    reviewer_email, reviewer = make_user("reviewer")
    try:
        application_id = client.post("/applications", headers=applicant).json()["id"]
        documents.insert_one(
            {
                "application_id": application_id,
                "owner": applicant_email,
                "document_type": "cv",
                "original_name": "cv.pdf",
                "notes": "",
                "status": "Submitted",
                "ocr_status": "done",
                "ocr_confidence": 91.5,
                "ai_status": "done",
                "ai_result": {
                    "type": "cv",
                    "confidence": 0.9,
                    "fields": {"name": "Anna"},
                    "verification": {
                        "status": "needs_review",
                        "confidence": 0.5,
                        "findings": [],
                        "sources": [],
                    },
                },
            }
        )
        detail = client.get(f"/review/applications/{application_id}", headers=reviewer).json()
        document = detail["documents"][0]
        assert document["ai_status"] == "done"
        assert document["ocr_confidence"] == 91.5
        assert document["ai_result"]["verification"]["status"] == "needs_review"
    finally:
        for email in (applicant_email, reviewer_email):
            users.delete_one({"email": email})
        applications.delete_many({"owner": applicant_email})
        documents.delete_many({"owner": applicant_email})


def test_end_to_end_upload_ai_check_and_review(monkeypatch):
    ocr = pytest.importorskip("ocr")
    import analysis

    monkeypatch.setattr(
        ocr,
        "read_document",
        lambda data, filename: ocr.OcrResult(text="Passport of Max", confidence=88.0),
    )

    def fake_prompt(name, **values):
        if name == "classify.v1":
            return {"type": "passport", "confidence": 0.9}
        if name.startswith("extract"):
            return {"name": "Max", "valid_until": "1 March 2024"}
        return {
            "status": "rejected",
            "confidence": 0.8,
            "findings": [{"statement": "Expired", "source": "validity-rules.md / Passport"}],
        }

    monkeypatch.setattr(analysis, "run_prompt", fake_prompt)
    monkeypatch.setattr(
        analysis,
        "search_knowledge",
        lambda query, limit=3: [
            {"source": "validity-rules.md", "heading": "Passport", "text": "A passport is valid when..."}
        ],
    )
    applicant_email, applicant = make_user("applicant")
    reviewer_email, reviewer = make_user("reviewer")
    try:
        application_id = client.post("/applications", headers=applicant).json()["id"]
        assert upload(applicant, application_id).status_code == 201

        detail = client.get(f"/review/applications/{application_id}", headers=reviewer).json()
        document = detail["documents"][0]
        assert document["ocr_confidence"] == 88.0
        assert document["ai_status"] == "done"
        verification = document["ai_result"]["verification"]
        assert verification["status"] == "rejected"
        assert verification["findings"][0]["source"] == "validity-rules.md / Passport"

        decision = client.patch(
            f"/review/documents/{document['id']}",
            headers=reviewer,
            json={"status": "Rejected", "comment": "Passport expired"},
        )
        assert decision.status_code == 200
        mine = client.get("/applications", headers=applicant).json()
        assert mine[0]["documents"][0]["status"] == "Rejected"
    finally:
        for email in (applicant_email, reviewer_email):
            users.delete_one({"email": email})
        applications.delete_many({"owner": applicant_email})
        documents.delete_many({"owner": applicant_email})
