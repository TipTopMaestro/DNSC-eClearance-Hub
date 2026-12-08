
import csv
from datetime import date
from io import StringIO

import pytest

from app.database import get_db

from app.repositories.periods import create_period

from app.importers.accounting_csv import (
    read_accounting_csv
)

from app.importers.library_xml import (
    read_library_xml
)

from app.importers.pipeline import prepare_import


STUDENT_ID = "2023-00104"
TERM = "1S 2026-2027"

HEADERS = [
    "StudentNo",
    "Name",
    "Term",
    "Assessed",
    "Paid",
    "Balance",
    "LastPaymentDate"
]


def accounting_data(*records):

    output = StringIO(newline="")

    writer = csv.writer(output)
    writer.writerow(HEADERS)

    for student_id, balance in records:

        writer.writerow([
            student_id,
            "Reyes, Ana",
            TERM,
            balance,
            "0.00",
            balance,
            ""
        ])

    return output.getvalue().encode("utf-8")


def library_data(
    student_id=STUDENT_ID,
    books="0",
    fines="0.00"
):

    return f"""
    <borrowers
        exported="2026-11-20"
        branch="DNSC Main Library">

        <borrower card="LIB-0001">
            <name>REYES, Ana M.</name>
            <studentNo>{student_id}</studentNo>
            <program>BSIT</program>
            <yearLevel>3</yearLevel>
            <email>ana@dnsc.edu.ph</email>
            <lastBorrowed>10/27/2026</lastBorrowed>
            <unreturnedBooks>{books}</unreturnedBooks>
            <unpaidFines>{fines}</unpaidFines>
        </borrower>

    </borrowers>
    """.encode("utf-8")


@pytest.fixture
def import_period(client):

    return create_period(
        name=TERM,
        start_date=date(2026, 12, 11),
        deadline=date(2026, 12, 24)
    )


def test_read_accounting_csv():

    records = read_accounting_csv(
        accounting_data(
            (STUDENT_ID, "500.00")
        )
    )

    assert len(records) == 1

    assert records[0]["StudentNo"] == STUDENT_ID
    assert records[0]["Balance"] == "500.00"


def test_read_library_xml():

    records = read_library_xml(
        library_data(
            books="2",
            fines="50.00"
        )
    )

    assert records[0]["studentNo"] == STUDENT_ID
    assert records[0]["unreturnedBooks"] == "2"
    assert records[0]["unpaidFines"] == "50.00"


def test_invalid_csv_headers():

    with pytest.raises(ValueError):

        read_accounting_csv(
            b"student_id,amount\n123,500.00\n"
        )


def test_malformed_xml():

    with pytest.raises(ValueError):

        read_library_xml(
            b"<borrowers><borrower>"
        )


def test_unsafe_xml():

    data = b"""
    <!DOCTYPE borrowers [
        <!ENTITY test "unsafe">
    ]>
    <borrowers
        exported="2026-11-20"
        branch="Library">
        &test;
    </borrowers>
    """

    with pytest.raises(ValueError):

        read_library_xml(data)


def test_duplicate_xml_fields():

    data = b"""
    <borrowers
        exported="2026-11-20"
        branch="Library">

        <borrower card="LIB-0001">
            <unreturnedBooks>0</unreturnedBooks>
            <unreturnedBooks>2</unreturnedBooks>
        </borrower>

    </borrowers>
    """

    with pytest.raises(ValueError):

        read_library_xml(data)


def test_valid_accounting_import(import_period):

    accepted, rejected = prepare_import(
        accounting_data(
            (STUDENT_ID, "500.00")
        ),
        "ACCOUNTING",
        import_period
    )

    assert len(accepted) == 1
    assert len(rejected) == 0
    assert accepted[0].status == "HOLD"
    assert accepted[0].period_id == import_period


def test_valid_library_import(import_period):

    accepted, rejected = prepare_import(
        library_data(),
        "LIBRARY",
        import_period
    )

    assert len(accepted) == 1
    assert len(rejected) == 0
    assert accepted[0].status == "CLEARED"


def test_unknown_student(import_period):

    accepted, rejected = prepare_import(
        accounting_data(
            ("2023-09999", "0.00")
        ),
        "ACCOUNTING",
        import_period
    )

    assert len(accepted) == 0
    assert len(rejected) == 1

    assert "masterlist" in rejected[0]["reason"]


def test_duplicate_students(import_period):

    accepted, rejected = prepare_import(
        accounting_data(
            (STUDENT_ID, "500.00"),
            (STUDENT_ID, "0.00")
        ),
        "ACCOUNTING",
        import_period
    )

    assert len(accepted) == 0
    assert len(rejected) == 2


def test_mixed_valid_and_invalid_records(
    import_period
):

    accepted, rejected = prepare_import(
        accounting_data(
            (STUDENT_ID, "500.00"),
            ("2023-09999", "0.00"),
            ("104", "-100.00")
        ),
        "ACCOUNTING",
        import_period
    )

    assert len(accepted) == 1
    assert len(rejected) == 2


def test_invalid_period(client):

    with pytest.raises(ValueError):

        prepare_import(
            accounting_data(
                (STUDENT_ID, "0.00")
            ),
            "ACCOUNTING",
            999999
        )


def test_preview_does_not_write_database(
    import_period
):

    with get_db() as conn:

        before = conn.execute("""
            SELECT * FROM clearance_records
        """).fetchall()

    prepare_import(
        accounting_data(
            (STUDENT_ID, "500.00")
        ),
        "ACCOUNTING",
        import_period
    )

    with get_db() as conn:

        after = conn.execute("""
            SELECT * FROM clearance_records
        """).fetchall()

    assert before == after


def test_legacy_csv_rejected():

    with pytest.raises(ValueError):

        read_accounting_csv(
            b"student_no,balance\n2023-0104,0.00\n"
        )


def test_legacy_xml_rejected():

    with pytest.raises(ValueError):

        read_library_xml(
            b'<library><student id="2023-0104"/></library>'
        )
