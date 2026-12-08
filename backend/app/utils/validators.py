import re
from datetime import datetime
from decimal import Decimal


# Temporary compatibility with existing Hub records.
HUB_STUDENT_ID_PATTERN = (
    r"^[0-9]{4}-[0-9]{4,5}$"
)

# Strict format required by the official starter kit.
OFFICIAL_STUDENT_ID_PATTERN = (
    r"^[0-9]{4}-[0-9]{5}$"
)

ID_RULE = re.compile(HUB_STUDENT_ID_PATTERN)

OFFICIAL_ID_RULE = re.compile(
    OFFICIAL_STUDENT_ID_PATTERN
)

EMAIL_RULE = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.-]+"
)

MONEY_RULE = re.compile(
    r"[0-9]{1,9}(?:\.[0-9]{1,2})?"
)

PROGRAMS = {
    "BSIT": (
        "Bachelor of Science in Information Technology"
    ),
    "BSIS": (
        "Bachelor of Science in Information Systems"
    ),
    "BSA": (
        "Bachelor of Science in Agriculture"
    ),
    "BSCRIM": (
        "Bachelor of Science in Criminology"
    ),
    "BSED-MATH": (
        "Bachelor of Secondary Education "
        "major in Mathematics"
    )
}

REGISTRAR_PROGRAM_MAP = {
    "IT": "BSIT",
    "IS": "BSIS",
    "AGRI": "BSA",
    "CRIM": "BSCRIM",
    "EDMATH": "BSED-MATH"
}


def validate_student_id(value):
    if not isinstance(value, str):
        return False

    return ID_RULE.fullmatch(
        value.strip()
    ) is not None


def validate_official_student_id(value):
    if not isinstance(value, str):
        return False

    return OFFICIAL_ID_RULE.fullmatch(
        value.strip()
    ) is not None


def validate_email(value):
    if not isinstance(value, str):
        return False

    return (
        len(value) <= 255
        and EMAIL_RULE.fullmatch(
            value.strip()
        ) is not None
    )


def parse_money(value):
    if not isinstance(value, str):
        raise ValueError("Amount must be text.")

    value = value.strip()

    if not MONEY_RULE.fullmatch(value):
        raise ValueError("Invalid monetary amount.")

    return Decimal(value)


def parse_book_count(value):
    if not isinstance(value, str):
        raise ValueError("Book count must be text.")

    value = value.strip()

    if not re.fullmatch(
        r"[0-9]{1,5}",
        value
    ):
        raise ValueError("Invalid book count.")

    return int(value)



def parse_grouped_money(value):
    """
    Accept ordinary monetary values or correctly
    grouped thousands, such as 10,450.50.
    """
    if not isinstance(value, str):
        raise ValueError("Amount must be text.")

    value = value.strip()

    if "," in value:
        if not re.fullmatch(
            r"[0-9]{1,3}(?:,[0-9]{3}){1,2}"
            r"(?:\.[0-9]{1,2})?",
            value
        ):
            raise ValueError(
                "Invalid monetary amount."
            )

        value = value.replace(",", "")

    return parse_money(value)


def parse_source_date(
    value,
    *,
    date_format,
    allow_empty=False
):
    if not isinstance(value, str):
        raise ValueError("Invalid source date.")

    value = value.strip()

    if not value and allow_empty:
        return None

    patterns = {
        "%Y-%m-%d": r"[0-9]{4}-[0-9]{2}-[0-9]{2}",
        "%m/%d/%Y": r"[0-9]{2}/[0-9]{2}/[0-9]{4}"
    }

    pattern = patterns.get(date_format)

    if pattern is None:
        raise ValueError("Unsupported date format.")

    if not re.fullmatch(pattern, value):
        raise ValueError("Invalid source date.")

    try:
        return datetime.strptime(
            value,
            date_format
        ).date()

    except ValueError:
        raise ValueError(
            "Invalid calendar date."
        ) from None


def validate_source_name(value):
    """
    Validate the external LAST, First M.
    or Last, First name structure.
    """
    if (
        not isinstance(value, str)
        or len(value) > 150
        or not value.isprintable()
        or value.count(",") != 1
    ):
        raise ValueError(
            "Invalid source name format."
        )

    last_name, given_name = (
        part.strip()
        for part in value.split(",", 1)
    )

    for part in (last_name, given_name):
        if (
            not part
            or not any(
                char.isalpha()
                for char in part
            )
            or not all(
                char.isalpha()
                or char in " -'’."
                for char in part
            )
        ):
            raise ValueError(
                "Invalid source name format."
            )

    return last_name, given_name


def validate_academic_term(value):
    if not isinstance(value, str):
        raise ValueError("Invalid academic term.")

    value = value.strip()

    match = re.fullmatch(
        r"(1S|2S|SUMMER) ([0-9]{4})-([0-9]{4})",
        value
    )

    if match is None:
        raise ValueError("Invalid academic term.")

    first_year = int(match.group(2))
    second_year = int(match.group(3))

    if (
        not 2000 <= first_year <= 2098
        or second_year != first_year + 1
    ):
        raise ValueError("Invalid academic term.")

    return value
