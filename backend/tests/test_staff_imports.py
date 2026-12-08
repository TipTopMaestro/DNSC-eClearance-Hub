
import pytest

from app.database import get_db
from app.repositories.users import create_user

from app.security.manifests import build_manifest
from app.services.import_service import import_signed_file

import app.security.manifests as manifests


URL = "/api/v1/staff/imports"

PERIOD_ID = 1

STUDENT_ID = "2023-00104"

PASSWORD = "TestPassword123!"


CSV_DATA = (
    b"student_no,balance\n"
    b"2023-00104,1500.00\n"
)


XML_DATA = (
    b"<library>"
    b'<student id="2023-00104">'
    b"<unreturned_books>2</unreturned_books>"
    b"<unpaid_fines>50.00</unpaid_fines>"
    b"</student>"
    b"</library>"
)


def login_headers(client, username):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": username,
            "password": PASSWORD
        }
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            "Bearer " + response.json()["access_token"]
        ),
        "Content-Type": "application/octet-stream"
    }


def upload(
    client,
    username,
    filename,
    data,
    period_id=PERIOD_ID
):
    return client.post(
        URL,
        params={
            "period_id": period_id,
            "filename": filename
        },
        content=data,
        headers=login_headers(client, username)
    )


def create_staff(username, office):
    create_user(
        username=username,
        password=PASSWORD,
        role="STAFF",
        office=office
    )


