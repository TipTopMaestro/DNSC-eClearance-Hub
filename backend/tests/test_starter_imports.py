import json

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.database import get_db

from app.repositories.students import upsert_student
from app.repositories.periods import create_period

from app.mappers.registrar_mapper import (
    map_registrar_record
)

from app.importers.library_xml import (
    read_starter_library_xml
)

from app.importers.accounting_csv import (
    read_starter_accounting_csv
)

from app.mappers.library_mapper import (
    map_starter_library_record
)

from app.mappers.accounting_mapper import (
    map_starter_accounting_record
)

from app.importers.pipeline import prepare_import

from app.utils.validators import (
    parse_grouped_money
)


STARTER_DIR = (
    Path(__file__).resolve().parents[1]
    / "mock_sources"
    / "starter_kit"
)

DROP_DIR = STARTER_DIR / "drop_folder"

ACADEMIC_TERM = "1S 2026-2027"


# ==================================================
# FIXTURES
# ==================================================

@pytest.fixture
def library_data():
    return (
        DROP_DIR
        / "library_export_2026-11-20.xml"
    ).read_bytes()


@pytest.fixture
def accounting_data():
    return (
        DROP_DIR
        / "accounting_balances_2026-11-20.csv"
    ).read_bytes()


@pytest.fixture
def starter_period(client):

    # Load the official masterlist into
    # the temporary test database.
    with (
        STARTER_DIR / "registrar_students.json"
    ).open(encoding="utf-8") as file:

        students = json.load(file)["students"]

    with get_db() as conn:
        for source in students:

            upsert_student(
                map_registrar_record(source),
                conn=conn
            )

    # Avoid overlapping the existing test period,
    # which ends on December 10.
    return create_period(
        name=ACADEMIC_TERM,
        start_date=date(2026, 12, 11),
        deadline=date(2026, 12, 24)
    )


@pytest.fixture
def valid_library_record(library_data):

    return read_starter_library_xml(
        library_data
    )[1].copy()


@pytest.fixture
def valid_accounting_record(accounting_data):

    return read_starter_accounting_csv(
        accounting_data
    )[3].copy()


# ==================================================
# SOURCE PARSER TESTS
# ==================================================

def test_read_official_library_export(
    library_data
):
    records = read_starter_library_xml(
        library_data
    )

    assert len(records) == 29

    first = records[0]

    assert first["card"] == "LIB-0001"
    assert first["studentNo"] == "2023-59928"
    assert first["unreturnedBooks"] == "0"
    assert first["unpaidFines"] == "0.00"


def test_read_official_accounting_export(
    accounting_data
):
    records = read_starter_accounting_csv(
        accounting_data
    )

    assert len(records) == 42

    assert records[3]["StudentNo"] == (
        "2024-46072"
    )

    assert records[3]["Balance"] == (
        "1,500.00"
    )


def test_starter_xml_rejects_dtd():

    data = b"""
    <!DOCTYPE borrowers [
        <!ENTITY test "unsafe">
    ]>
    <borrowers
        exported="2026-11-20"
        branch="DNSC Main Library">
        &test;
    </borrowers>
    """

    with pytest.raises(ValueError):

        read_starter_library_xml(data)


def test_starter_xml_rejects_mixed_text():

    data = b"""
    <borrowers
        exported="2026-11-20"
        branch="DNSC Main Library">
        Unexpected text
    </borrowers>
    """

    with pytest.raises(ValueError):

        read_starter_library_xml(data)


def test_starter_xml_rejects_duplicate_fields():

    data = b"""
    <borrowers
        exported="2026-11-20"
        branch="DNSC Main Library">

        <borrower card="LIB-0001">
            <studentNo>2023-59928</studentNo>
            <studentNo>2023-25851</studentNo>
        </borrower>

    </borrowers>
    """

    with pytest.raises(ValueError):

        read_starter_library_xml(data)


def test_starter_csv_rejects_legacy_headers():

    data = (
        b"student_no,balance\n"
        b"2023-59928,0.00\n"
    )

    with pytest.raises(ValueError):

        read_starter_accounting_csv(data)


# ==================================================
# MONETARY VALIDATION TESTS
# ==================================================

