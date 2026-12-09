
import sqlite3
import pytest

from datetime import datetime, timezone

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


STUDENT_ID = "2023-00104"

PERIOD_ID = 1


# ==================================================
# TEST HELPERS
# ==================================================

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
            "Bearer "
            + response.json()["access_token"]
        )
    }


def clear_student(period_id=PERIOD_ID):

    with get_db() as conn:

        for office in REQUIRED_OFFICES:

            save_clearance(
                conn,
                ClearanceRecordInput(
                    student_id=STUDENT_ID,
                    period_id=period_id,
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


# ==================================================
# TEST 1: MANUAL HOLD TEMPORARILY INVALIDATES SLIP
# ==================================================

def test_manual_hold_temporarily_invalidates_slip(
    client
):

    clear_student()

    slip = issue_slip(
        STUDENT_ID,
        PERIOD_ID
    )

    headers = login_headers(
        client,
        "library01"
    )

    url = (
        f"/api/v1/staff/clearance/{STUDENT_ID}"
    )

    # Initially valid.
    assert verify_slip(
        slip["token"]
    )["valid"] is True

    # Place a HOLD through the Staff API.
    response = client.patch(
        url,
        params={
            "period_id": PERIOD_ID
        },
        json={
            "status": "HOLD",
            "reason": "Unreturned book."
        },
        headers=headers
    )

    assert response.status_code == 200

    # The slip becomes temporarily invalid.
    verification = verify_slip(
        slip["token"]
    )

    assert verification["valid"] is False

    assert verification["reason"] == (
        "Student clearance is no longer complete."
    )

    # An ordinary HOLD must not permanently
    # revoke the clearance slip.
    assert_not_revoked(
        slip["slip_id"]
    )

    # Resolve the outstanding obligation.
    response = client.patch(
        url,
        params={
            "period_id": PERIOD_ID
        },
        json={
            "status": "CLEARED",
            "reason": None
        },
        headers=headers
    )

    assert response.status_code == 200

    # The original unexpired slip is valid again.
    verification = verify_slip(
        slip["token"]
    )

    assert verification["valid"] is True

    assert_not_revoked(
        slip["slip_id"]
    )


# ==================================================
# TESTS 2 AND 3: LIBRARY AND ACCOUNTING IMPORT AUDITS
# ==================================================

@pytest.mark.parametrize(
    "office,filename",
    [
        ("ACCOUNTING", "accounting.csv"),
        ("LIBRARY", "library.xml")
    ]
)
def test_import_audit_and_clearance_verification(
    official_import_period,
    signed_manifest,
    accounting_export,
    library_export,
    office,
    filename
):

    period_id = official_import_period

    clear_student(period_id)

    slip = issue_slip(
        STUDENT_ID,
        period_id
    )

    # Initially, all offices are cleared.
    assert verify_slip(
        slip["token"]
    )["valid"] is True

    # Prepare official source-format exports.
    if office == "ACCOUNTING":

        hold_data = accounting_export(
            "1500.00"
        )

        clear_data = accounting_export(
            "0.00"
        )

    else:

        hold_data = library_export(
            "2",
            "50.00"
        )

        clear_data = library_export(
            "0",
            "0.00"
        )

    # Generate the first signed import batch.
    hold_manifest = signed_manifest(
        hold_data,
        office,
        filename,
        1,
        created_at="2026-11-20T14:00:00+00:00"
    )

    hold_result = import_signed_file(
        hold_data,
        hold_manifest,
        filename,
        period_id
    )

    assert hold_result["accepted"] == 1

    assert hold_result["rejected"] == 0

    # Imported HOLD temporarily invalidates
    # the student's clearance slip.
    verification = verify_slip(
        slip["token"]
    )

    assert verification["valid"] is False

    assert verification["reason"] == (
        "Student clearance is no longer complete."
    )

    assert_not_revoked(
        slip["slip_id"]
    )

    # Generate a strictly newer authenticated export.
    clear_manifest = signed_manifest(
        clear_data,
        office,
        filename,
        1,
        created_at="2026-11-20T14:00:01+00:00"
    )

    clear_result = import_signed_file(
        clear_data,
        clear_manifest,
        filename,
        period_id
    )

    assert clear_result["accepted"] == 1

    assert clear_result["rejected"] == 0

    # The original unexpired slip becomes valid again.
    assert verify_slip(
        slip["token"]
    )["valid"] is True

    assert_not_revoked(
        slip["slip_id"]
    )

    # Verify imported clearance audit history.
    with get_db() as conn:

        rows = conn.execute("""
            SELECT
                batch_id,
                old_status,
                new_status

            FROM import_clearance_audits

            WHERE student_id = ?

            ORDER BY audit_id
        """, (STUDENT_ID,)).fetchall()

    assert len(rows) == 2

    # First import: CLEARED -> HOLD.
    assert rows[0]["batch_id"] == (
        hold_result["batch_id"]
    )

    assert rows[0]["old_status"] == "CLEARED"

    assert rows[0]["new_status"] == "HOLD"

    # Second import: HOLD -> CLEARED.
    assert rows[1]["batch_id"] == (
        clear_result["batch_id"]
    )

    assert rows[1]["old_status"] == "HOLD"

    assert rows[1]["new_status"] == "CLEARED"


# ==================================================
# TEST 4: INITIAL IMPORTED CLEARANCE AUDIT
# ==================================================

def test_first_import_records_null_previous_status(
    official_import_period,
    signed_manifest,
    accounting_export
):

    data = accounting_export(
        "0.00"
    )

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    result = import_signed_file(
        data,
        manifest,
        "accounting.csv",
        official_import_period
    )

    assert result["accepted"] == 1

    assert result["rejected"] == 0

    with get_db() as conn:

        audit = conn.execute("""
            SELECT
                old_status,
                new_status

            FROM import_clearance_audits

            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()

    assert audit is not None

    # No previous Accounting clearance record.
    assert audit["old_status"] is None

    assert audit["new_status"] == "CLEARED"


# ==================================================
# TEST 5: IMPORT TRANSACTION ROLLBACK
# ==================================================

def test_failed_import_audit_rolls_back_clearance(
    official_import_period,
    signed_manifest,
    accounting_export
):

    period_id = official_import_period

    clear_student(period_id)

    slip = issue_slip(
        STUDENT_ID,
        period_id
    )

    data = accounting_export(
        "1500.00"
    )

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    # Simulate an audit failure in the test database.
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

    # The entire import must fail transactionally.
    with pytest.raises(
        sqlite3.IntegrityError,
        match="Simulated audit failure"
    ):

        import_signed_file(
            data,
            manifest,
            "accounting.csv",
            period_id
        )

    # A failed import must not invalidate
    # the previously valid clearance slip.
    assert verify_slip(
        slip["token"]
    )["valid"] is True

    assert_not_revoked(
        slip["slip_id"]
    )

    with get_db() as conn:

        record = conn.execute("""
            SELECT status

            FROM clearance_records

            WHERE student_id = ?
                AND period_id = ?
                AND office = 'ACCOUNTING'
        """, (
            STUDENT_ID,
            period_id
        )).fetchone()

        # Batch metadata, nonce receipts and audits
        # must all be rolled back.
        for table in (
            "import_batches",
            "starter_import_receipts",
            "import_clearance_audits",
            "import_rejections",
            "import_upload_actors"
        ):

            total = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert total == 0

    assert record is not None

    # Existing clearance must remain unchanged.
    assert record["status"] == "CLEARED"


# ==================================================
# TEST 6: COMBINED ADMIN AUDIT HISTORY
# ==================================================

def test_admin_audit_contains_both_sources(
    client,
    official_import_period,
    signed_manifest,
    accounting_export
):

    period_id = official_import_period

    # Create a manual clearance decision.
    response = client.patch(
        f"/api/v1/staff/clearance/{STUDENT_ID}",
        params={
            "period_id": period_id
        },
        json={
            "status": "CLEARED",
            "reason": None
        },
        headers=login_headers(
            client,
            "library01"
        )
    )

    assert response.status_code == 200

    # Create an imported clearance decision.
    data = accounting_export(
        "1500.00"
    )

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    result = import_signed_file(
        data,
        manifest,
        "accounting.csv",
        period_id
    )

    assert result["accepted"] == 1

    # Create an authorized Admin account.
    create_user(
        username="integrityadmin",
        password="TestPassword123!",
        role="ADMIN"
    )

    headers = login_headers(
        client,
        "integrityadmin"
    )

    # Retrieve the combined audit history.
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

    # Verify manual decision provenance.
    assert manual["student_id"] == "******0104"
    assert manual["username"] == "library01"

    assert manual["actor_user_id"] is not None

    assert manual["batch_id"] is None

    # Verify automated import provenance.
    assert imported["student_id"] == "******0104"
    assert imported["username"] == "SYSTEM_IMPORT"

    assert imported["actor_user_id"] is None

    assert imported["office"] == "ACCOUNTING"

    assert imported["batch_id"] == (
        result["batch_id"]
    )

    # Verify combined pagination.
    first_page = client.get(
        "/api/v1/admin/audit",
        params={
            "limit": 1,
            "offset": 0
        },
        headers=headers
    )

    second_page = client.get(
        "/api/v1/admin/audit",
        params={
            "limit": 1,
            "offset": 1
        },
        headers=headers
    )

    assert first_page.status_code == 200

    assert second_page.status_code == 200

    assert len(first_page.json()) == 1

    assert len(second_page.json()) == 1

    assert (
        first_page.json()[0]["source"]
        != second_page.json()[0]["source"]
    )


# ==================================================
# TEST 7: REJECTED RECORDS DO NOT CREATE AUDITS
# ==================================================

def test_rejected_import_does_not_create_audit(
    official_import_period,
    signed_manifest,
    accounting_export
):

    period_id = official_import_period

    clear_student(period_id)

    slip = issue_slip(
        STUDENT_ID,
        period_id
    )

    # Generate a structurally valid CSV containing
    # an invalid negative financial amount.
    data = accounting_export(
        "-100.00"
    )

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    result = import_signed_file(
        data,
        manifest,
        "accounting.csv",
        period_id
    )

    assert result["accepted"] == 0

    assert result["rejected"] == 1

    with get_db() as conn:

        audit_count = conn.execute("""
            SELECT COUNT(*)

            FROM import_clearance_audits

            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()[0]

        rejection_count = conn.execute("""
            SELECT COUNT(*)

            FROM import_rejections

            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()[0]

        record = conn.execute("""
            SELECT status

            FROM clearance_records

            WHERE student_id = ?
                AND period_id = ?
                AND office = 'ACCOUNTING'
        """, (
            STUDENT_ID,
            period_id
        )).fetchone()

    # Rejected records must not create
    # clearance decision audit entries.
    assert audit_count == 0

    # Rejected records must still be logged.
    assert rejection_count == 1

    assert record is not None

    # Existing clearance decisions remain unchanged.
    assert record["status"] == "CLEARED"

    # The previously valid slip remains valid.
    assert verify_slip(
        slip["token"]
    )["valid"] is True


# ==================================================
# TEST 8: EXPLICIT REVOCATION REMAINS PERMANENT
# ==================================================

def test_explicit_revocation_remains_permanent(
    client
):

    clear_student()

    slip = issue_slip(
        STUDENT_ID,
        PERIOD_ID
    )

    # Simulate explicit revocation in the test DB.
    with get_db() as conn:

        conn.execute("""
            UPDATE clearance_slips

            SET revoked_at = ?

            WHERE slip_id = ?
        """, (
            datetime.now(
                timezone.utc
            ).isoformat(),
            slip["slip_id"]
        ))

    # Reapplying cleared decisions must not restore
    # a permanently revoked clearance slip.
    clear_student()

    verification = verify_slip(
        slip["token"]
    )

    assert verification["valid"] is False

    assert "revoked" in verification["reason"]

    # A new clearance slip may still be issued
    # when the student satisfies all requirements.
    new_slip = issue_slip(
        STUDENT_ID,
        PERIOD_ID
    )

    assert verify_slip(
        new_slip["token"]
    )["valid"] is True
