import os
import logging
import sqlite3
import time

from pathlib import Path
from uuid import UUID, uuid4

import app.services.import_service as imports

from app.importers.pipeline import MAX_FILE_BYTES

from app.security.manifests import (
    read_manifest,
    MAX_MANIFEST_BYTES
)

from app.repositories.periods import find_period
from app.utils.validators import validate_academic_term
from automation.daily_summary import generate_daily_summary


logger = logging.getLogger(__name__)


def batch_folders(directory: Path):

    folders = []

    for entry in sorted(directory.iterdir()):

        if entry.is_symlink() or not entry.is_dir():

            logger.warning(
                "Skipped unexpected directory entry."
            )

            continue

        folders.append(entry)

    return folders


def process_batch(
    folder: Path,
    period_id: int
):

    # Only internally claimed UUID directories
    # are eligible for archive recovery.
    try:

        if str(UUID(folder.name)) != folder.name:
            raise ValueError()

    except ValueError:

        raise ValueError(
            "Invalid processing batch identifier."
        ) from None

    files = list(folder.iterdir())

    if len(files) != 2 or any(
        file.is_symlink() or not file.is_file()
        for file in files
    ):
        raise ValueError(
            "Invalid batch folder contents."
        )

    source_files = [
        file for file in files
        if file.suffix in {".csv", ".xml"}
    ]

    if len(source_files) != 1:
        raise ValueError(
            "Batch must contain one XML or CSV file."
        )

    data_path = source_files[0]

    manifest_path = folder / (
        data_path.name + ".manifest.json"
    )

    if manifest_path not in files:
        raise ValueError(
            "Matching signed manifest is missing."
        )

    with manifest_path.open("rb") as file:

        manifest = read_manifest(
            file.read(MAX_MANIFEST_BYTES + 1)
        )

    with data_path.open("rb") as file:

        data = file.read(
            MAX_FILE_BYTES + 1
        )

    # Use the same secure import service as
    # command-line and Staff browser imports.
    return imports.import_signed_file(
        data,
        manifest,
        data_path.name,
        period_id,
        automation_batch_id=folder.name
    )


def process_drop(data_dir=Path("data")):

    drop = data_dir / "drop"
    processing = data_dir / "processing"
    archive = data_dir / "archive"
    rejected = data_dir / "rejected"

    for directory in (
        drop,
        processing,
        archive,
        rejected
    ):
        directory.mkdir(
            parents=True,
            exist_ok=True
        )

    results = {
        "processed": 0,
        "rejected": 0,
        "deferred": 0
    }

    pending = batch_folders(drop)
    interrupted = batch_folders(processing)

    if not pending and not interrupted:
        return results

    # Validate configuration before claiming files.
    # Configuration errors are not source-file errors.
    try:

        period_id = (
            imports.configured_import_period_id()
        )

        expected_term = validate_academic_term(
            imports.IMPORT_TERM
        )

        period = find_period(period_id)

        if (
            period is None
            or period["name"] != expected_term
        ):
            raise ValueError(
                "Configured import period and term "
                "do not match an existing period."
            )

    except (ValueError, sqlite3.Error, OSError):

        logger.error(
            "Automation deferred: invalid import "
            "configuration or unavailable database."
        )

        results["deferred"] = (
            len(pending) + len(interrupted)
        )

        return results

    # Claim newly published batches with an
    # internally generated unique identifier.
    for folder in pending:

        try:

            destination = processing / str(uuid4())

            folder.rename(destination)

        except OSError:

            logger.error(
                "Unable to claim drop-folder batch."
            )

            results["deferred"] += 1

    # Include interrupted batches from earlier runs.
    for folder in batch_folders(processing):

        try:

            result = process_batch(
                folder,
                period_id
            )

        except ValueError as error:

            destination = rejected / folder.name
            outcome = "rejected"

            logger.warning(
                "Batch rejected: batch=%s reason=%s",
                folder.name,
                error
            )

        
        except (OSError, sqlite3.Error) as error:

            logger.error(
                "Batch deferred: batch=%s error=%s",
                folder.name,
                type(error).__name__
            )

            results["deferred"] += 1

            continue


        else:

            destination = archive / folder.name
            outcome = "processed"

            logger.info(
                "Batch verified: batch=%s office=%s "
                "accepted=%s rejected=%s recovered=%s",
                result["batch_id"],
                result["office"],
                result["accepted"],
                result["rejected"],
                result.get("recovered", False)
            )

        try:

            if destination.exists() or destination.is_symlink():
                raise OSError(
                    "Destination already exists."
                )

            folder.rename(destination)

            results[outcome] += 1

        except OSError:

            logger.error(
                "Unable to move batch=%s "
                "to its final directory.",
                folder.name
            )

            # Leave it in processing for the next run.
            results["deferred"] += 1

    return results


def main():

    log_dir = Path(
    os.getenv("AUTOMATION_LOG_DIR", "logs")
    )

    log_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    logging.Formatter.converter = time.gmtime

    logging.basicConfig(
        filename=log_dir / "automation.log",
        level=logging.INFO,
        encoding="utf-8",
        format=(
            "%(asctime)s %(levelname)s %(message)s"
        ),
        datefmt="%Y-%m-%dT%H:%M:%SZ"
    )

    logger.info("Automation started.")

    try:

        results = process_drop()

        summary = generate_daily_summary()

    except (OSError, sqlite3.Error, ValueError) as error:

        logger.error(
            "Automation failed: %s",
            type(error).__name__
        )

        return 1

    logger.info(
        "Import results: %s",
        results
    )

    logger.info(
        "HOLD summary generated for period=%s",
        summary["period_id"]
    )

    logger.info("Automation finished.")

    print(results)

    return 1 if results["deferred"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
