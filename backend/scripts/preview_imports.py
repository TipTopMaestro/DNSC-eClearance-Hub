
import argparse
import json

from pathlib import Path
from collections import Counter

from app.importers.pipeline import (
    prepare_import,
    MAX_FILE_BYTES
)


STARTER_DIR = (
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

    parser.add_argument(
        "--source-format",
        choices=["legacy", "starter"],
        default="starter"
    )

    args = parser.parse_args()

    if args.source_format == "starter":

        files = [
            (
                "LIBRARY",
                STARTER_DIR
                / "library_export_2026-11-20.xml",
                29
            ),
            (
                "ACCOUNTING",
                STARTER_DIR
                / "accounting_balances_2026-11-20.csv",
                42
            )
        ]

    else:

        files = [
            (
                "LIBRARY",
                Path("mock_sources/library.xml"),
                None
            ),
            (
                "ACCOUNTING",
                Path("mock_sources/accounting.csv"),
                None
            )
        ]

    print(
        "PREVIEW ONLY: no signature verification "
        "or clearance database writes."
    )

    failed = False

    for office, path, expected_count in files:

        print(f"\n--- {office} ---")

        try:
            with path.open("rb") as file:
                data = file.read(
                    MAX_FILE_BYTES + 1
                )

            accepted, rejected = prepare_import(
                data,
                office,
                args.period_id,
                source_format=args.source_format,
                expected_record_count=expected_count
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
