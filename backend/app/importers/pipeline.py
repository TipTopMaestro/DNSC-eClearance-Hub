from collections import Counter
from functools import partial

from pydantic import ValidationError

from app.importers.accounting_csv import (
    read_accounting_csv
)

from app.importers.library_xml import (
    read_library_xml
)

from app.mappers.accounting_mapper import (
    map_accounting_record
)

from app.mappers.library_mapper import (
    map_library_record
)

from app.repositories.students import list_students
from app.repositories.periods import find_period

from app.schemas import ClearanceRecordInput

from app.utils.validators import (
    validate_student_id,
    validate_academic_term
)

from app.utils.masking import mask_student_id

from app.importers import MAX_FILE_BYTES


def prepare_import(
    data: bytes,
    office: str,
    period_id: int,
    *,
    expected_record_count: int | None = None
):

    # 1. Validate import parameters.
    if not data:
        raise ValueError("Import file is empty.")

    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Import file is too large.")

    if (
        type(period_id) is not int
        or not 1 <= period_id <= 2**63 - 1
    ):
        raise ValueError(
            "Invalid clearance period ID."
        )

    period = find_period(period_id)

    if period is None:
        raise ValueError(
            "Clearance period not found."
        )

    # 2. Select the office adapter.
    if office == "ACCOUNTING":

        expected_term = validate_academic_term(
            period["name"]
        )

        source_records = read_accounting_csv(
            data
        )
        
        # Reject exports explicitly intended
        # for a different academic term.
        for source in source_records:

            try:
                source_term = validate_academic_term(
                    source.get("Term")
                )

            except ValueError:
                # Malformed individual terms remain
                # subject to normal row-level rejection.
                continue

            if source_term != expected_term:
                raise ValueError(
                    "Accounting export contains a "
                    "different academic term."
                )


        mapper = partial(
            map_accounting_record,
            expected_term=expected_term
        )

        id_field = "StudentNo"

    elif office == "LIBRARY":

        source_records = read_library_xml(
            data
        )

        mapper = map_library_record

        id_field = "studentNo"

    else:
        raise ValueError(
            "Unsupported import office."
        )

    # 3. Validate the signed record count,
    # when supplied by the verified import service.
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

    # 4. Retrieve the official masterlist.
    student_ids = {
        student["student_id"]
        for student in list_students()
    }

    # Detect duplicates even when one occurrence
    # contains other invalid field values.
    counts = Counter(
        source[id_field].strip()
        for source in source_records
        if validate_student_id(
            source.get(id_field)
        )
    )

    accepted = []
    rejected = []

    # 5. Validate and map each source record.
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
            if validate_student_id(raw_student_id)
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
