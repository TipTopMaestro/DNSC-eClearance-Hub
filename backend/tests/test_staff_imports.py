import json

from pathlib import Path

import pytest

import app.security.manifests as manifests

from app.database import get_db
from app.repositories.users import create_user
from app.repositories.students import upsert_student

from app.mappers.registrar_mapper import (
    map_registrar_record
)

from app.services.import_service import (
    import_signed_file
)


URL = "/api/v1/staff/imports"

STUDENT_ID = "2023-00104"

PASSWORD = "TestPassword123!"

STARTER_DIR = (
    Path(__file__).resolve().parents[1]
    / "mock_sources"
    / "starter_kit"
)


CSV_DATA = (
    b"StudentNo,Name,Term,Assessed,Paid,Balance,LastPaymentDate\n"
    b'2023-00104,"Reyes, Ana",1S 2026-2027,'
    b"1500.00,0.00,1500.00,\n"
)


XML_DATA = b"""
<borrowers
    exported="2026-11-20"
    branch="DNSC Main Library">

    <borrower card="LIB-0001">
        <name>REYES, Ana M.</name>
        <studentNo>2023-00104</studentNo>
        <program>BSIT</program>
        <yearLevel>3</yearLevel>
        <email>ana@dnsc.edu.ph</email>
        <lastBorrowed>10/27/2026</lastBorrowed>
        <unreturnedBooks>2</unreturnedBooks>
        <unpaidFines>50.00</unpaidFines>
    </borrower>

</borrowers>
"""


# ==================================================
# FIXTURES AND HELPERS
# ==================================================

@pytest.fixture
def period_id(official_import_period):

    return official_import_period


@pytest.fixture
def accounting_staff(client):

    create_user(
        username="accounting01",
        password=PASSWORD,
        role="STAFF",
        office="ACCOUNTING"
    )

    return "accounting01"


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
            "Bearer "
            + response.json()["access_token"]
        )
    }


def make_files(
    filename,
    data,
    manifest,
    manifest_filename=None
):

    if manifest_filename is None:

        manifest_filename = (
            filename + ".manifest.json"
        )

    return {
        "file": (
            filename,
            data,
            "application/octet-stream"
        ),
        "manifest": (
            manifest_filename,
            json.dumps(manifest).encode("utf-8"),
            "application/json"
        )
    }


def upload(
    client,
    username,
    period_id,
    filename,
    data,
    manifest,
    manifest_filename=None
):

    return client.post(
        URL,
        params={
            "period_id": period_id
        },
        files=make_files(
            filename,
            data,
            manifest,
            manifest_filename
        ),
        headers=login_headers(
            client,
            username
        )
    )


def assert_no_batches():

    tables = (
        "import_batches",
        "starter_import_receipts",
        "import_rejections",
        "import_clearance_audits",
        "import_upload_actors"
    )

    with get_db() as conn:

        for table in tables:

            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            assert count == 0


