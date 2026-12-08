
import json

from datetime import date
from pathlib import Path

import pytest

import app.security.manifests as manifests
import app.services.import_service as service

from app.database import get_db

from app.repositories.students import upsert_student
from app.repositories.periods import create_period

from app.mappers.registrar_mapper import (
    map_registrar_record
)

from app.security.manifests import (
    read_manifest,
    verify_manifest,
    canonical_json,
    get_office_key,
    sign
)

from app.services.import_service import (
    import_signed_file,
    ImportConflictError
)


STARTER_DIR = (
    Path(__file__).resolve().parents[1]
    / "mock_sources"
    / "starter_kit"
)

LIBRARY_FILE = "library_export_2026-11-20.xml"

ACCOUNTING_FILE = (
    "accounting_balances_2026-11-20.csv"
)

TERM = "1S 2026-2027"


@pytest.fixture(autouse=True)
def configure_keys(monkeypatch):

    monkeypatch.setattr(
        manifests,
        "ENABLE_STARTER_IMPORTS",
        True
    )

    monkeypatch.setattr(
        manifests,
        "STARTER_HMAC_KEY",
        "it312-starter-demo-key-change-me"
    )


def read_pair(filename, folder="drop_folder"):

    directory = STARTER_DIR / folder

    data = (
        directory / filename
    ).read_bytes()

    manifest = read_manifest(
        (
            directory
            / (filename + ".manifest.json")
        ).read_bytes()
    )

    return data, manifest


@pytest.fixture
def import_period(client, monkeypatch):

    with (
        STARTER_DIR / "registrar_students.json"
    ).open(encoding="utf-8") as file:

        students = json.load(file)["students"]

    with get_db() as conn:

        for source in students:

            upsert_student(
                map_registrar_record(source),
                conn=conn
            )

    period_id = create_period(
        name=TERM,
        start_date=date(2026, 12, 11),
        deadline=date(2026, 12, 24)
    )

    monkeypatch.setattr(
        service,
        "IMPORT_PERIOD_ID",
        str(period_id)
    )

    monkeypatch.setattr(
        service,
        "IMPORT_TERM",
        TERM
    )

    return period_id


def snapshot():

    tables = (
        "import_batches",
        "starter_import_receipts",
        "clearance_records",
        "import_rejections",
        "import_clearance_audits",
        "import_upload_actors"
    )

    with get_db() as conn:

        return {
            table: [
                tuple(row)
                for row in conn.execute(
                    f"SELECT * FROM {table}"
                ).fetchall()
            ]
            for table in tables
        }


def resign_for_test(manifest):

    unsigned = manifest.copy()
    unsigned.pop("signature", None)

    office = unsigned["source"].upper()

    return {
        **unsigned,
        "signature": sign(
            canonical_json(unsigned),
            get_office_key(office)
        )
    }


@pytest.mark.parametrize(
    "filename,office,count",
    [
        (LIBRARY_FILE, "LIBRARY", 29),
        (ACCOUNTING_FILE, "ACCOUNTING", 42)
    ]
)
def test_valid_signature(
    filename,
    office,
    count
):

    data, manifest = read_pair(filename)

    result = verify_manifest(
        data,
        manifest,
        filename
    )

    assert result["office"] == office

    assert result["record_count"] == count

    assert result["created_at"] == (
        "2026-11-20T14:00:00+00:00"
    )


def test_tampered_file():

    data, manifest = read_pair(
        ACCOUNTING_FILE,
        folder="tamper_tests"
    )

    with pytest.raises(
        ValueError,
        match="hash mismatch"
    ):

        verify_manifest(
            data,
            manifest,
            ACCOUNTING_FILE
        )


def test_tampered_manifest():

    data, manifest = read_pair(LIBRARY_FILE)

    manifest["record_count"] = 30

    with pytest.raises(
        ValueError,
        match="manifest signature"
    ):

        verify_manifest(
            data,
            manifest,
            LIBRARY_FILE
        )


def test_invalid_signature():

    data, manifest = read_pair(LIBRARY_FILE)

    manifest["signature"] = "0" * 64

    with pytest.raises(
        ValueError,
        match="manifest signature"
    ):

        verify_manifest(
            data,
            manifest,
            LIBRARY_FILE
        )


