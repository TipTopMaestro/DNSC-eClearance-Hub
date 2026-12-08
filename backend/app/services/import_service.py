from uuid import uuid4

from app.database import get_db

from app.config import (
    IMPORT_PERIOD_ID,
    IMPORT_TERM
)

from app.security.manifests import (
    verify_manifest,
    read_manifest,
    ORIGINAL_STARTER_TERM
)

from app.importers.pipeline import (
    prepare_import,
    MAX_FILE_BYTES
)

from app.repositories.clearance import (
    save_clearance
)

from app.utils.validators import (
    validate_academic_term
)

from app.utils.dates import utc_now


class ImportConflictError(ValueError):
    pass

def configured_import_period_id() -> int:

    try:

        period_id = int(IMPORT_PERIOD_ID)

        if not 1 <= period_id <= 2**63 - 1:
            raise ValueError()

    except ValueError:

        raise ValueError(
            "Import period is not configured."
        ) from None

    return period_id

def import_signed_file(
    data: bytes,
    manifest: dict,
    filename: str,
    period_id: int,
    *,
    actor_user_id: int | None = None,
    expected_office: str | None = None,
    automation_batch_id: str | None = None
):

    # 1. Enforce source file limits.
    if not data:
        raise ValueError(
            "Import file is empty."
        )

    if len(data) > MAX_FILE_BYTES:
        raise ValueError(
            "Import file is too large."
        )

    # 2. Verify authenticity before parsing records.
    verified = verify_manifest(
        data,
        manifest,
        filename
    )

    office = verified["office"]
    nonce = verified["nonce"]
    created_at = verified["created_at"]
    count = verified["record_count"]

    # 3. Enforce the authorized office.
    if (
        expected_office is not None
        and office != expected_office
    ):
        raise PermissionError(
            "Manifest source does not match "
            "the authorized office."
        )

    if (
        type(period_id) is not int
        or not 1 <= period_id <= 2**63 - 1
    ):
        raise ValueError(
            "Invalid clearance period ID."
        )

    # 4. Check trusted period configuration.
    configured_id = configured_import_period_id()

    if period_id != configured_id:
        raise ValueError(
            "Imports are not permitted for "
            "the selected clearance period."
        )

    expected_term = validate_academic_term(
        IMPORT_TERM
    )
    if (
        verified["is_starter_fixture"]
        and expected_term != ORIGINAL_STARTER_TERM
    ):
        raise ValueError(
            "Original starter files are only permitted "
            "for 1S 2026-2027."
        )

    batch_id = automation_batch_id or str(uuid4())

    with get_db() as conn:

        conn.execute("BEGIN IMMEDIATE")

        
        # 5. Persistent nonce replay protection.
        
        previous_receipt = conn.execute("""
            SELECT
                b.batch_id,
                b.office,
                b.period_id,
                b.filename,
                b.file_hash,
                b.source_created_at,
                b.accepted_count,
                b.rejected_count,
                r.record_count

            FROM starter_import_receipts AS r

            JOIN import_batches AS b
                ON b.batch_id = r.batch_id

            WHERE r.source_nonce = ?
        """, (nonce,)).fetchone()


        if previous_receipt:

            # Recovery is permitted only for the same
            # internally claimed automation directory
            # and exactly matching authenticated metadata.
            is_recovery = (
                automation_batch_id is not None
                and previous_receipt["batch_id"]
                    == automation_batch_id
                and previous_receipt["office"] == office
                and previous_receipt["period_id"] == period_id
                and previous_receipt["filename"] == filename
                and previous_receipt["file_hash"]
                    == verified["sha256"]
                and previous_receipt["source_created_at"]
                    == created_at
                and previous_receipt["record_count"] == count
            )

            if is_recovery:

                return {
                    "batch_id": previous_receipt["batch_id"],
                    "office": office,
                    "period_id": period_id,
                    "accepted": previous_receipt[
                        "accepted_count"
                    ],
                    "rejected": previous_receipt[
                        "rejected_count"
                    ],
                    "recovered": True
                }

            raise ImportConflictError(
                "Replay detected: "
                "source nonce already imported."
            )


        # 6. Validate period and academic term.
        period = conn.execute("""
            SELECT period_id, name
            FROM clearance_periods
            WHERE period_id = ?
        """, (period_id,)).fetchone()

        if period is None:
            raise ValueError(
                "Clearance period not found."
            )

        if period["name"] != expected_term:
            raise ValueError(
                "Academic term does not match "
                "the selected clearance period."
            )

        # 7. Prevent outdated source imports.
        newer = conn.execute("""
            SELECT batch_id
            FROM import_batches
            WHERE office = ?
                AND period_id = ?
                AND source_created_at >= ?
            LIMIT 1
        """, (
            office,
            period_id,
            created_at
        )).fetchone()

        if newer:

            raise ImportConflictError(
                "Outdated import batch."
            )

        # 8. Parse authenticated source records.
        accepted, rejected = prepare_import(
            data,
            office,
            period_id,
            expected_record_count=count
        )

        # 9. Save import batch metadata.
        conn.execute("""
            INSERT INTO import_batches (
                batch_id,
                office,
                period_id,
                filename,
                file_hash,
                source_created_at,
                processed_at,
                accepted_count,
                rejected_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            batch_id,
            office,
            period_id,
            filename,
            verified["sha256"],
            created_at,
            utc_now(),
            len(accepted),
            len(rejected)
        ))

        # 10. Consume the authenticated nonce.
        conn.execute("""
            INSERT INTO starter_import_receipts (
                source_nonce,
                batch_id,
                record_count
            )
            VALUES (?, ?, ?)
        """, (
            nonce,
            batch_id,
            count
        ))

        # 11. Preserve human upload provenance.
        if actor_user_id is not None:

            conn.execute("""
                INSERT INTO import_upload_actors (
                    batch_id,
                    actor_user_id
                )
                VALUES (?, ?)
            """, (
                batch_id,
                actor_user_id
            ))

        # 12. Save accepted clearance decisions.
        for record in accepted:

            previous = conn.execute("""
                SELECT status
                FROM clearance_records
                WHERE student_id = ?
                    AND period_id = ?
                    AND office = ?
            """, (
                record.student_id,
                record.period_id,
                record.office
            )).fetchone()

            old_status = (
                previous["status"]
                if previous is not None
                else None
            )

            save_clearance(conn, record)

            conn.execute("""
                INSERT INTO import_clearance_audits (
                    batch_id,
                    student_id,
                    old_status,
                    new_status,
                    reason,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                batch_id,
                record.student_id,
                old_status,
                record.status,
                record.reason,
                utc_now()
            ))

        # 13. Save rejected record logs.
        for record in rejected:

            conn.execute("""
                INSERT INTO import_rejections (
                    batch_id,
                    record_number,
                    student_id_masked,
                    reason,
                    rejected_at
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                batch_id,
                record["record_number"],
                record["student_id_masked"],
                record["reason"],
                utc_now()
            ))

    return {
        "batch_id": batch_id,
        "office": office,
        "period_id": period_id,
        "accepted": len(accepted),
        "rejected": len(rejected)
    }


def import_uploaded_file(
    data: bytes,
    manifest_data: bytes,
    filename: str,
    period_id: int,
    user: dict
):

    office = user["office"]

    # 1. Validate the authenticated user's office.
    if (
        user["role"] != "STAFF"
        or office not in {
            "LIBRARY",
            "ACCOUNTING"
        }
    ):
        raise PermissionError(
            "Office is not authorized to import files."
        )

    # 2. Read the original signed manifest.
    manifest = read_manifest(
        manifest_data
    )

    # 3. Reuse the shared secure import service.
    result = import_signed_file(
        data,
        manifest,
        filename,
        period_id,
        actor_user_id=user["user_id"],
        expected_office=office
    )

    # 4. Preserve upload provenance.
    return {
        **result,
        "source": "UPLOAD",
        "actor_user_id": user["user_id"]
    }

