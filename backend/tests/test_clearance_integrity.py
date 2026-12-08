
import sqlite3
import pytest

from datetime import datetime, timedelta, timezone

from app.database import get_db
from app.schemas import ClearanceRecordInput

from app.repositories.clearance import save_clearance
from app.repositories.users import create_user

from app.services.clearance_service import REQUIRED_OFFICES

from app.services.slip_service import (
    issue_slip,
    verify_slip
)

from app.services.import_service import import_signed_file
from app.security.manifests import build_manifest

import app.security.manifests as manifests


STUDENT_ID = "2023-00104"
PERIOD_ID = 1


# --------------------------------------------------
# Test Helpers
# --------------------------------------------------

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
                    student_id=STUDENT_ID,
                    period_id=PERIOD_ID,
                    office=office,
                    status="CLEARED",
                    reason=None
                )
            )


def assert_not_revoked(slip_id):
    with get_db() as conn:
        slip = conn.execute("""
            SELECT revoked_at
            FROM clearance_slips
            WHERE slip_id = ?
        """, (slip_id,)).fetchone()

    assert slip is not None
    assert slip["revoked_at"] is None


# --------------------------------------------------
# Test 1: Temporary invalidation through manual HOLD
# --------------------------------------------------

def test_manual_hold_temporarily_invalidates_slip(client):
    clear_student()

    slip = issue_slip(STUDENT_ID, PERIOD_ID)

    headers = login_headers(client, "library01")

    url = f"/api/v1/staff/clearance/{STUDENT_ID}"

    # Initially valid.
    assert verify_slip(slip["token"])["valid"] is True

    # Place a HOLD through the Staff API.
    response = client.patch(
        url,
        params={"period_id": PERIOD_ID},
        json={
            "status": "HOLD",
            "reason": "Unreturned book."
        },
        headers=headers
    )

    assert response.status_code == 200

    # The slip is invalid while clearance is incomplete.
    verification = verify_slip(slip["token"])

    assert verification["valid"] is False

    assert verification["reason"] == (
        "Student clearance is no longer complete."
    )

    # A normal HOLD must not permanently revoke the slip.
    assert_not_revoked(slip["slip_id"])

    # Resolve the outstanding obligation.
    response = client.patch(
        url,
        params={"period_id": PERIOD_ID},
        json={
            "status": "CLEARED",
            "reason": None
        },
        headers=headers
    )

    assert response.status_code == 200

    # The original unexpired slip becomes valid again.
    verification = verify_slip(slip["token"])

    assert verification["valid"] is True

    assert_not_revoked(slip["slip_id"])


# --------------------------------------------------
# Tests 2 and 3: Library and Accounting import audits
# --------------------------------------------------

@pytest.mark.parametrize(
    "office,filename,hold_data,clear_data",
    [
        (
            "ACCOUNTING",
            "accounting.csv",
            b"student_no,balance\n2023-00104,1500.00\n",
            b"student_no,balance\n2023-00104,0.00\n"
        ),
        (
            "LIBRARY",
            "library.xml",

            b"<library>"
            b'<student id="2023-00104">'
            b"<unreturned_books>2</unreturned_books>"
            b"<unpaid_fines>50.00</unpaid_fines>"
            b"</student></library>",

            b"<library>"
            b'<student id="2023-00104">'
            b"<unreturned_books>0</unreturned_books>"
            b"<unpaid_fines>0.00</unpaid_fines>"
            b"</student></library>"
        )
    ]
)
def test_import_audit_and_clearance_verification(
    client,
    monkeypatch,
    office,
    filename,
    hold_data,
    clear_data
):
    clear_student()

    slip = issue_slip(STUDENT_ID, PERIOD_ID)

    now = datetime.now(timezone.utc).replace(
        microsecond=0
    )

    assert verify_slip(slip["token"])["valid"] is True

    # Generate the first signed import batch.
    monkeypatch.setattr(
        manifests,
        "utc_now",
        lambda: (
            now - timedelta(seconds=2)
        ).isoformat()
    )

    hold_manifest = build_manifest(
        hold_data,
        office,
        PERIOD_ID,
        filename
    )

    result = import_signed_file(
        hold_data,
        hold_manifest,
        filename
    )

    assert result["accepted"] == 1
    assert result["rejected"] == 0

    # Imported HOLD temporarily invalidates the slip.
    verification = verify_slip(slip["token"])

    assert verification["valid"] is False

    assert verification["reason"] == (
        "Student clearance is no longer complete."
    )

    assert_not_revoked(slip["slip_id"])

    # Generate a strictly newer import batch.
    monkeypatch.setattr(
        manifests,
        "utc_now",
        lambda: (
            now - timedelta(seconds=1)
        ).isoformat()
    )

    clear_manifest = build_manifest(
        clear_data,
        office,
        PERIOD_ID,
        filename
    )

    result = import_signed_file(
        clear_data,
        clear_manifest,
        filename
    )

    assert result["accepted"] == 1
    assert result["rejected"] == 0

    # The existing unexpired slip is valid again.
    assert verify_slip(slip["token"])["valid"] is True

    assert_not_revoked(slip["slip_id"])

    # Verify the imported clearance audit history.
    with get_db() as conn:
        rows = conn.execute("""
            SELECT batch_id, old_status, new_status
            FROM import_clearance_audits
            WHERE student_id = ?
            ORDER BY audit_id
        """, (STUDENT_ID,)).fetchall()

    assert len(rows) == 2

    assert rows[0]["batch_id"] == hold_manifest["batch_id"]
    assert rows[0]["old_status"] == "CLEARED"
    assert rows[0]["new_status"] == "HOLD"

    assert rows[1]["batch_id"] == clear_manifest["batch_id"]
    assert rows[1]["old_status"] == "HOLD"
    assert rows[1]["new_status"] == "CLEARED"


