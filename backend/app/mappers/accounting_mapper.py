from app.utils.validators import (
    validate_student_id,
    validate_official_student_id,
    validate_source_name,
    validate_academic_term,
    parse_money,
    parse_grouped_money,
    parse_source_date
)

from app.importers.accounting_csv import (
    STARTER_ACCOUNTING_FIELDS,
    LEGACY_ACCOUNTING_FIELDS
)


def build_accounting_clearance(
    student_id,
    balance
):
    status = (
        "HOLD"
        if balance > 0
        else "CLEARED"
    )

    reason = (
        f"Outstanding balance: PHP {balance:.2f}"
        if balance > 0
        else None
    )

    return {
        "student_id": student_id.strip(),
        "office": "ACCOUNTING",
        "status": status,
        "reason": reason
    }


# Legacy mapper retained for regression tests.
def map_accounting_record(
    source: dict
) -> dict:

    if set(source) != LEGACY_ACCOUNTING_FIELDS:
        raise ValueError(
            "Unexpected Accounting fields."
        )

    student_id = source["student_no"]

    if not validate_student_id(student_id):
        raise ValueError(
            "Invalid student ID."
        )

    balance = parse_money(
        source["balance"]
    )

    return build_accounting_clearance(
        student_id,
        balance
    )


# Official instructor starter kit mapper.
def map_starter_accounting_record(
    source: dict,
    *,
    expected_term: str
) -> dict:

    # 1. Validate the source fields.
    if set(source) != STARTER_ACCOUNTING_FIELDS:
        raise ValueError(
            "Missing or unexpected Accounting fields."
        )

    # Detect missing columns and malformed values.
    if not all(
        isinstance(value, str)
        for value in source.values()
    ):
        raise ValueError(
            "Invalid Accounting field value."
        )

    # 2. Validate student number.
    student_id = source["StudentNo"].strip()

    if not validate_official_student_id(
        student_id
    ):
        raise ValueError(
            "Invalid student ID."
        )

    # 3. Validate the source name.
    validate_source_name(source["Name"])

    # 4. Validate the academic term.
    term = validate_academic_term(
        source["Term"]
    )

    if term != expected_term:
        raise ValueError(
            "Accounting term does not match "
            "the selected clearance period."
        )

    # 5. Convert monetary values.
    assessed = parse_grouped_money(
        source["Assessed"]
    )

    paid = parse_grouped_money(
        source["Paid"]
    )

    balance = parse_grouped_money(
        source["Balance"]
    )

    # 6. Verify financial consistency.
    if paid > assessed:
        raise ValueError(
            "Paid amount exceeds assessed fees."
        )

    if assessed - paid != balance:
        raise ValueError(
            "Accounting balance is inconsistent."
        )

    # 7. Validate optional payment date.
    parse_source_date(
        source["LastPaymentDate"],
        date_format="%Y-%m-%d",
        allow_empty=True
    )

    # 8. Map to common clearance schema.
    return build_accounting_clearance(
        student_id,
        balance
    )
