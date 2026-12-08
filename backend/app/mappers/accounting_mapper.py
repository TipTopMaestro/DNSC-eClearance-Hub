from app.utils.validators import (
    validate_student_id,
    validate_source_name,
    validate_academic_term,
    parse_grouped_money,
    parse_source_date
)

from app.importers.accounting_csv import ACCOUNTING_FIELDS


def build_accounting_clearance(student_id, balance):

    return {
        "student_id": student_id.strip(),
        "office": "ACCOUNTING",
        "status": "HOLD" if balance > 0 else "CLEARED",
        "reason": (
            f"Outstanding balance: PHP {balance:.2f}"
            if balance > 0
            else None
        )
    }


def map_accounting_record(
    source: dict,
    *,
    expected_term: str
) -> dict:

    if set(source) != ACCOUNTING_FIELDS:
        raise ValueError(
            "Missing or unexpected Accounting fields."
        )

    if not all(
        isinstance(value, str)
        for value in source.values()
    ):
        raise ValueError(
            "Invalid Accounting field value."
        )

    student_id = source["StudentNo"].strip()

    if not validate_student_id(student_id):
        raise ValueError("Invalid student ID.")

    validate_source_name(source["Name"])

    term = validate_academic_term(source["Term"])

    if term != expected_term:
        raise ValueError(
            "Accounting term does not match "
            "the selected clearance period."
        )

    assessed = parse_grouped_money(source["Assessed"])
    paid = parse_grouped_money(source["Paid"])
    balance = parse_grouped_money(source["Balance"])

    if paid > assessed:
        raise ValueError(
            "Paid amount exceeds assessed fees."
        )

    if assessed - paid != balance:
        raise ValueError(
            "Accounting balance is inconsistent."
        )

    parse_source_date(
        source["LastPaymentDate"],
        date_format="%Y-%m-%d",
        allow_empty=True
    )

    return build_accounting_clearance(
        student_id,
        balance
    )
