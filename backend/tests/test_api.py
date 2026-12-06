"""API tests: health, auth, catalog, team CMS, payments, workers.

Covers the security-critical paths: IDOR/role enforcement, generic login
failures, webhook signature verification, and idempotent payment intents.
"""


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "ok"


def test_ready(client):
    res = client.get("/ready")
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "ready"


def test_register_and_me(client, student_token):
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {student_token}"})
    assert res.status_code == 200
    assert res.json()["data"]["email"] == "student@test.dev"
    assert res.json()["data"]["role"] == "student"


def test_register_duplicate_email_is_generic(client):
    payload = {"name": "Dup", "email": "dup@test.dev", "password": "password123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 202
    res = client.post("/api/v1/auth/register", json=payload)
    assert res.status_code == 202
    assert res.json()["data"]["verification_required"] is True


def test_login_wrong_password_generic_message(client):
    res = client.post("/api/v1/auth/login", json={"email": "student@test.dev", "password": "wrongpass"})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "invalid_credentials"


def test_login_unknown_email_same_message(client):
    res = client.post("/api/v1/auth/login", json={"email": "nobody@test.dev", "password": "whatever123"})
    assert res.status_code == 401
    assert res.json()["error"]["message"] == "Invalid email or password."


def test_me_requires_auth(client):
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401


def test_courses_list_paginated(client):
    res = client.get("/api/v1/courses")
    assert res.status_code == 200
    body = res.json()
    assert body["meta"]["total"] >= 8
    assert len(body["data"]) == body["meta"]["total"]
    # Prices are server-computed integers (BDT), never floats
    assert all(isinstance(c["price_bdt"], int) for c in body["data"])


def test_course_detail_and_404(client):
    res = client.get("/api/v1/courses/python-foundations")
    assert res.status_code == 200
    assert res.json()["data"]["slug"] == "python-foundations"
    assert client.get("/api/v1/courses/does-not-exist").status_code == 404


def test_events_and_projects(client):
    assert client.get("/api/v1/events").json()["meta"]["total"] >= 3
    assert client.get("/api/v1/projects").json()["meta"]["total"] >= 4
    assert client.get("/api/v1/bootcamps").json()["meta"]["total"] >= 2


def test_lab_paths(client):
    res = client.get("/api/v1/lab-paths")
    assert res.status_code == 200
    assert len(res.json()["data"]) == 8


def test_team_public_list_placeholders_labelled(client):
    res = client.get("/api/v1/team")
    assert res.status_code == 200
    members = res.json()["data"]
    assert len(members) >= 6
    assert all(m["placeholder"] is True for m in members)


def test_team_admin_requires_admin(client, student_token):
    res = client.get("/api/v1/admin/team", headers={"Authorization": f"Bearer {student_token}"})
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "forbidden"


def test_team_admin_crud(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    create = client.post(
        "/api/v1/admin/team",
        headers=headers,
        json={
            "name": "Test Person",
            "role": "Instructor",
            "intro": "A real test profile for the CMS.",
            "focus": "Testing the admin CMS.",
            "skills": ["Testing"],
            "order": 99,
            "published": True,
            "placeholder": False,
        },
    )
    assert create.status_code == 201, create.text
    member_id = create.json()["data"]["id"]

    update = client.patch(
        f"/api/v1/admin/team/{member_id}",
        headers=headers,
        json={"published": False},
    )
    assert update.status_code == 200
    assert update.json()["data"]["published"] is False

    delete = client.delete(f"/api/v1/admin/team/{member_id}", headers=headers)
    assert delete.status_code == 200
    assert client.patch(f"/api/v1/admin/team/{member_id}", headers=headers, json={"role": "Gone"}).status_code == 404


def test_payment_test_provider_idempotent():
    from app.modules.payments import TestProvider

    provider = TestProvider()
    a = provider.create_intent(150000, "order-123")
    b = provider.create_intent(150000, "order-123")
    assert a.intent_id == b.intent_id  # same key → same intent (safe retries)
    assert a.test_mode is True


def test_payment_webhook_signature_verification():
    from app.modules.payments import TestProvider, sign_test_webhook

    provider = TestProvider()
    body = b"test_pi_abc123\nsucceeded"
    good = provider.verify_webhook(body, sign_test_webhook(body))
    assert good.signature_valid is True
    assert good.intent_id == "test_pi_abc123"
    bad = provider.verify_webhook(body, "forged-signature")
    assert bad.signature_valid is False


def test_worker_email_test_mode():
    from app.workers.tasks import Job, run_job

    job = Job(kind="send_email", payload={"to": "a@b.dev", "subject": "Hi"}, idempotency_key="k1")
    result = run_job(job)
    assert result.status == "done"  # test mode: logged, never sent


def test_error_envelope_shape(client):
    res = client.get("/api/v1/courses/nope")
    body = res.json()
    assert "error" in body
    assert set(body["error"].keys()) == {"code", "message", "request_id"}
    assert res.headers.get("x-request-id")
