import argparse
import json
import os
import re

from pathlib import Path
from secrets import token_hex
from datetime import datetime, timezone

from dotenv import load_dotenv

from app.importers import MAX_FILE_BYTES

from app.importers.accounting_csv import (
    read_accounting_csv
)

from app.importers.library_xml import (
    read_library_xml
)

from app.security.exchange_crypto import (
    sha256_of,
    canonical_json,
    sign
)


def main():

    load_dotenv()

    parser = argparse.ArgumentParser(
        description=(
            "Sign a newly generated office export."
        )
    )

    parser.add_argument(
        "file",
        type=Path
    )

    parser.add_argument(
        "office",
        choices=["LIBRARY", "ACCOUNTING"]
    )

    args = parser.parse_args()

    path = args.file
    office = args.office

    output = path.with_name(
        path.name + ".manifest.json"
    )

    try:

        # 1. Validate source filename and format.
        extension = (
            ".xml"
            if office == "LIBRARY"
            else ".csv"
        )

        if (
            not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",
                path.name
            )
            or path.suffix != extension
        ):
            raise ValueError(
                "Invalid office export filename."
            )

        if path.is_symlink() or not path.is_file():
            raise ValueError(
                "Source must be a regular file."
            )

        # Never overwrite a supplied manifest.
        if output.exists() or output.is_symlink():
            raise ValueError(
                "A manifest already exists."
            )

        # 2. Load only the signing office's key.
        key_name = f"EXCHANGE_KEY_{office}"

        key = os.getenv(key_name, "")

        if (
            not key
            or key == "it312-starter-demo-key-change-me"
            or key == "your_api_key_here"
        ):
            raise ValueError(
                "A confidential office signing "
                "key must be configured."
            )

        # 3. Read the original file bytes.
        with path.open("rb") as file:

            data = file.read(
                MAX_FILE_BYTES + 1
            )

        if not data or len(data) > MAX_FILE_BYTES:
            raise ValueError(
                "Invalid source file size."
            )

        # 4. Count source records using the
        # same structural parsers as the Hub.
        if office == "LIBRARY":

            records = read_library_xml(data)

        else:

            records = read_accounting_csv(data)

        if not 1 <= len(records) <= 100_000:
            raise ValueError(
                "Invalid source record count."
            )

        # 5. Construct the official manifest.
        manifest = {
            "file": path.name,
            "source": office.lower(),
            "sha256": sha256_of(data),
            "record_count": len(records),
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(timespec="seconds"),
            "nonce": token_hex(16)
        }

        # 6. Sign the original metadata.
        manifest["signature"] = sign(
            canonical_json(manifest),
            key.encode("utf-8")
        )

        # Exclusive creation prevents overwrites.
        with output.open(
            "x",
            encoding="utf-8"
        ) as file:

            json.dump(
                manifest,
                file,
                indent=2
            )

            file.write("\n")

    except (OSError, ValueError) as error:

        parser.exit(
            1,
            f"Signing failed: {error}\n"
        )

    print("Manifest created:", output)
    print("Source office:", office)
    print("Record count:", len(records))


if __name__ == "__main__":
    main()