# ==================================================
# AUTHORIZED UPLOADS
# ==================================================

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
    period_id,
    accounting_staff,
    signed_manifest,
    username,
    office,
    filename,
    data
):

    manifest = signed_manifest(
        data,
        office,
        filename,
        1
    )

    response = upload(
        client,
        username,
        period_id,
        filename,
        data,
        manifest
    )

    assert response.status_code == 201

    result = response.json()

    assert result["office"] == office
    assert result["accepted"] == 1
    assert result["rejected"] == 0
    assert result["source"] == "UPLOAD"

    with get_db() as conn:

        records = conn.execute("""
            SELECT office, status
            FROM clearance_records
            WHERE student_id = ?
                AND period_id = ?
        """, (
            STUDENT_ID,
            period_id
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

        receipt = conn.execute("""
            SELECT source_nonce
            FROM starter_import_receipts
            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()

    assert len(records) == 1
    assert records[0]["office"] == office
    assert records[0]["status"] == "HOLD"

    assert actor["username"] == username
    assert audit["new_status"] == "HOLD"

    assert receipt["source_nonce"] == (
        manifest["nonce"]
    )


# ==================================================
# AUTHORIZATION TESTS
# ==================================================

def test_upload_requires_authentication(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    response = client.post(
        URL,
        params={"period_id": period_id},
        files=make_files(
            "library.xml",
            XML_DATA,
            manifest
        )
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
    period_id,
    signed_manifest,
    username,
    role,
    office
):

    if role != "STUDENT":

        create_user(
            username=username,
            password=PASSWORD,
            role=role,
            office=office
        )

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    response = upload(
        client,
        username,
        period_id,
        "library.xml",
        XML_DATA,
        manifest
    )

    assert response.status_code == 403

    assert_no_batches()


@pytest.mark.parametrize(
    "username,source_office,filename,data",
    [
        (
            "library01",
            "ACCOUNTING",
            "accounting.csv",
            CSV_DATA
        ),
        (
            "accounting01",
            "LIBRARY",
            "library.xml",
            XML_DATA
        )
    ]
)
def test_office_file_type_restriction(
    client,
    period_id,
    accounting_staff,
    signed_manifest,
    username,
    source_office,
    filename,
    data
):

    manifest = signed_manifest(
        data,
        source_office,
        filename,
        1
    )

    response = upload(
        client,
        username,
        period_id,
        filename,
        data,
        manifest
    )

    assert response.status_code == 400

    assert_no_batches()


# ==================================================
# REQUIRED FILE AND MANIFEST VALIDATION
# ==================================================

def test_missing_manifest(
    client,
    period_id
):

    response = client.post(
        URL,
        params={"period_id": period_id},
        files={
            "file": ("library.xml", XML_DATA)
        },
        headers=login_headers(
            client,
            "library01"
        )
    )

    assert response.status_code == 400

    assert_no_batches()


def test_manifest_filename_mismatch(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    response = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        manifest,
        manifest_filename="wrong.manifest.json"
    )

    assert response.status_code == 400

    assert_no_batches()


def test_duplicate_multipart_fields(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    files = list(
        make_files(
            "library.xml",
            XML_DATA,
            manifest
        ).items()
    )

    files.append(files[0])

    response = client.post(
        URL,
        params={"period_id": period_id},
        files=files,
        headers=login_headers(
            client,
            "library01"
        )
    )

    assert response.status_code == 400

    assert_no_batches()


def test_unsigned_binary_upload_rejected(
    client,
    period_id
):

    headers = login_headers(
        client,
        "library01"
    )

    headers["Content-Type"] = (
        "application/octet-stream"
    )

    response = client.post(
        URL,
        params={"period_id": period_id},
        content=XML_DATA,
        headers=headers
    )

    assert response.status_code == 415

    assert_no_batches()


@pytest.mark.parametrize(
    "data,status",
    [
        (b"", 400),
        (b"x" * 1_000_001, 413),
        (b"x" * 1_100_000, 413),
        (b"<borrowers><borrower>", 400)
    ]
)
def test_invalid_source_upload(
    client,
    period_id,
    signed_manifest,
    data,
    status
):

    manifest = signed_manifest(
        data,
        "LIBRARY",
        "library.xml",
        1
    )

    response = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        data,
        manifest
    )

    assert response.status_code == status

    assert_no_batches()


def test_oversized_manifest(
    client,
    period_id
):

    response = client.post(
        URL,
        params={"period_id": period_id},
        files={
            "file": (
                "library.xml",
                XML_DATA
            ),
            "manifest": (
                "library.xml.manifest.json",
                b"x" * 16_385
            )
        },
        headers=login_headers(
            client,
            "library01"
        )
    )

    assert response.status_code == 413

    assert_no_batches()


def test_invalid_csv_headers(
    client,
    period_id,
    accounting_staff,
    signed_manifest
):

    data = b"invalid,headers\n123,456\n"

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    response = upload(
        client,
        "accounting01",
        period_id,
        "accounting.csv",
        data,
        manifest
    )

    assert response.status_code == 400

    assert_no_batches()


def test_invalid_filename(
    client,
    period_id,
    signed_manifest
):

    filename = "../library.xml"

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        filename,
        1
    )

    response = upload(
        client,
        "library01",
        period_id,
        filename,
        XML_DATA,
        manifest
    )

    assert response.status_code == 422

    assert_no_batches()


def test_wrong_period(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    response = upload(
        client,
        "library01",
        period_id + 100,
        "library.xml",
        XML_DATA,
        manifest
    )

    assert response.status_code == 400

    assert_no_batches()


# ==================================================
# INTEGRITY AND SIGNATURE TESTS
# ==================================================

def test_tampered_file_upload(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    tampered = XML_DATA.replace(
        b"50.00",
        b"0.00"
    )

    response = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        tampered,
        manifest
    )

    assert response.status_code == 400

    assert "hash mismatch" in (
        response.json()["detail"]
    )

    assert_no_batches()


def test_tampered_manifest_upload(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    manifest["record_count"] = 2

    response = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        manifest
    )

    assert response.status_code == 400

    assert "signature" in (
        response.json()["detail"]
    )

    assert_no_batches()


def test_signed_count_mismatch(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        2
    )

    response = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        manifest
    )

    assert response.status_code == 400

    assert "record count mismatch" in (
        response.json()["detail"]
    )

    assert_no_batches()


# ==================================================
# PARTIAL ACCEPTANCE
# ==================================================

def test_upload_with_rejected_record(
    client,
    period_id,
    accounting_staff,
    signed_manifest
):

    data = (
        CSV_DATA
        + b'104,"Invalid, Student",'
          b"1S 2026-2027,100.00,0.00,100.00,\n"
    )

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        2
    )

    response = upload(
        client,
        "accounting01",
        period_id,
        "accounting.csv",
        data,
        manifest
    )

    assert response.status_code == 201

    result = response.json()

    assert result["accepted"] == 1
    assert result["rejected"] == 1

    with get_db() as conn:

        rejection = conn.execute("""
            SELECT record_number,
                   student_id_masked
            FROM import_rejections
            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()

    assert rejection["record_number"] == 2
    assert rejection["student_id_masked"] is None


# ==================================================
# REPLAY AND STALE IMPORT PROTECTION
# ==================================================

def test_replayed_upload(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    first = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        manifest
    )

    second = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        manifest
    )

    assert first.status_code == 201
    assert second.status_code == 409

    assert "Replay detected" in (
        second.json()["detail"]
    )

    with get_db() as conn:

        assert conn.execute("""
            SELECT COUNT(*) FROM import_batches
        """).fetchone()[0] == 1


def test_same_timestamp_upload_conflict(
    client,
    period_id,
    signed_manifest
):

    first_manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    second_manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    first = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        first_manifest
    )

    second = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        second_manifest
    )

    assert first.status_code == 201
    assert second.status_code == 409

    assert "Outdated" in (
        second.json()["detail"]
    )


