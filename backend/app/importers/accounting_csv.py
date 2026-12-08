import csv

from io import StringIO


LEGACY_ACCOUNTING_FIELDS = {
    "student_no",
    "balance"
}

STARTER_ACCOUNTING_FIELDS = {
    "StudentNo",
    "Name",
    "Term",
    "Assessed",
    "Paid",
    "Balance",
    "LastPaymentDate"
}


def read_csv_records(
    data: bytes,
    expected_fields: set
) -> list[dict]:

    try:
        text = data.decode("utf-8-sig")

        reader = csv.DictReader(
            StringIO(
                text,
                newline=""
            ),
            strict=True
        )

        headers = reader.fieldnames or []

        if (
            len(headers) != len(expected_fields)
            or set(headers) != expected_fields
        ):
            raise ValueError(
                "Invalid Accounting CSV headers."
            )

        return list(reader)

    except UnicodeDecodeError:
        raise ValueError(
            "CSV must use UTF-8 encoding."
        ) from None

    except csv.Error:
        raise ValueError(
            "Malformed Accounting CSV."
        ) from None


def read_accounting_csv(
    data: bytes
) -> list[dict]:

    return read_csv_records(
        data,
        LEGACY_ACCOUNTING_FIELDS
    )


def read_starter_accounting_csv(
    data: bytes
) -> list[dict]:

    return read_csv_records(
        data,
        STARTER_ACCOUNTING_FIELDS
    )
