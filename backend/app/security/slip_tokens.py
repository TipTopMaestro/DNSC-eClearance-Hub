import hashlib
import hmac
import re

from app.config import SLIP_SIGNING_KEY


TOKEN_PATTERN = re.compile(
    r"([0-9a-f]{32})\.([0-9a-f]{64})"
)


def sign_slip(slip_id: str) -> str:
    message = f"clearance-slip:{slip_id}".encode("utf-8")

    signature = hmac.new(
        SLIP_SIGNING_KEY.encode("utf-8"),
        message,
        hashlib.sha256
    ).hexdigest()

    return f"{slip_id}.{signature}"


def verify_slip_token(token: str) -> str | None:
    match = TOKEN_PATTERN.fullmatch(token)

    if match is None:
        return None

    slip_id = match.group(1)

    expected = sign_slip(slip_id)

    if not hmac.compare_digest(token, expected):
        return None

    return slip_id
