
import defusedxml.ElementTree as ET

from defusedxml.common import DefusedXmlException

from app.utils.validators import parse_source_date


LIBRARY_FIELDS = {
    "name",
    "studentNo",
    "program",
    "yearLevel",
    "email",
    "lastBorrowed",
    "unreturnedBooks",
    "unpaidFines"
}


def read_library_xml(
    data: bytes
) -> list[dict]:

    try:
        root = ET.fromstring(
            data,
            forbid_dtd=True
        )

    except (
        ET.ParseError,
        DefusedXmlException
    ):
        raise ValueError(
            "Malformed or unsafe Library XML."
        ) from None

    # 1. Validate the root element.
    if (
        root.tag != "borrowers"
        or set(root.attrib) != {
            "exported",
            "branch"
        }
    ):
        raise ValueError(
            "Invalid Library XML root."
        )

    # 2. Validate export metadata.
    parse_source_date(
        root.attrib["exported"],
        date_format="%Y-%m-%d"
    )

    branch = root.attrib["branch"].strip()

    if (
        not branch
        or len(branch) > 100
        or not branch.isprintable()
    ):
        raise ValueError(
            "Invalid Library branch."
        )

    if root.text and root.text.strip():
        raise ValueError(
            "Unexpected Library XML text."
        )

    records = []

    # 3. Extract each borrower.
    for borrower in root:

        if borrower.tag != "borrower":
            raise ValueError(
                "Unexpected XML element."
            )

        if set(borrower.attrib) - {"card"}:
            raise ValueError(
                "Unexpected borrower attribute."
            )

        if borrower.text and borrower.text.strip():
            raise ValueError(
                "Unexpected borrower text."
            )

        if borrower.tail and borrower.tail.strip():
            raise ValueError(
                "Unexpected Library XML text."
            )

        record = {
            "card": borrower.get("card")
        }

        # 4. Validate child elements.
        for child in borrower:

            if (
                child.tag not in LIBRARY_FIELDS
                or child.tag in record
                or child.attrib
                or len(child) > 0
            ):
                raise ValueError(
                    "Invalid Library XML structure."
                )

            if child.tail and child.tail.strip():
                raise ValueError(
                    "Unexpected Library XML text."
                )

            record[child.tag] = child.text

        records.append(record)

    return records
