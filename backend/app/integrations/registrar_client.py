
import logging
import time

import httpx

from app.config import (
    REGISTRAR_API_URL,
    REGISTRAR_API_KEY,
    REGISTRAR_PAGE_SIZE
)


logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
MAX_PAGES = 1000
MAX_RECORDS = 20_000
MAX_RETRY_DELAY = 10

RETRYABLE_STATUS = {502, 503, 504}


class RegistrarAPIError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 502
    ):
        super().__init__(message)
        self.status_code = status_code


def retry_delay(response, attempt):
    default_delay = 0.25 * attempt

    retry_after = response.headers.get(
        "Retry-After", ""
    ).strip()

    if retry_after.isascii() and retry_after.isdecimal():
        seconds = int(retry_after)

        if seconds > MAX_RETRY_DELAY:
            raise RegistrarAPIError(
                "Registrar requested a longer retry delay."
            )

        return max(default_delay, seconds)

    return default_delay


def request_page(client, page, page_size):
    for attempt in range(1, MAX_ATTEMPTS + 1):

        delay = 0.25 * attempt

        try:
            response = client.get(
                "students",
                params={
                    "page": page,
                    "size": page_size
                }
            )

            response.raise_for_status()

        except httpx.TimeoutException:
            logger.warning(
                "Registrar timeout: attempt %s",
                attempt
            )

            if attempt == MAX_ATTEMPTS:
                raise RegistrarAPIError(
                    "Registrar API timed out.",
                    504
                ) from None

        except httpx.HTTPStatusError as error:
            code = error.response.status_code

            logger.warning(
                "Registrar returned HTTP %s",
                code
            )

            if (
                code not in RETRYABLE_STATUS
                or attempt == MAX_ATTEMPTS
            ):
                raise RegistrarAPIError(
                    "Registrar API returned an error."
                ) from None

            delay = retry_delay(
                error.response,
                attempt
            )

        except httpx.RequestError:
            raise RegistrarAPIError(
                "Registrar API is unavailable.",
                503
            ) from None

        else:
            try:
                return response.json()

            except ValueError:
                raise RegistrarAPIError(
                    "Registrar returned invalid JSON."
                ) from None

        time.sleep(delay)

    raise RegistrarAPIError(
        "Registrar request failed."
    )


def fetch_students(client, page_size=10):
    if (
        type(page_size) is not int
        or not 1 <= page_size <= 20
    ):
        raise ValueError("Invalid page size.")

    students = []
    expected_total = None

    expected_fields = {
        "page",
        "size",
        "total",
        "has_next",
        "data"
    }

    for page in range(1, MAX_PAGES + 1):
        payload = request_page(
            client,
            page,
            page_size
        )

        if (
            not isinstance(payload, dict)
            or set(payload) != expected_fields
        ):
            raise RegistrarAPIError(
                "Invalid Registrar response structure."
            )

        items = payload["data"]
        total = payload["total"]
        has_next = payload["has_next"]

        if (
            not isinstance(items, list)
            or type(total) is not int
            or not 0 <= total <= MAX_RECORDS
            or type(payload["page"]) is not int
            or payload["page"] != page
            or type(payload["size"]) is not int
            or payload["size"] != page_size
            or type(has_next) is not bool
        ):
            raise RegistrarAPIError(
                "Invalid Registrar pagination data."
            )

        if expected_total is None:
            expected_total = total

        elif total != expected_total:
            raise RegistrarAPIError(
                "Registrar data changed during sync."
            )

        remaining = total - len(students)
        expected_count = min(page_size, remaining)

        if remaining < 0 or len(items) != expected_count:
            raise RegistrarAPIError(
                "Incomplete Registrar response."
            )

        students.extend(items)

        expected_has_next = len(students) < total

        if has_next != expected_has_next:
            raise RegistrarAPIError(
                "Inconsistent Registrar pagination."
            )

        if not has_next:
            return students

    raise RegistrarAPIError(
        "Registrar pagination limit exceeded."
    )


def fetch_registrar_students():
    if not REGISTRAR_API_KEY:
        raise RegistrarAPIError(
            "Registrar API key is not configured.",
            503
        )

    with httpx.Client(
        base_url=REGISTRAR_API_URL.rstrip("/") + "/",
        timeout=httpx.Timeout(
            5.0,
            connect=2.0
        ),
        follow_redirects=False,
        headers={
            "Accept": "application/json",
            "X-API-Key": REGISTRAR_API_KEY
        }
    ) as client:
        return fetch_students(
            client,
            REGISTRAR_PAGE_SIZE
        )