def test_wrong_starter_key(monkeypatch):

    data, manifest = read_pair(LIBRARY_FILE)

    monkeypatch.setattr(
        manifests,
        "STARTER_HMAC_KEY",
        "incorrect-key"
    )

    with pytest.raises(ValueError):

        verify_manifest(
            data,
            manifest,
            LIBRARY_FILE
        )


def test_starter_imports_disabled(monkeypatch):

    data, manifest = read_pair(LIBRARY_FILE)

    monkeypatch.setattr(
        manifests,
        "ENABLE_STARTER_IMPORTS",
        False
    )

    with pytest.raises(
        ValueError,
        match="disabled"
    ):

        verify_manifest(
            data,
            manifest,
            LIBRARY_FILE
        )


def test_public_key_cannot_sign_new_manifest():

    data, manifest = read_pair(LIBRARY_FILE)

    manifest["nonce"] = "a" * 32

    unsigned = manifest.copy()
    unsigned.pop("signature")

    manifest["signature"] = sign(
        canonical_json(unsigned),
        manifests.STARTER_HMAC_KEY.encode("utf-8")
    )

    with pytest.raises(
        ValueError,
        match="manifest signature"
    ):

        verify_manifest(
            data,
            manifest,
            LIBRARY_FILE
        )


def test_office_key_can_sign_new_manifest():

    data, manifest = read_pair(LIBRARY_FILE)

    manifest["nonce"] = "a" * 32

    manifest = resign_for_test(manifest)

    result = verify_manifest(
        data,
        manifest,
        LIBRARY_FILE
    )

    assert result["nonce"] == "a" * 32
    assert result["office"] == "LIBRARY"


def test_legacy_manifest_rejected():

    data, manifest = read_pair(LIBRARY_FILE)

    manifest["batch_id"] = "legacy-batch"

    with pytest.raises(
        ValueError,
        match="manifest fields"
    ):

        verify_manifest(
            data,
            manifest,
            LIBRARY_FILE
        )


def test_duplicate_manifest_fields():

    with pytest.raises(ValueError):

        read_manifest(
            b'{"nonce":"a","nonce":"b"}'
        )


