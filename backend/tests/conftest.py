import pytest

from datetime import date
from fastapi.testclient import TestClient
from secrets import token_hex
import app.security.manifests as manifests
import app.services.import_service as import_service
import app.database as database
from app.main import app
from app.schemas import StudentRecord
from app.repositories.students import upsert_student
from app.repositories.users import create_user
from app.repositories.periods import create_period
from app.security.rate_limit import attempts


@pytest.fixture
def client(tmp_path, monkeypatch):

    # Redirect database operations to a temporary DB.
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        str(tmp_path / "test.db")
    )

    attempts.clear()

    database.init_db()
    database.init_additional_tables()

    upsert_student(
        StudentRecord(
            student_id="2023-00104",
            full_name="Ana Reyes",
            program="BSIT",
            year_level=3,
            email="ana@dnsc.edu.ph",
            enrollment_status="ENROLLED"
        )
    )

    create_period(
        name="Test Semester",
        start_date=date(2026, 11, 24),
        deadline=date(2026, 12, 10)
    )

    create_user(
        username="student01",
        password="TestPassword123!",
        role="STUDENT",
        student_id="2023-00104"
    )

    create_user(
        username="library01",
        password="TestPassword123!",
        role="STAFF",
        office="LIBRARY"
    )

    with TestClient(app) as test_client:
        yield test_client

    attempts.clear()


@pytest.fixture
def official_import_period(
    client,
    monkeypatch
):

    period_id = create_period(
        name="1S 2026-2027",
        start_date=date(2026, 12, 11),
        deadline=date(2026, 12, 24)
    )

    monkeypatch.setattr(
        import_service,
        "IMPORT_PERIOD_ID",
        str(period_id)
    )

    monkeypatch.setattr(
        import_service,
        "IMPORT_TERM",
        "1S 2026-2027"
    )

    return period_id


@pytest.fixture
def signed_manifest(monkeypatch):

    # Isolate signing keys used by synthetic tests.
    monkeypatch.setattr(
        manifests,
        "EXCHANGE_KEY_LIBRARY",
        "test-only-library-key"
    )

    monkeypatch.setattr(
        manifests,
        "EXCHANGE_KEY_ACCOUNTING",
        "test-only-accounting-key"
    )

    def create(
        data,
        office,
        filename,
        record_count,
        *,
        nonce=None,
        created_at="2026-11-20T14:00:00+00:00"
    ):

        manifest = {
            "file": filename,
            "source": office.lower(),
            "sha256": manifests.sha256_of(data),
            "record_count": record_count,
            "created_at": created_at,
            "nonce": (
                nonce
                if nonce is not None
                else token_hex(16)
            )
        }

        manifest["signature"] = manifests.sign(
            manifests.canonical_json(manifest),
            manifests.get_office_key(office)
        )

        return manifest

    return create

@pytest.fixture
def accounting_export():

    import csv
    from io import StringIO

    def create(balance="1500.00"):

        output = StringIO(newline="")

        writer = csv.writer(output)

        writer.writerow([
            "StudentNo",
            "Name",
            "Term",
            "Assessed",
            "Paid",
            "Balance",
            "LastPaymentDate"
        ])

        writer.writerow([
            "2023-00104",
            "Reyes, Ana",
            "1S 2026-2027",
            balance,
            "0.00",
            balance,
            ""
        ])

        return output.getvalue().encode("utf-8")

    return create


@pytest.fixture
def library_export():

    def create(books="2", fines="50.00"):

        return f"""
<borrowers exported="2026-11-20"
           branch="DNSC Main Library">

    <borrower card="LIB-0001">
        <name>REYES, Ana M.</name>
        <studentNo>2023-00104</studentNo>
        <program>BSIT</program>
        <yearLevel>3</yearLevel>
        <email>ana@dnsc.edu.ph</email>
        <lastBorrowed>10/27/2026</lastBorrowed>
        <unreturnedBooks>{books}</unreturnedBooks>
        <unpaidFines>{fines}</unpaidFines>
    </borrower>

</borrowers>
""".encode("utf-8")

    return create
