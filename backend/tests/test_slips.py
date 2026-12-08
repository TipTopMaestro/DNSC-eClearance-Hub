import base64
import pytest

from app.database import get_db
from app.repositories.users import create_user
from app.repositories.clearance import save_clearance
from app.schemas import ClearanceRecordInput
from app.security.slip_tokens import sign_slip
from app.services.clearance_service import REQUIRED_OFFICES
from app.utils.dates import utc_now


ISSUE_URL = "/api/v1/slips"
VERIFY_URL = "/api/v1/slips/verify"


def login_headers(client, username):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": username,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            "Bearer " + response.json()["access_token"]
        )
    }


def clear_student():
    with get_db() as conn:
        for office in REQUIRED_OFFICES:
            save_clearance(
                conn,
                ClearanceRecordInput(
                    student_id="2023-00104",
                    period_id=1,
                    office=office,
                    status="CLEARED",
                    reason=None
                )
            )


def create_slip(client):
    clear_student()

    response = client.post(
        ISSUE_URL,
        json={"period_id": 1},
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 201

    return response.json()


def test_student_on_hold_cannot_generate_slip(client):
    response = client.post(
        ISSUE_URL,
        json={"period_id": 1},
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "username",
    ["library01", "slipadmin"]
)
def test_issue_and_verify_slip(client, username):
    slip = create_slip(client)

    assert slip["status"] == "CLEARED"
    assert slip["student_id"] == "2023-00104"

    prefix, encoded = slip["qr_code"].split(",", 1)

    assert prefix == "data:image/png;base64"

    assert base64.b64decode(encoded).startswith(
        b"\x89PNG\r\n\x1a\n"
    )

    if username == "slipadmin":
        create_user(
            username="slipadmin",
            password="TestPassword123!",
            role="ADMIN"
        )

    response = client.post(
        VERIFY_URL,
        json={"token": slip["token"]},
        headers=login_headers(client, username)
    )

    assert response.status_code == 200
    assert response.json()["valid"] is True


@pytest.mark.parametrize(
    "scenario",
    ["tampered", "unknown", "malformed"]
)
def test_invalid_token(client, scenario):
    slip = create_slip(client)

    token = slip["token"]

    if scenario == "tampered":
        replacement = "0" if token[-1] != "0" else "1"
        token = token[:-1] + replacement

    elif scenario == "unknown":
        token = sign_slip("0" * 32)

    else:
        token = "invalid-token"

    response = client.post(
        VERIFY_URL,
        json={"token": token},
        headers=login_headers(client, "library01")
    )

    assert response.status_code == 200
    assert response.json()["valid"] is False


def test_expired_slip(client):
    slip = create_slip(client)

    with get_db() as conn:
        conn.execute("""
            UPDATE clearance_slips
            SET issued_at = ?, expires_at = ?
            WHERE slip_id = ?
        """, (
            "2020-01-01T00:00:00+00:00",
            "2020-01-02T00:00:00+00:00",
            slip["slip_id"]
        ))

    response = client.post(
        VERIFY_URL,
        json={"token": slip["token"]},
        headers=login_headers(client, "library01")
    )

    assert response.json()["valid"] is False
    assert "expired" in response.json()["reason"]


def test_revoked_slip(client):
    slip = create_slip(client)

    with get_db() as conn:
        conn.execute("""
            UPDATE clearance_slips
            SET revoked_at = ?
            WHERE slip_id = ?
        """, (
            utc_now(),
            slip["slip_id"]
        ))

    response = client.post(
        VERIFY_URL,
        json={"token": slip["token"]},
        headers=login_headers(client, "library01")
    )

    assert response.json()["valid"] is False
    assert "revoked" in response.json()["reason"]


def test_new_hold_invalidates_verification(client):
    slip = create_slip(client)

    headers = login_headers(client, "library01")

    update = client.patch(
        "/api/v1/staff/clearance/2023-00104",
        params={"period_id": 1},
        json={
            "status": "HOLD",
            "reason": "Unreturned book."
        },
        headers=headers
    )

    assert update.status_code == 200

    response = client.post(
        VERIFY_URL,
        json={"token": slip["token"]},
        headers=headers
    )

    assert response.json()["valid"] is False


def test_nonexistent_period(client):
    response = client.post(
        ISSUE_URL,
        json={"period_id": 9999},
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 404


def test_student_cannot_issue_for_another_student(client):
    response = client.post(
        ISSUE_URL,
        json={
            "period_id": 1,
            "student_id": "2023-00105"
        },
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 422


def test_student_cannot_verify_slips(client):
    response = client.post(
        VERIFY_URL,
        json={"token": "example-token"},
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 403


def test_staff_cannot_issue_slips(client):
    response = client.post(
        ISSUE_URL,
        json={"period_id": 1},
        headers=login_headers(client, "library01")
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "url,body",
    [
        (ISSUE_URL, {"period_id": 1}),
        (VERIFY_URL, {"token": "example-token"})
    ]
)
def test_missing_authentication(client, url, body):
    response = client.post(url, json=body)

    assert response.status_code == 401