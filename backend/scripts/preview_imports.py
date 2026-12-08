import argparse
import json

from pathlib import Path
from collections import Counter

from app.importers.pipeline import (
    prepare_import,
    MAX_FILE_BYTES
)


DROP_DIR = (
    Path(__file__).resolve().parents[1]
    / "mock_sources"
    / "starter_kit"
    / "drop_folder"
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "period_id",
        type=int
    )

    args = parser.parse_args()

    files = [
        (
            "LIBRARY",
            "library_export_2026-11-20.xml",
            29
        ),
        (
            "ACCOUNTING",
            "accounting_balances_2026-11-20.csv",
            42
        )
    ]

    print(
        "PREVIEW ONLY: no signature verification "
        "or database writes."
    )

    failed = False

    for office, filename, count in files:

        print(f"\n--- {office} ---")

        try:

            with (DROP_DIR / filename).open("rb") as file:
                data = file.read(
                    MAX_FILE_BYTES + 1
                )

            accepted, rejected = prepare_import(
                data,
                office,
                args.period_id,
                expected_record_count=count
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
