import hashlib
import hmac
import json


def sha256_of(data: bytes) -> str:

    return hashlib.sha256(data).hexdigest()


def sign(data: bytes, key: bytes) -> str:

    return hmac.new(
        key,
        data,
        hashlib.sha256
    ).hexdigest()


def canonical_json(data: dict) -> bytes:

    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False
    ).encode("utf-8")
