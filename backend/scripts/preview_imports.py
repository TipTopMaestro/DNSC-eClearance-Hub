
import argparse
import json

from collections import Counter
from pathlib import Path

from app.importers.pipeline import (
    prepare_import,
    MAX_FILE_BYTES
)

from app.security.manifests import (
    read_manifest,
    verify_manifest,
    MAX_MANIFEST_BYTES,
    ORIGINAL_STARTER_TERM
)

from app.repositories.periods import find_period

from app.services.import_service import (
    configured_import_period_id,
    IMPORT_TERM
)


DROP_DIR = (
    Path(__file__).resolve().parents[1]
    / "mock_sources"
    / "starter_kit"
    / "drop_folder"
)


def main():

    parser = argparse.ArgumentParser(
        description="Preview verified starter imports."
    )

    parser.add_argument(
        "period_id",
        type=int
    )

    args = parser.parse_args()

    try:

        period = find_period(args.period_id)

        if (
            args.period_id != configured_import_period_id()
            or period is None
            or period["name"] != ORIGINAL_STARTER_TERM
            or IMPORT_TERM != ORIGINAL_STARTER_TERM
        ):
            raise ValueError(
                "Invalid starter import period."
            )

    except ValueError as error:

        parser.exit(
            1,
            f"Preview failed: {error}\n"
        )

    files = [
        "library_export_2026-11-20.xml",
        "accounting_balances_2026-11-20.csv"
    ]

    print(
        "VERIFIED PREVIEW ONLY: "
        "no database writes."
    )

    failed = False

    for filename in files:

        print(f"\n--- {filename} ---")

        try:

            with (DROP_DIR / filename).open("rb") as file:
                data = file.read(MAX_FILE_BYTES + 1)

            if not data or len(data) > MAX_FILE_BYTES:
                raise ValueError(
                    "Invalid source file size."
                )

            manifest_path = DROP_DIR / (
                filename + ".manifest.json"
            )

            with manifest_path.open("rb") as file:

                manifest = read_manifest(
                    file.read(MAX_MANIFEST_BYTES + 1)
                )

            verified = verify_manifest(
                data,
                manifest,
                filename
            )

            if not verified["is_starter_fixture"]:
                raise ValueError(
                    "Expected an original starter manifest."
                )

            accepted, rejected = prepare_import(
                data,
                verified["office"],
                args.period_id,
                expected_record_count=(
                    verified["record_count"]
                )
            )

        except (OSError, ValueError) as error:

            print(f"Preview failed: {error}")

            failed = True

            continue

        statuses = Counter(
            record.status
            for record in accepted
        )

        print(json.dumps({
            "office": verified["office"],
            "signature_verified": True,
            "source_records": (
                len(accepted) + len(rejected)
            ),
            "accepted": len(accepted),
            "rejected": len(rejected),
            "cleared": statuses["CLEARED"],
            "hold": statuses["HOLD"],
            "rejection_details": rejected
        }, indent=4))

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
