import re

from pydantic import ValidationError

from app.schemas import StudentRecord

from app.utils.validators import (
    validate_official_student_id,
    REGISTRAR_PROGRAM_MAP,
    PROGRAMS
)


EXPECTED_FIELDS = {
    "student_id",
    "last_name",
    "first_name",
    "middle_initial",
    "program_code",
    "program_name",
    "year_level",
    "email",
    "status"
}


def validate_name(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value.strip()) > 100
        or not value.isprintable()
    ):
        raise ValueError("Invalid student name.")

    name = value.strip()

    if not any(char.isalpha() for char in name):
        raise ValueError("Invalid student name.")

    if not all(
        char.isalpha()
        or char in " -'’."
        for char in name
    ):
        raise ValueError("Invalid student name.")

    return name


def map_registrar_record(source) -> StudentRecord:

    # 1. Validate source structure.
    if not isinstance(source, dict):
        raise ValueError(
            "Student record must be an object."
        )

    if set(source) != EXPECTED_FIELDS:
        raise ValueError(
            "Missing or unexpected Registrar fields."
        )

    for field in EXPECTED_FIELDS - {"year_level"}:
        if not isinstance(source[field], str):
            raise ValueError(
                f"Invalid type for {field}."
            )

    # 2. Validate official student identifier.
    student_id = source["student_id"].strip()

    if not validate_official_student_id(student_id):
        raise ValueError("Invalid student ID.")

    # 3. Normalize the official student name.
    first_name = validate_name(
        source["first_name"]
    )

    last_name = validate_name(
        source["last_name"]
    )

    middle = source["middle_initial"].strip()

    if middle:
        if not re.fullmatch(
            r"[A-Za-z]\.?",
            middle
        ):
            raise ValueError(
                "Invalid middle initial."
            )

        middle = middle[0].upper() + "."

    full_name = " ".join(
        part for part in (
            first_name,
            middle,
            last_name
        )
        if part
    )

    # 4. Convert program to the common code.
    source_program = (
        source["program_code"]
        .strip()
        .upper()
    )

    program = REGISTRAR_PROGRAM_MAP.get(
        source_program
    )

    if program is None:
        raise ValueError(
            "Unknown Registrar program code."
        )

    if source["program_name"].strip() != PROGRAMS[program]:
        raise ValueError(
            "Program code and name do not match."
        )

    # 5. Validate academic year.
    year = source["year_level"]

    if type(year) is not int or not 1 <= year <= 4:
        raise ValueError(
            "Invalid year level."
        )

    # 6. Preserve official enrollment status.
    enrollment = source["status"].strip().upper()

    if enrollment not in {"ENROLLED", "LOA"}:
        raise ValueError(
            "Invalid enrollment status."
        )

    # 7. Transform into the common student schema.
    try:
        return StudentRecord(
            student_id=student_id,
            full_name=full_name,
            program=program,
            year_level=year,
            email=source["email"].strip(),
            enrollment_status=enrollment
        )

    except ValidationError as error:
        fields = ", ".join(
            str(item["loc"][0])
            for item in error.errors()
        )

        raise ValueError(
            f"Invalid student fields: {fields}"
        ) from None