# --------------------------------------------------
# Test 4: Initial imported clearance audit
# --------------------------------------------------

def test_first_import_records_null_previous_status(client):
    data = (
        b"student_no,balance\n"
        b"2023-00104,0.00\n"
    )

    manifest = build_manifest(
        data,
        "ACCOUNTING",
        PERIOD_ID,
        "accounting.csv"
    )

    result = import_signed_file(
        data,
        manifest,
        "accounting.csv"
    )

    assert result["accepted"] == 1

    with get_db() as conn:
        audit = conn.execute("""
            SELECT old_status, new_status
            FROM import_clearance_audits
            WHERE batch_id = ?
        """, (manifest["batch_id"],)).fetchone()

    assert audit is not None
    assert audit["old_status"] is None
    assert audit["new_status"] == "CLEARED"


# --------------------------------------------------
# Test 5: Import transaction rollback
# --------------------------------------------------

def test_failed_import_audit_rolls_back_clearance(client):
    clear_student()

    slip = issue_slip(STUDENT_ID, PERIOD_ID)

    data = (
        b"student_no,balance\n"
        b"2023-00104,1500.00\n"
    )

    manifest = build_manifest(
        data,
        "ACCOUNTING",
        PERIOD_ID,
        "accounting.csv"
    )

    # Simulate an audit failure in the temporary test DB.
    with get_db() as conn:
        conn.execute("""
            CREATE TRIGGER fail_import_audit

            BEFORE INSERT ON import_clearance_audits

            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Simulated audit failure'
                );
            END;
        """)

    with pytest.raises(
        sqlite3.IntegrityError,
        match="Simulated audit failure"
    ):
        import_signed_file(
            data,
            manifest,
            "accounting.csv"
        )

    # The failed import must not invalidate the slip.
    assert verify_slip(slip["token"])["valid"] is True

    assert_not_revoked(slip["slip_id"])

    with get_db() as conn:
        batch = conn.execute("""
            SELECT batch_id
            FROM import_batches
            WHERE batch_id = ?
        """, (manifest["batch_id"],)).fetchone()

        record = conn.execute("""
            SELECT status
            FROM clearance_records
            WHERE student_id = ?
                AND period_id = ?
                AND office = 'ACCOUNTING'
        """, (STUDENT_ID, PERIOD_ID)).fetchone()

        audits = conn.execute("""
            SELECT COUNT(*) AS total
            FROM import_clearance_audits
            WHERE batch_id = ?
        """, (manifest["batch_id"],)).fetchone()

    assert batch is None
    assert record["status"] == "CLEARED"
    assert audits["total"] == 0


# --------------------------------------------------
# Test 6: Combined Admin audit history
# --------------------------------------------------

