
import json

from datetime import date
from pathlib import Path

from app.database import get_db

import app.services.import_service as imports

from automation.process_drop import process_drop

import automation.daily_summary as summary


def create_batch(
    tmp_path,
    data,
    manifest,
    name="test-batch"
):

    folder = tmp_path / "drop" / name

    folder.mkdir(parents=True)

    filename = manifest["file"]

    (folder / filename).write_bytes(data)

    (
        folder / (filename + ".manifest.json")
    ).write_text(
        json.dumps(manifest),
        encoding="utf-8"
    )

    return folder


def import_counts():

    tables = (
        "import_batches",
        "starter_import_receipts",
        "clearance_records",
        "import_clearance_audits"
    )

    with get_db() as conn:

        return {
            table: conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            for table in tables
        }


def test_valid_batch_archived(
    official_import_period,
    signed_manifest,
    accounting_export,
    tmp_path
):

    data = accounting_export()

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    folder = create_batch(
        tmp_path,
        data,
        manifest
    )

    result = process_drop(tmp_path)

    assert result == {
        "processed": 1,
        "rejected": 0,
        "deferred": 0
    }

    assert not folder.exists()

    archives = list(
        (tmp_path / "archive").iterdir()
    )

    assert len(archives) == 1

    with get_db() as conn:

        batch = conn.execute("""
            SELECT batch_id
            FROM import_batches
        """).fetchone()

    assert archives[0].name == batch["batch_id"]

    assert (
        archives[0] / "accounting.csv"
    ).read_bytes() == data

    assert json.loads(
        (
            archives[0]
            / "accounting.csv.manifest.json"
        ).read_text(encoding="utf-8")
    ) == manifest

    assert import_counts()["import_batches"] == 1


def test_tampered_batch_rejected(
    official_import_period,
    signed_manifest,
    accounting_export,
    tmp_path
):

    data = accounting_export()

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    tampered = accounting_export("0.00")

    create_batch(
        tmp_path,
        tampered,
        manifest
    )

    result = process_drop(tmp_path)

    assert result["processed"] == 0
    assert result["rejected"] == 1

    assert len(list(
        (tmp_path / "rejected").iterdir()
    )) == 1

    assert import_counts()["import_batches"] == 0


def test_empty_drop_folder(tmp_path):

    assert process_drop(tmp_path) == {
        "processed": 0,
        "rejected": 0,
        "deferred": 0
    }


def test_missing_manifest(
    official_import_period,
    accounting_export,
    tmp_path
):

    folder = tmp_path / "drop" / "test-batch"

    folder.mkdir(parents=True)

    (
        folder / "accounting.csv"
    ).write_bytes(accounting_export())

    result = process_drop(tmp_path)

    assert result["rejected"] == 1
    assert not folder.exists()

    assert import_counts()["import_batches"] == 0


def test_legacy_manifest_filename_rejected(
    official_import_period,
    signed_manifest,
    accounting_export,
    tmp_path
):

    data = accounting_export()

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    folder = create_batch(
        tmp_path,
        data,
        manifest
    )

    (
        folder / "accounting.csv.manifest.json"
    ).rename(folder / "manifest.json")

    result = process_drop(tmp_path)

    assert result["rejected"] == 1

    assert import_counts()["import_batches"] == 0


def test_replayed_batch_rejected(
    official_import_period,
    signed_manifest,
    accounting_export,
    tmp_path
):

    data = accounting_export()

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    create_batch(tmp_path, data, manifest)

    assert process_drop(tmp_path)["processed"] == 1

    before = import_counts()

    # A fresh submission receives a new internal ID.
    create_batch(tmp_path, data, manifest)

    result = process_drop(tmp_path)

    assert result["rejected"] == 1

    assert import_counts() == before


def test_invalid_configuration_deferred(
    official_import_period,
    signed_manifest,
    accounting_export,
    tmp_path,
    monkeypatch
):

    data = accounting_export()

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    folder = create_batch(
        tmp_path,
        data,
        manifest
    )

    monkeypatch.setattr(
        imports,
        "IMPORT_PERIOD_ID",
        ""
    )

    result = process_drop(tmp_path)

    assert result["deferred"] == 1
    assert result["rejected"] == 0

    # Configuration failures must not consume files.
    assert folder.exists()

    assert import_counts()["import_batches"] == 0


def test_archive_failure_recovery(
    official_import_period,
    signed_manifest,
    accounting_export,
    tmp_path,
    monkeypatch
):

    data = accounting_export()

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        "accounting.csv",
        1
    )

    create_batch(tmp_path, data, manifest)

    original_rename = Path.rename

    def failed_archive(self, target):

        if Path(target).parent.name == "archive":
            raise OSError(
                "Simulated archive failure."
            )

        return original_rename(
            self,
            target
        )

    with monkeypatch.context() as patch:

        patch.setattr(
            Path,
            "rename",
            failed_archive
        )

        first = process_drop(tmp_path)

    assert first["processed"] == 0
    assert first["deferred"] == 1

    assert import_counts()["import_batches"] == 1

    processing = list(
        (tmp_path / "processing").iterdir()
    )

    assert len(processing) == 1

    before = import_counts()

    # Retry the same internally claimed directory.
    second = process_drop(tmp_path)

    assert second["processed"] == 1
    assert second["rejected"] == 0

    assert import_counts() == before

    assert not list(
        (tmp_path / "processing").iterdir()
    )

    assert len(list(
        (tmp_path / "archive").iterdir()
    )) == 1


def test_daily_summary(
    client,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        summary,
        "today_ph",
        lambda: date(2026, 11, 28)
    )

    result = summary.generate_daily_summary(
        tmp_path
    )

    assert result["period_id"] == 1
    assert len(result["offices"]) == 4

    output = (
        tmp_path / "reports"
        / "hold-summary-2026-11-28.json"
    )

    assert output.exists()


def test_missing_clearance_is_hold(
    client,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        summary,
        "today_ph",
        lambda: date(2026, 11, 28)
    )

    result = summary.generate_daily_summary(
        tmp_path
    )

    for office in result["offices"]:

        assert office["hold_count"] == 1

        assert "****-0104" in (
            office["students_on_hold"]
        )