@pytest.mark.parametrize(
    "source,expected",
    [
        ("0.00", Decimal("0.00")),
        ("1500.00", Decimal("1500.00")),
        ("1,500.00", Decimal("1500.00")),
        ("10,450.50", Decimal("10450.50")),
        ("9,999,999.99", Decimal("9999999.99"))
    ]
)
def test_valid_grouped_money(
    source,
    expected
):
    assert parse_grouped_money(
        source
    ) == expected


@pytest.mark.parametrize(
    "value",
    [
        "abc",
        "x",
        "-5.00",
        "1,2,3.00",
        "10,45.50",
        "1,500.999",
        "",
        "NaN",
        "Infinity"
    ]
)
def test_invalid_grouped_money(value):

    with pytest.raises(ValueError):

        parse_grouped_money(value)


# ==================================================
# LIBRARY MAPPING TESTS
# ==================================================

def test_official_library_hold(
    valid_library_record
):
    mapped = map_starter_library_record(
        valid_library_record
    )

    assert mapped["student_id"] == "2025-81367"

    assert mapped["office"] == "LIBRARY"
    assert mapped["status"] == "HOLD"

    assert mapped["reason"] == (
        "Unreturned books: 1; "
        "Unpaid fines: PHP 40.50"
    )


def test_official_library_cleared(
    valid_library_record
):
    valid_library_record["unreturnedBooks"] = "0"
    valid_library_record["unpaidFines"] = "0.00"

    mapped = map_starter_library_record(
        valid_library_record
    )

    assert mapped["status"] == "CLEARED"
    assert mapped["reason"] is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("studentNo", "2026-1234"),
        ("studentNo", "104"),
        ("card", "INVALID"),
        ("name", "PASCUAL Ramil"),
        ("program", "BSHM"),
        ("yearLevel", "7"),
        ("yearLevel", "3rd"),
        ("email", "invalid-email"),
        ("lastBorrowed", "31/09/2026"),
        ("lastBorrowed", "09/31/2026"),
        ("unreturnedBooks", "-1"),
        ("unpaidFines", "-5.00")
    ]
)
def test_invalid_official_library_fields(
    valid_library_record,
    field,
    value
):
    valid_library_record[field] = value

    with pytest.raises(ValueError):

        map_starter_library_record(
            valid_library_record
        )


# ==================================================
# ACCOUNTING MAPPING TESTS
# ==================================================

def test_official_accounting_hold(
    valid_accounting_record
):
    mapped = map_starter_accounting_record(
        valid_accounting_record,
        expected_term=ACADEMIC_TERM
    )

    assert mapped["student_id"] == "2024-46072"
    assert mapped["office"] == "ACCOUNTING"
    assert mapped["status"] == "HOLD"

    assert mapped["reason"] == (
        "Outstanding balance: PHP 1500.00"
    )


def test_official_accounting_cleared(
    valid_accounting_record
):
    valid_accounting_record["Paid"] = (
        valid_accounting_record["Assessed"]
    )

    valid_accounting_record["Balance"] = "0.00"

    mapped = map_starter_accounting_record(
        valid_accounting_record,
        expected_term=ACADEMIC_TERM
    )

    assert mapped["status"] == "CLEARED"
    assert mapped["reason"] is None


def test_empty_payment_date_allowed(
    valid_accounting_record
):
    valid_accounting_record["Paid"] = "0.00"

    valid_accounting_record["Balance"] = (
        valid_accounting_record["Assessed"]
    )

    valid_accounting_record["LastPaymentDate"] = ""

    mapped = map_starter_accounting_record(
        valid_accounting_record,
        expected_term=ACADEMIC_TERM
    )

    assert mapped["status"] == "HOLD"


@pytest.mark.parametrize(
    "field,value",
    [
        ("StudentNo", "2023-0104"),
        ("Name", "dup row"),
        ("Term", "2S 2026-2027"),
        ("Term", "1S 2026-2028"),
        ("Assessed", "abc"),
        ("Paid", "abc"),
        ("Balance", "x"),
        ("Balance", "-100.00"),
        ("Balance", "1,2,3.00"),
        ("LastPaymentDate", "2026-13-01")
    ]
)
def test_invalid_official_accounting_fields(
    valid_accounting_record,
    field,
    value
):
    valid_accounting_record[field] = value

    with pytest.raises(ValueError):

        map_starter_accounting_record(
            valid_accounting_record,
            expected_term=ACADEMIC_TERM
        )