def assert_no_batches():
    with get_db() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total
            FROM import_batches
        """).fetchone()

    assert row["total"] == 0


# --------------------------------------------------
# Successful authorized imports
# --------------------------------------------------

@pytest.mark.parametrize(
    "username,office,filename,data",
    [
        (
            "library01",
            "LIBRARY",
            "library.xml",
            XML_DATA
        ),
        (
            "accounting01",
            "ACCOUNTING",
            "accounting.csv",
            CSV_DATA
        )
    ]
)
def test_authorized_office_upload(
    client,
    username,
    office,
    filename,
    data
):
    if office == "ACCOUNTING":
        create_staff(username, office)

    response = upload(
        client,
        username,
        filename,
        data
    )

    assert response.status_code == 201

    result = response.json()

    assert result["office"] == office
    assert result["accepted"] == 1
    assert result["rejected"] == 0
    assert result["source"] == "UPLOAD"

    with get_db() as conn:
        record = conn.execute("""
            SELECT office, status
            FROM clearance_records
            WHERE student_id = ?
                AND period_id = ?
        """, (
            STUDENT_ID,
            PERIOD_ID
        )).fetchall()

        actor = conn.execute("""
            SELECT u.username
            FROM import_upload_actors AS p
            JOIN users AS u
                ON p.actor_user_id = u.user_id
            WHERE p.batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()

        audit = conn.execute("""
            SELECT new_status
            FROM import_clearance_audits
            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()

    # Only the assigned office was modified.
    assert len(record) == 1
    assert record[0]["office"] == office
    assert record[0]["status"] == "HOLD"

    assert actor["username"] == username
    assert audit["new_status"] == "HOLD"


# --------------------------------------------------
# Authorization tests
# --------------------------------------------------

def test_upload_requires_authentication(client):
    response = client.post(
        URL,
        params={
            "period_id": PERIOD_ID,
            "filename": "library.xml"
        },
        content=XML_DATA,
        headers={
            "Content-Type": "application/octet-stream"
        }
    )

    assert response.status_code == 401

    assert_no_batches()


@pytest.mark.parametrize(
    "username,role,office",
    [
        ("student01", "STUDENT", None),
        ("registrar01", "STAFF", "REGISTRAR"),
        ("affairs01", "STAFF", "STUDENT_AFFAIRS"),
        ("uploadadmin", "ADMIN", None)
    ]
)
def test_unauthorized_users_cannot_upload(
    client,
    username,
    role,
    office
):
    if role == "STAFF":
        create_staff(username, office)

    elif role == "ADMIN":
        create_user(
            username=username,
            password=PASSWORD,
            role="ADMIN"
        )

    response = upload(
        client,
        username,
        "library.xml",
        XML_DATA
    )

    assert response.status_code == 403

    assert_no_batches()


@pytest.mark.parametrize(
    "username,filename,data",
    [
        (
            "library01",
            "accounting.csv",
            CSV_DATA
        ),
        (
            "accounting01",
            "library.xml",
            XML_DATA
        )
    ]
)
def test_office_file_type_restriction(
    client,
    username,
    filename,
    data
):
    if username == "accounting01":
        create_staff(
            username,
            "ACCOUNTING"
        )

    response = upload(
        client,
        username,
        filename,
        data
    )

    assert response.status_code == 400

    assert_no_batches()


# --------------------------------------------------
# File validation
# --------------------------------------------------

def test_empty_upload(client):
    response = upload(
        client,
        "library01",
        "library.xml",
        b""
    )

    assert response.status_code == 400

    assert_no_batches()


def test_oversized_upload(client):
    response = upload(
        client,
        "library01",
        "library.xml",
        b"x" * 1_000_001
    )

    assert response.status_code == 413

    assert_no_batches()


def test_malformed_xml_upload(client):
    response = upload(
        client,
        "library01",
        "library.xml",
        b"<library><student>"
    )

    assert response.status_code == 400

    assert_no_batches()


def test_invalid_csv_headers(client):
    create_staff(
        "accounting01",
        "ACCOUNTING"
    )

    response = upload(
        client,
        "accounting01",
        "accounting.csv",
        b"invalid,headers\n123,456\n"
    )

    assert response.status_code == 400

    assert_no_batches()


def test_invalid_filename(client):
    response = upload(
        client,
        "library01",
        "../library.xml",
        XML_DATA
    )

    assert response.status_code == 422

    assert_no_batches()


def test_nonexistent_period(client):
    response = upload(
        client,
        "library01",
        "library.xml",
        XML_DATA,
        period_id=999999
    )

    assert response.status_code == 400

    assert_no_batches()


def test_unsupported_content_type(client):
    headers = login_headers(
        client,
        "library01"
    )

    headers["Content-Type"] = "text/plain"

    response = client.post(
        URL,
        params={
            "period_id": PERIOD_ID,
            "filename": "library.xml"
        },
        content=XML_DATA,
        headers=headers
    )

    assert response.status_code == 415

    assert_no_batches()


# --------------------------------------------------
# Partial acceptance and rejection handling
# --------------------------------------------------

def test_upload_with_rejected_record(client):
    create_staff(
        "accounting01",
        "ACCOUNTING"
    )

    data = (
        CSV_DATA +
        b"104,-100.00\n"
    )

    response = upload(
        client,
        "accounting01",
        "accounting.csv",
        data
    )

    assert response.status_code == 201

    result = response.json()

    assert result["accepted"] == 1
    assert result["rejected"] == 1

    with get_db() as conn:
        rejections = conn.execute("""
            SELECT record_number, reason
            FROM import_rejections
            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchall()

        audits = conn.execute("""
            SELECT student_id
            FROM import_clearance_audits
            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchall()

    assert len(rejections) == 1
    assert rejections[0]["record_number"] == 2

    assert len(audits) == 1
    assert audits[0]["student_id"] == STUDENT_ID


# --------------------------------------------------
# Import conflict handling
# --------------------------------------------------

def test_same_timestamp_upload_conflict(
    client,
    monkeypatch
):
    fixed_time = manifests.utc_now()

    monkeypatch.setattr(
        manifests,
        "utc_now",
        lambda: fixed_time
    )

    headers = login_headers(
        client,
        "library01"
    )

    params = {
        "period_id": PERIOD_ID,
        "filename": "library.xml"
    }

    first = client.post(
        URL,
        params=params,
        content=XML_DATA,
        headers=headers
    )

    second = client.post(
        URL,
        params=params,
        content=XML_DATA,
        headers=headers
    )

    assert first.status_code == 201
    assert second.status_code == 409

    with get_db() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total
            FROM import_batches
        """).fetchone()

    assert row["total"] == 1


# --------------------------------------------------
# Automated and browser import provenance
# --------------------------------------------------

def test_admin_sees_both_import_sources(client):
    # Browser-based Library upload.
    upload_response = upload(
        client,
        "library01",
        "library.xml",
        XML_DATA
    )

    assert upload_response.status_code == 201

    uploaded = upload_response.json()

    # Existing automated Accounting import.
    manifest = build_manifest(
        CSV_DATA,
        "ACCOUNTING",
        PERIOD_ID,
        "accounting.csv"
    )

    automated = import_signed_file(
        CSV_DATA,
        manifest,
        "accounting.csv"
    )

    create_user(
        username="monitoradmin",
        password=PASSWORD,
        role="ADMIN"
    )

    headers = login_headers(
        client,
        "monitoradmin"
    )

    # Verify both monitoring endpoints.
    for endpoint in (
        "/api/v1/admin/imports",
        "/api/v1/admin/audit"
    ):
        response = client.get(
            endpoint,
            headers=headers
        )

        assert response.status_code == 200

        rows = response.json()

        upload_row = next(
            row for row in rows
            if row["batch_id"] == uploaded["batch_id"]
        )

        import_row = next(
            row for row in rows
            if row["batch_id"] == automated["batch_id"]
        )

        assert upload_row["source"] == "UPLOAD"
        assert upload_row["username"] == "library01"

        assert upload_row["actor_user_id"] is not None

        assert import_row["source"] == "IMPORT"
        assert import_row["username"] == "SYSTEM_IMPORT"

        assert import_row["actor_user_id"] is None
