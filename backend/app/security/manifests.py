import hashlib
import hmac
import json
import re

from datetime import (
    datetime,
    timedelta,
    timezone
)

from app.config import (
    EXCHANGE_KEY_LIBRARY,
    EXCHANGE_KEY_ACCOUNTING,
    ENABLE_STARTER_IMPORTS,
    STARTER_HMAC_KEY
)


MAX_MANIFEST_BYTES = 16_384

MANIFEST_FIELDS = {
    "file",
    "source",
    "sha256",
    "record_count",
    "created_at",
    "nonce",
    "signature"
}

SOURCE_OFFICES = {
    "library": "LIBRARY",
    "accounting": "ACCOUNTING"
}


# Exact signatures of the instructor's original
# synthetic demonstration manifests.
#
# The public demonstration key is permitted
# only for these specific signed manifests.

ORIGINAL_STARTER_SIGNATURES = {
    "50b611e8fc86a60d06649ae80d204a80347cff8098f0bf4dfd9eef6b0c23efc8",
    "72ab5a4c6ae70a3c90deb62f1c7415971ca465b87467d6c8fa53b61bdf73c453"
}


def get_office_key(office: str) -> bytes:

    keys = {
        "LIBRARY": EXCHANGE_KEY_LIBRARY,
        "ACCOUNTING": EXCHANGE_KEY_ACCOUNTING
    }

    if office not in keys:
        raise ValueError(
            "Unsupported import office."
        )

    return keys[office].encode("utf-8")


def sha256_of(data: bytes) -> str:

    return hashlib.sha256(data).hexdigest()


def sign(data: bytes, key: bytes) -> str:

    return hmac.new(
        key,
        data,
        hashlib.sha256
    ).hexdigest()


def canonical_json(data: dict) -> bytes:

    # Match the instructor's reference verifier.
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False
    ).encode("utf-8")


def read_manifest(data: bytes) -> dict:

    if len(data) > MAX_MANIFEST_BYTES:
        raise ValueError(
            "Manifest is too large."
        )

    def unique_fields(pairs):

        result = {}

        for key, value in pairs:

            if key in result:
                raise ValueError(
                    "Duplicate manifest field."
                )

            result[key] = value

        return result

    try:

        manifest = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=unique_fields
        )

    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        RecursionError
    ):

        raise ValueError(
            "Invalid manifest JSON."
        ) from None

    if not isinstance(manifest, dict):
        raise ValueError(
            "Manifest must be a JSON object."
        )

    return manifest


def verify_manifest(
    data: bytes,
    manifest: dict,
    filename: str
) -> dict:

    # 1. Validate the official manifest structure.
    if (
        not isinstance(manifest, dict)
        or set(manifest) != MANIFEST_FIELDS
    ):
        raise ValueError(
            "Invalid manifest fields."
        )

    for field in MANIFEST_FIELDS - {"record_count"}:

        if not isinstance(manifest[field], str):
            raise ValueError(
                "Invalid manifest field type."
            )

    count = manifest["record_count"]

    if (
        type(count) is not int
        or not 1 <= count <= 100_000
    ):
        raise ValueError(
            "Invalid manifest record count."
        )

    # 2. Determine the originating office.
    office = SOURCE_OFFICES.get(
        manifest["source"]
    )

    if office is None:
        raise ValueError(
            "Unsupported manifest source."
        )

    extension = (
        ".csv"
        if office == "ACCOUNTING"
        else ".xml"
    )

    # 3. Validate the original filename.
    if (
        not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",
            manifest["file"]
        )
        or not manifest["file"].endswith(extension)
        or manifest["file"] != filename
    ):
        raise ValueError(
            "Invalid or mismatched filename."
        )

    # 4. Validate nonce and cryptographic fields.
    if not re.fullmatch(
        r"[0-9a-f]{32}",
        manifest["nonce"]
    ):
        raise ValueError(
            "Invalid manifest nonce."
        )

    for field in ("sha256", "signature"):

        if not re.fullmatch(
            r"[0-9a-f]{64}",
            manifest[field]
        ):
            raise ValueError(
                "Invalid signature or hash format."
            )

    # 5. Validate and normalize the source timestamp.
    timestamp = manifest["created_at"]

    if not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
        r"T[0-9]{2}:[0-9]{2}:[0-9]{2}"
        r"(?:Z|[+-][0-9]{2}:[0-9]{2})",
        timestamp
    ):
        raise ValueError(
            "Invalid manifest timestamp."
        )

    try:

        created_at = datetime.fromisoformat(
            timestamp
        )

        if created_at.utcoffset() is None:
            raise ValueError()

        created_at = created_at.astimezone(
            timezone.utc
        )

    except (ValueError, OverflowError):

        raise ValueError(
            "Invalid manifest timestamp."
        ) from None

    if created_at > (
        datetime.now(timezone.utc)
        + timedelta(minutes=5)
    ):
        raise ValueError(
            "Manifest timestamp is in the future."
        )

    # 6. Select the trusted verification key.
    supplied_signature = manifest["signature"]

    if supplied_signature in ORIGINAL_STARTER_SIGNATURES:

        if not ENABLE_STARTER_IMPORTS:
            raise ValueError(
                "Starter imports are disabled."
            )

        if not STARTER_HMAC_KEY:
            raise ValueError(
                "Starter signing key is not configured."
            )

        key = STARTER_HMAC_KEY.encode("utf-8")

    else:

        key = get_office_key(office)

    # 7. Verify the HMAC over the original metadata.
    unsigned = manifest.copy()
    unsigned.pop("signature")

    expected_signature = sign(
        canonical_json(unsigned),
        key
    )

    if not hmac.compare_digest(
        expected_signature,
        supplied_signature
    ):
        raise ValueError(
            "Invalid manifest signature."
        )

    # 8. Verify the exact original file bytes.
    if not hmac.compare_digest(
        sha256_of(data),
        manifest["sha256"]
    ):
        raise ValueError(
            "File hash mismatch."
        )

    # 9. Return authenticated source metadata.
    return {
        "office": office,
        "nonce": manifest["nonce"],
        "sha256": manifest["sha256"],
        "record_count": count,
        "created_at": created_at.isoformat(
            timespec="seconds"
        )
    }
