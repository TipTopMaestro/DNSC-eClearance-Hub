import csv
from io import StringIO


ACCOUNTING_FIELDS = {
    "StudentNo",
    "Name",
    "Term",
    "Assessed",
    "Paid",
    "Balance",
    "LastPaymentDate"
}


def read_accounting_csv(
    data: bytes
) -> list[dict]:

    try:
        text = data.decode("utf-8-sig")

        reader = csv.DictReader(
            StringIO(text, newline=""),
            strict=True
        )

        headers = reader.fieldnames or []

        if (
            len(headers) != len(ACCOUNTING_FIELDS)
            or set(headers) != ACCOUNTING_FIELDS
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
