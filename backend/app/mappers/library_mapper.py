import re

from app.utils.validators import (
    PROGRAMS,
    validate_student_id,
    validate_official_student_id,
    validate_email,
    validate_source_name,
    parse_source_date,
    parse_book_count,
    parse_money,
    parse_grouped_money
)

from app.importers.library_xml import (
    STARTER_LIBRARY_FIELDS
)


def build_library_clearance(
    student_id,
    books,
    fines
):
    reasons = []

    if books > 0:
        reasons.append(
            f"Unreturned books: {books}"
        )

    if fines > 0:
        reasons.append(
            f"Unpaid fines: PHP {fines:.2f}"
        )

    return {
        "student_id": student_id.strip(),
        "office": "LIBRARY",
        "status": "HOLD" if reasons else "CLEARED",
        "reason": (
            "; ".join(reasons)
            if reasons
            else None
        )
    }


# Legacy mapper retained for regression tests.
def map_library_record(source: dict) -> dict:

    expected = {
        "id",
        "unreturned_books",
        "unpaid_fines"
    }

    if set(source) != expected:
        raise ValueError(
            "Unexpected Library fields."
        )

    student_id = source["id"]

    if not validate_student_id(student_id):
        raise ValueError(
            "Invalid student ID."
        )

    books = parse_book_count(
        source["unreturned_books"]
    )

    fines = parse_money(
        source["unpaid_fines"]
    )

    return build_library_clearance(
        student_id,
        books,
        fines
    )


# Official instructor starter kit mapper.
def map_starter_library_record(
    source: dict
) -> dict:

    expected = (
        STARTER_LIBRARY_FIELDS | {"card"}
    )

    if set(source) != expected:
        raise ValueError(
            "Missing or unexpected Library fields."
        )

    if not all(
        isinstance(value, str)
        for value in source.values()
    ):
        raise ValueError(
            "Invalid Library field value."
        )

    # 1. Validate the official student number.
    student_id = source["studentNo"].strip()

    if not validate_official_student_id(
        student_id
    ):
        raise ValueError(
            "Invalid student ID."
        )

    # 2. Validate Library card number.
    if not re.fullmatch(
        r"LIB-[0-9]{4}",
        source["card"].strip()
    ):
        raise ValueError(
            "Invalid Library card number."
        )

    # 3. Validate source name.
    validate_source_name(source["name"])

    # 4. Validate program.
    program = source["program"].strip().upper()

    if program not in PROGRAMS:
        raise ValueError(
            "Unknown Library program code."
        )

    # 5. Validate year level.
    if not re.fullmatch(
        r"[1-4]",
        source["yearLevel"].strip()
    ):
        raise ValueError(
            "Invalid Library year level."
        )

    # 6. Validate email.
    if not validate_email(source["email"]):
        raise ValueError(
            "Invalid Library email."
        )

    # 7. Validate the borrowing date.
    parse_source_date(
        source["lastBorrowed"],
        date_format="%m/%d/%Y"
    )

    # 8. Validate actual obligations.
    books = parse_book_count(
        source["unreturnedBooks"]
    )

    fines = parse_grouped_money(
        source["unpaidFines"]
    )

    # 9. Map to the common clearance schema.
    return build_library_clearance(
        student_id,
        books,
        fines
    )