@pytest.mark.parametrize(
    "filename,accepted,rejected",
    [
        (LIBRARY_FILE, 24, 5),
        (ACCOUNTING_FILE, 39, 3)
    ]
)
def test_successful_secure_import(
    import_period,
    filename,
    accepted,
    rejected
):

    data, manifest = read_pair(filename)

    result = import_signed_file(
        data,
        manifest,
        filename,
        import_period
    )

    assert result["accepted"] == accepted
    assert result["rejected"] == rejected

    with get_db() as conn:

        receipt = conn.execute("""
            SELECT source_nonce, record_count
            FROM starter_import_receipts
            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()

        audit_count = conn.execute("""
            SELECT COUNT(*) AS total
            FROM import_clearance_audits
            WHERE batch_id = ?
        """, (
            result["batch_id"],
        )).fetchone()["total"]

    assert receipt["source_nonce"] == manifest["nonce"]

    assert receipt["record_count"] == (
        accepted + rejected
    )

    assert audit_count == accepted


def test_replay_attack(import_period):

    data, manifest = read_pair(LIBRARY_FILE)

    import_signed_file(
        data,
        manifest,
        LIBRARY_FILE,
        import_period
    )

    before = snapshot()

    with pytest.raises(
        ImportConflictError,
        match="Replay detected"
    ):

        import_signed_file(
            data,
            manifest,
            LIBRARY_FILE,
            import_period
        )

    assert snapshot() == before


def test_outdated_batch(import_period):

    data, manifest = read_pair(LIBRARY_FILE)

    import_signed_file(
        data,
        manifest,
        LIBRARY_FILE,
        import_period
    )

    manifest["nonce"] = "b" * 32

    manifest["created_at"] = (
        "2026-11-19T22:00:00+08:00"
    )

    manifest = resign_for_test(manifest)

    before = snapshot()

    with pytest.raises(
        ImportConflictError,
        match="Outdated"
    ):

        import_signed_file(
            data,
            manifest,
            LIBRARY_FILE,
            import_period
        )

    assert snapshot() == before


def test_wrong_office(import_period):

    data, manifest = read_pair(LIBRARY_FILE)

    before = snapshot()

    with pytest.raises(PermissionError):

        import_signed_file(
            data,
            manifest,
            LIBRARY_FILE,
            import_period,
            expected_office="ACCOUNTING"
        )

    assert snapshot() == before


def test_wrong_period(import_period):

    data, manifest = read_pair(LIBRARY_FILE)

    before = snapshot()

    with pytest.raises(
        ValueError,
        match="not permitted"
    ):

        import_signed_file(
            data,
            manifest,
            LIBRARY_FILE,
            import_period + 1
        )

    assert snapshot() == before


def test_record_count_mismatch(import_period):

    data, manifest = read_pair(LIBRARY_FILE)

    manifest["record_count"] = 28
    manifest = resign_for_test(manifest)

    before = snapshot()

    with pytest.raises(
        ValueError,
        match="record count mismatch"
    ):

        import_signed_file(
            data,
            manifest,
            LIBRARY_FILE,
            import_period
        )

    assert snapshot() == before


def test_tampered_file_not_saved(
    import_period,
    monkeypatch
):

    data, manifest = read_pair(LIBRARY_FILE)

    before = snapshot()

    def unexpected_parser(*args, **kwargs):

        pytest.fail(
            "Tampered file must not be parsed."
        )

    monkeypatch.setattr(
        service,
        "prepare_import",
        unexpected_parser
    )

    with pytest.raises(ValueError):

        import_signed_file(
            data + b"\n",
            manifest,
            LIBRARY_FILE,
            import_period
        )

    assert snapshot() == before


def test_import_rollback(
    import_period,
    monkeypatch
):

    data, manifest = read_pair(LIBRARY_FILE)

    before = snapshot()

    original_save = service.save_clearance

    def failed_save(conn, record):

        original_save(conn, record)

        raise RuntimeError(
            "Simulated database failure."
        )

    with monkeypatch.context() as patch:

        patch.setattr(
            service,
            "save_clearance",
            failed_save
        )

        with pytest.raises(RuntimeError):

            import_signed_file(
                data,
                manifest,
                LIBRARY_FILE,
                import_period
            )

    assert snapshot() == before

    result = import_signed_file(
        data,
        manifest,
        LIBRARY_FILE,
        import_period
    )

    assert result["accepted"] == 24


def test_rejection_masks_valid_student_id(
    import_period
):

    data, manifest = read_pair(LIBRARY_FILE)

    result = import_signed_file(
        data,
        manifest,
        LIBRARY_FILE,
        import_period
    )

    with get_db() as conn:

        rows = conn.execute("""
            SELECT
                record_number,
                student_id_masked

            FROM import_rejections

            WHERE batch_id = ?

            ORDER BY record_number
        """, (
            result["batch_id"],
        )).fetchall()

    rejected = {
        row["record_number"]: row["student_id_masked"]
        for row in rows
    }

    assert rejected[1] == "******9928"

    assert rejected[27] is None

    assert rejected[29] == "******9928"


@pytest.mark.parametrize(
    "filename",
    [LIBRARY_FILE, ACCOUNTING_FILE]
)
def test_original_starter_cannot_import_into_another_term(
    import_period,
    monkeypatch,
    filename
):

    wrong_period = create_period(
        name="2S 2026-2027",
        start_date=date(2027, 3, 15),
        deadline=date(2027, 3, 31)
    )

    monkeypatch.setattr(
        service,
        "IMPORT_PERIOD_ID",
        str(wrong_period)
    )

    monkeypatch.setattr(
        service,
        "IMPORT_TERM",
        "2S 2026-2027"
    )

    data, manifest = read_pair(filename)

    before = snapshot()

    with pytest.raises(
        ValueError,
        match="only permitted"
    ):

        import_signed_file(
            data,
            manifest,
            filename,
            wrong_period
        )

    assert snapshot() == before


def test_wrong_accounting_term_does_not_consume_nonce(
    import_period,
    signed_manifest,
    accounting_export
):

    data = accounting_export().replace(
        b"1S 2026-2027",
        b"2S 2026-2027"
    )

    filename = "accounting.csv"

    manifest = signed_manifest(
        data,
        "ACCOUNTING",
        filename,
        1
    )

    before = snapshot()

    with pytest.raises(
        ValueError,
        match="different academic term"
    ):

        import_signed_file(
            data,
            manifest,
            filename,
            import_period
        )

    assert snapshot() == before