def test_cli_import_cannot_be_replayed_by_upload(
    client,
    period_id,
    signed_manifest
):

    manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    import_signed_file(
        XML_DATA,
        manifest,
        "library.xml",
        period_id
    )

    response = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        manifest
    )

    assert response.status_code == 409

    assert "Replay detected" in (
        response.json()["detail"]
    )


# ==================================================
# ORIGINAL INSTRUCTOR FILES
# ==================================================

@pytest.mark.parametrize(
    "username,filename,accepted,rejected",
    [
        (
            "library01",
            "library_export_2026-11-20.xml",
            24,
            5
        ),
        (
            "accounting01",
            "accounting_balances_2026-11-20.csv",
            39,
            3
        )
    ]
)
def test_original_starter_upload(
    client,
    period_id,
    accounting_staff,
    monkeypatch,
    username,
    filename,
    accepted,
    rejected
):

    monkeypatch.setattr(
        manifests,
        "ENABLE_STARTER_IMPORTS",
        True
    )

    monkeypatch.setattr(
        manifests,
        "STARTER_HMAC_KEY",
        "it312-starter-demo-key-change-me"
    )

    students = json.loads(
        (
            STARTER_DIR
            / "registrar_students.json"
        ).read_text(encoding="utf-8")
    )["students"]

    with get_db() as conn:

        for source in students:

            upsert_student(
                map_registrar_record(source),
                conn=conn
            )

    folder = STARTER_DIR / "drop_folder"

    data = (folder / filename).read_bytes()

    manifest = json.loads(
        (
            folder
            / (filename + ".manifest.json")
        ).read_text(encoding="utf-8")
    )

    response = upload(
        client,
        username,
        period_id,
        filename,
        data,
        manifest
    )

    assert response.status_code == 201

    assert response.json()["accepted"] == accepted
    assert response.json()["rejected"] == rejected


# ==================================================
# ADMIN AUDIT PROVENANCE
# ==================================================

def test_admin_sees_both_import_sources(
    client,
    period_id,
    signed_manifest
):

    library_manifest = signed_manifest(
        XML_DATA,
        "LIBRARY",
        "library.xml",
        1
    )

    uploaded_response = upload(
        client,
        "library01",
        period_id,
        "library.xml",
        XML_DATA,
        library_manifest
    )

    assert uploaded_response.status_code == 201

    uploaded = uploaded_response.json()

    accounting_manifest = signed_manifest(
        CSV_DATA,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    automated = import_signed_file(
        CSV_DATA,
        accounting_manifest,
        "accounting.csv",
        period_id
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

        automated_row = next(
            row for row in rows
            if row["batch_id"] == automated["batch_id"]
        )

        assert upload_row["source"] == "UPLOAD"
        assert upload_row["username"] == "library01"

        assert upload_row["actor_user_id"] is not None

        assert automated_row["source"] == "IMPORT"
        assert automated_row["username"] == "SYSTEM_IMPORT"

        assert automated_row["actor_user_id"] is None
