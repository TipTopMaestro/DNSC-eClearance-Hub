
import pytest

from decimal import Decimal

from app.schemas import ClearanceRecordInput

from app.mappers.library_mapper import (
    map_library_record
)

from app.mappers.accounting_mapper import (
    map_accounting_record
)


STUDENT_ID = "2023-00104"
TERM = "1S 2026-2027"


def library_source(
    books="0",
    fines="0.00"
):
    return {
        "card": "LIB-0001",
        "studentNo": STUDENT_ID,
        "name": "REYES, Ana M.",
        "program": "BSIT",
        "yearLevel": "3",
        "email": "ana@dnsc.edu.ph",
        "lastBorrowed": "10/27/2026",
        "unreturnedBooks": books,
        "unpaidFines": fines
    }


def accounting_source(balance="0.00"):

    return {
        "StudentNo": STUDENT_ID,
        "Name": "Reyes, Ana",
        "Term": TERM,
        "Assessed": balance,
        "Paid": "0.00",
        "Balance": balance,
        "LastPaymentDate": ""
    }


@pytest.mark.parametrize(
    "books,fines,expected",
    [
        ("0", "0.00", "CLEARED"),
        ("2", "0.00", "HOLD"),
        ("0", "50.00", "HOLD"),
        ("2", "50.00", "HOLD")
    ]
)
def test_library_mapping(
    books,
    fines,
    expected
):

    record = map_library_record(
        library_source(books, fines)
    )

    assert record["status"] == expected
    assert record["office"] == "LIBRARY"

    assert bool(record["reason"]) == (
        expected == "HOLD"
    )


@pytest.mark.parametrize(
    "balance,expected",
    [
        ("0.00", "CLEARED"),
        ("1500.00", "HOLD"),
        ("1,500.00", "HOLD")
    ]
)
def test_accounting_mapping(
    balance,
    expected
):

    record = map_accounting_record(
        accounting_source(balance),
        expected_term=TERM
    )

    assert record["status"] == expected
    assert record["office"] == "ACCOUNTING"

    assert bool(record["reason"]) == (
        expected == "HOLD"
    )


@pytest.mark.parametrize(
    "balance",
    ["-100.00", "abc", "10.999"]
)
def test_invalid_balance(balance):

    source = accounting_source("1500.00")
    source["Balance"] = balance

    with pytest.raises(ValueError):

        map_accounting_record(
            source,
            expected_term=TERM
        )


def test_invalid_book_count():

    with pytest.raises(ValueError):

        map_library_record(
            library_source("-2")
        )


@pytest.mark.parametrize(
    "student_id",
    ["104", "2023-0104", "2026-1234"]
)
def test_invalid_student_id(student_id):

    source = accounting_source()
    source["StudentNo"] = student_id

    with pytest.raises(ValueError):

        map_accounting_record(
            source,
            expected_term=TERM
        )


def test_missing_accounting_field():

    source = accounting_source()

    del source["Balance"]

    with pytest.raises(ValueError):

        map_accounting_record(
            source,
            expected_term=TERM
        )


def test_missing_library_field():

    source = library_source("2")

    del source["unpaidFines"]

    with pytest.raises(ValueError):

        map_library_record(source)


def test_library_combined_reasons():

    record = map_library_record(
        library_source("2", "50.00")
    )

    assert record["reason"] == (
        "Unreturned books: 2; "
        "Unpaid fines: PHP 50.00"
    )


def test_common_clearance_schema():

    mapped = map_accounting_record(
        accounting_source("1500.00"),
        expected_term=TERM
    )

    record = ClearanceRecordInput(
        **mapped,
        period_id=1
    )

    assert record.student_id == STUDENT_ID
    assert record.period_id == 1
    assert record.status == "HOLD"
    assert record.office == "ACCOUNTING"


def test_legacy_accounting_record_rejected():

    with pytest.raises(ValueError):

        map_accounting_record(
            {
                "student_no": STUDENT_ID,
                "balance": "0.00"
            },
            expected_term=TERM
        )


def test_legacy_library_record_rejected():

    with pytest.raises(ValueError):

        map_library_record({
            "id": STUDENT_ID,
            "unreturned_books": "0",
            "unpaid_fines": "0.00"
        })