def test_admin_audit_contains_both_sources(client):
    # Create a manual clearance decision.
    response = client.patch(
        f"/api/v1/staff/clearance/{STUDENT_ID}",
        params={"period_id": PERIOD_ID},
        json={
            "status": "CLEARED",
            "reason": None
        },
        headers=login_headers(client, "library01")
    )

    assert response.status_code == 200

    # Create an imported clearance decision.
    data = (
        b"student_no,balance\n"
        b"2023-00104,1500.00\n"
    )

    manifest = build_manifest(
        data,
        "ACCOUNTING",
        PERIOD_ID,
        "accounting.csv"
    )

    import_signed_file(
        data,
        manifest,
        "accounting.csv"
    )

    create_user(
        username="integrityadmin",
        password="TestPassword123!",
        role="ADMIN"
    )

    headers = login_headers(
        client,
        "integrityadmin"
    )

    response = client.get(
        "/api/v1/admin/audit",
        headers=headers
    )

    assert response.status_code == 200

    rows = response.json()

    manual = next(
        row for row in rows
        if row["source"] == "MANUAL"
    )

    imported = next(
        row for row in rows
        if row["source"] == "IMPORT"
    )

    assert manual["username"] == "library01"
    assert manual["actor_user_id"] is not None
    assert manual["batch_id"] is None

    assert imported["username"] == "SYSTEM_IMPORT"
    assert imported["actor_user_id"] is None
    assert imported["office"] == "ACCOUNTING"
    assert imported["batch_id"] == manifest["batch_id"]

    # Verify combined pagination.
    first_page = client.get(
        "/api/v1/admin/audit",
        params={"limit": 1, "offset": 0},
        headers=headers
    )

    second_page = client.get(
        "/api/v1/admin/audit",
        params={"limit": 1, "offset": 1},
        headers=headers
    )

    assert first_page.status_code == 200
    assert second_page.status_code == 200

    assert len(first_page.json()) == 1
    assert len(second_page.json()) == 1

    assert (
        first_page.json()[0]["source"] !=
        second_page.json()[0]["source"]
    )


# --------------------------------------------------
# Test 7: Rejected records do not create decision audits
# --------------------------------------------------

def test_rejected_import_does_not_create_audit(client):
    clear_student()

    slip = issue_slip(STUDENT_ID, PERIOD_ID)

    data = (
        b"student_no,balance\n"
        b"2023-00104,-100.00\n"
    )

    manifest = build_manifest(
        data,
        "ACCOUNTING",
        PERIOD_ID,
        "accounting.csv"
    )

    result = import_signed_file(
        data,
        manifest,
        "accounting.csv"
    )

    assert result["accepted"] == 0
    assert result["rejected"] == 1

    with get_db() as conn:
        audit = conn.execute("""
            SELECT COUNT(*) AS total
            FROM import_clearance_audits
            WHERE batch_id = ?
        """, (manifest["batch_id"],)).fetchone()

        rejection = conn.execute("""
            SELECT COUNT(*) AS total
            FROM import_rejections
            WHERE batch_id = ?
        """, (manifest["batch_id"],)).fetchone()

        record = conn.execute("""
            SELECT status
            FROM clearance_records
            WHERE student_id = ?
                AND period_id = ?
                AND office = 'ACCOUNTING'
        """, (STUDENT_ID, PERIOD_ID)).fetchone()

    assert audit["total"] == 0
    assert rejection["total"] == 1

    # Current incremental import policy:
    # A rejected record does not overwrite existing clearance.
    assert record["status"] == "CLEARED"

    assert verify_slip(slip["token"])["valid"] is True


# --------------------------------------------------
# Test 8: Explicit revocation remains permanent
# --------------------------------------------------

def test_explicit_revocation_remains_permanent(client):
    clear_student()

    slip = issue_slip(STUDENT_ID, PERIOD_ID)

    # Simulate an explicitly revoked slip in the test DB.
    with get_db() as conn:
        conn.execute("""
            UPDATE clearance_slips
            SET revoked_at = ?
            WHERE slip_id = ?
        """, (
            datetime.now(timezone.utc).isoformat(),
            slip["slip_id"]
        ))

    # Reapplying cleared decisions must not restore it.
    clear_student()

    verification = verify_slip(slip["token"])

    assert verification["valid"] is False
    assert "revoked" in verification["reason"]

    # A new slip is still eligible for issuance.
    new_slip = issue_slip(STUDENT_ID, PERIOD_ID)

    assert verify_slip(new_slip["token"])["valid"] is True
