from collections import Counter
from functools import partial

from pydantic import ValidationError

from app.importers.accounting_csv import (
    read_accounting_csv,
    read_starter_accounting_csv
)

from app.importers.library_xml import (
    read_library_xml,
    read_starter_library_xml
)

from app.mappers.accounting_mapper import (
    map_accounting_record,
    map_starter_accounting_record
)

from app.mappers.library_mapper import (
    map_library_record,
    map_starter_library_record
)

from app.repositories.students import list_students
from app.repositories.periods import find_period

from app.schemas import ClearanceRecordInput

from app.utils.validators import (
    validate_student_id,
    validate_official_student_id,
    validate_academic_term
)

from app.utils.masking import mask_student_id


MAX_FILE_BYTES = 1_000_000


def prepare_import(
    data: bytes,
    office: str,
    period_id: int,
    *,
    source_format: str = "legacy",
    expected_record_count: int | None = None
):
    # 1. Validate import parameters.
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(
            "Import file is too large."
        )

    if type(period_id) is not int or period_id <= 0:
        raise ValueError(
            "Invalid clearance period ID."
        )

    period = find_period(period_id)

    if period is None:
        raise ValueError(
            "Clearance period not found."
        )

    if source_format not in (
        "legacy",
        "starter"
    ):
        raise ValueError(
            "Unsupported source format."
        )

    # 2. Select the correct source contract.
    if source_format == "starter":

        validate_id = (
            validate_official_student_id
        )

        if office == "ACCOUNTING":

            expected_term = (
                validate_academic_term(
                    period["name"]
                )
            )

            source_records = (
                read_starter_accounting_csv(data)
            )

            mapper = partial(
                map_starter_accounting_record,
                expected_term=expected_term
            )

            id_field = "StudentNo"

        elif office == "LIBRARY":

            source_records = (
                read_starter_library_xml(data)
            )

            mapper = map_starter_library_record

            id_field = "studentNo"

        else:
            raise ValueError(
                "Unsupported import office."
            )

    else:
        validate_id = validate_student_id

        if office == "ACCOUNTING":

            source_records = (
                read_accounting_csv(data)
            )

            mapper = map_accounting_record

            id_field = "student_no"

        elif office == "LIBRARY":

            source_records = (
                read_library_xml(data)
            )

            mapper = map_library_record

            id_field = "id"

        else:
            raise ValueError(
                "Unsupported import office."
            )

    # 3. Check the source record count.
    if not source_records:
        raise ValueError(
            "Import file contains no records."
        )

    if expected_record_count is not None:
        if (
            type(expected_record_count) is not int
            or expected_record_count < 1
        ):
            raise ValueError(
                "Invalid expected record count."
            )

        if len(source_records) != expected_record_count:
            raise ValueError(
                "Import record count mismatch."
            )

    # 4. Retrieve the authoritative masterlist.
    student_ids = {
        student["student_id"]
        for student in list_students()
    }

    # Count duplicates across all source rows,
    # including rows with other invalid values.
    counts = Counter(
        source[id_field].strip()
        for source in source_records
        if validate_id(source.get(id_field))
    )

    accepted = []
    rejected = []

    # 5. Validate and map each source row.
    for number, source in enumerate(
        source_records,
        start=1
    ):
        raw_student_id = source.get(
            id_field
        )

        masked_id = (
            mask_student_id(
                raw_student_id.strip()
            )
            if validate_id(raw_student_id)
            else None
        )

        try:
            mapped = mapper(source)

            student_id = mapped["student_id"]

            if counts[student_id] > 1:
                raise ValueError(
                    "Duplicate student ID."
                )

            if student_id not in student_ids:
                raise ValueError(
                    "Student not found in "
                    "Registrar masterlist."
                )

            # 6. Build the common clearance record.
            record = ClearanceRecordInput(
                **mapped,
                period_id=period_id
            )

            accepted.append(record)

        except ValidationError:

            rejected.append({
                "record_number": number,
                "student_id_masked": masked_id,
                "reason": (
                    "Invalid clearance record."
                )
            })

        except ValueError as error:

            rejected.append({
                "record_number": number,
                "student_id_masked": masked_id,
                "reason": str(error)
            })

    return accepted, rejected