def test_inconsistent_accounting_balance(
    valid_accounting_record
):
    valid_accounting_record["Balance"] = "0.00"

    with pytest.raises(
        ValueError,
        match="balance is inconsistent"
    ):
        map_starter_accounting_record(
            valid_accounting_record,
            expected_term=ACADEMIC_TERM
        )


def test_accounting_overpayment(
    valid_accounting_record
):
    valid_accounting_record["Paid"] = "99,999.00"

    with pytest.raises(
        ValueError,
        match="exceeds assessed"
    ):
        map_starter_accounting_record(
            valid_accounting_record,
            expected_term=ACADEMIC_TERM
        )


def test_accounting_extra_column_rejected(
    valid_accounting_record
):
    valid_accounting_record[None] = [
        "unexpected value"
    ]

    with pytest.raises(ValueError):

        map_starter_accounting_record(
            valid_accounting_record,
            expected_term=ACADEMIC_TERM
        )


# ==================================================
# COMPLETE STARTER IMPORT PIPELINE TESTS
# ==================================================

def test_official_library_pipeline(
    starter_period,
    library_data
):
    accepted, rejected = prepare_import(
        library_data,
        "LIBRARY",
        starter_period,
        source_format="starter",
        expected_record_count=29
    )

    assert len(accepted) == 24
    assert len(rejected) == 5

    assert {
        row["record_number"]
        for row in rejected
    } == {1, 26, 27, 28, 29}

    assert all(
        record.office == "LIBRARY"
        for record in accepted
    )

    assert all(
        record.period_id == starter_period
        for record in accepted
    )

    # Both duplicate occurrences must be rejected.
    assert all(
        record.student_id != "2023-59928"
        for record in accepted
    )

    invalid_id = next(
        row for row in rejected
        if row["record_number"] == 27
    )

    assert invalid_id["student_id_masked"] is None


def test_official_accounting_pipeline(
    starter_period,
    accounting_data
):
    accepted, rejected = prepare_import(
        accounting_data,
        "ACCOUNTING",
        starter_period,
        source_format="starter",
        expected_record_count=42
    )

    assert len(accepted) == 39
    assert len(rejected) == 3

    assert {
        row["record_number"]
        for row in rejected
    } == {3, 41, 42}

    assert all(
        record.office == "ACCOUNTING"
        for record in accepted
    )

    assert all(
        record.student_id != "2024-45481"
        for record in accepted
    )

    unknown_student = next(
        row for row in rejected
        if row["record_number"] == 41
    )

    assert "masterlist" in (
        unknown_student["reason"]
    )

    assert unknown_student["student_id_masked"] == (
        "******5555"
    )


def test_expected_record_count_mismatch(
    starter_period,
    library_data
):
    with pytest.raises(
        ValueError,
        match="record count mismatch"
    ):
        prepare_import(
            library_data,
            "LIBRARY",
            starter_period,
            source_format="starter",
            expected_record_count=28
        )


def test_accounting_wrong_period(
    starter_period,
    accounting_data
):
    wrong_period = create_period(
        name="2S 2026-2027",
        start_date=date(2027, 3, 15),
        deadline=date(2027, 3, 31)
    )

    accepted, rejected = prepare_import(
        accounting_data,
        "ACCOUNTING",
        wrong_period,
        source_format="starter"
    )

    assert len(accepted) == 0
    assert len(rejected) == 42


def test_official_import_rejects_legacy_format(
    starter_period
):
    data = (
        b"student_no,balance\n"
        b"2023-59928,0.00\n"
    )

    with pytest.raises(ValueError):

        prepare_import(
            data,
            "ACCOUNTING",
            starter_period,
            source_format="starter"
        )


def test_starter_preview_does_not_write_database(
    starter_period,
    library_data,
    accounting_data
):
    tables = (
        "clearance_records",
        "import_batches",
        "import_rejections",
        "import_clearance_audits"
    )

    def snapshot():
        with get_db() as conn:
            return {
                table: [
                    dict(row)
                    for row in conn.execute(
                        f"SELECT * FROM {table}"
                    ).fetchall()
                ]
                for table in tables
            }

    before = snapshot()

    prepare_import(
        library_data,
        "LIBRARY",
        starter_period,
        source_format="starter"
    )

    prepare_import(
        accounting_data,
        "ACCOUNTING",
        starter_period,
        source_format="starter"
    )

    assert snapshot() == before
