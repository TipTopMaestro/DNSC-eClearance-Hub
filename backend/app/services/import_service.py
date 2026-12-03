from app.database import get_db

from app.security.manifests import (
    build_manifest,
    verify_manifest
)

from app.importers.pipeline import (
    prepare_import,
    MAX_FILE_BYTES
)

from app.repositories.clearance import save_clearance
from app.utils.dates import utc_now

class ImportConflictError(ValueError):
    pass

def import_signed_file(
    data: bytes,
    manifest: dict,
    filename: str,
    *,
    actor_user_id: int | None = None
):
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Import file is too large.")

    # 1. Verify authenticity and integrity.
    verify_manifest(data, manifest, filename)

    batch_id = manifest["batch_id"]
    office = manifest["office"]
    period_id = manifest["period_id"]
    created_at = manifest["created_at"]

    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")

        # 2. Reject an already imported batch.
        existing = conn.execute("""
            SELECT batch_id
            FROM import_batches
            WHERE batch_id = ?
        """, (batch_id,)).fetchone()

        if existing:
            raise ImportConflictError(
                "Replay detected: batch already imported."
            )

        # 3. Reject outdated batches.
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
            raise ImportConflictError("Outdated import batch.")

        # 4. Reuse our existing import pipeline.
        accepted, rejected = prepare_import(
            data,
            office,
            period_id
        )

        # 5. Record the import batch.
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
            manifest["sha256"],
            created_at,
            utc_now(),
            len(accepted),
            len(rejected)
        ))
        
        # Record browser upload provenance.
        # Automated signed imports have no human upload actor.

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

        
        
        # 6. Save and audit accepted clearance records.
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

            # Save the new clearance decision.
            save_clearance(conn, record)

            # Record the imported decision and its source.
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



        # 7. Save rejected-record logs.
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
    filename: str,
    period_id: int,
    user: dict
):
    office = user["office"]

    if (
        user["role"] != "STAFF"
        or office not in {"LIBRARY", "ACCOUNTING"}
    ):
        raise PermissionError(
            "Office is not authorized to import files."
        )

    if not data:
        raise ValueError("Import file is empty.")

    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Import file is too large.")

    if type(period_id) is not int or period_id <= 0:
        raise ValueError("Invalid clearance period ID.")

    # Create an internal authenticated batch.
    # The exchange key stays on the backend.
    manifest = build_manifest(
        data,
        office,
        period_id,
        filename
    )

    result = import_signed_file(
        data,
        manifest,
        filename,
        actor_user_id=user["user_id"]
    )

    return {
        **result,
        "source": "UPLOAD",
        "actor_user_id": user["user_id"]
    }
