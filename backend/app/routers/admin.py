from datetime import date
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query
)

from app.database import get_db

from app.security.permissions import (
    require_roles
)

from app.services.registrar_service import (
    synchronize_registrar,
    RegistrarSyncBusy
)

from app.integrations.registrar_client import (
    RegistrarAPIError
)

from app.schemas import (
    ClearancePeriodCreate,
    ClearancePeriodUpdate
)

from app.services.deadline_service import (
    calculate_deadline
)

from app.repositories.periods import (
    create_period,
    find_period,
    list_periods,
    update_period,
    PeriodConflictError,
    PeriodNotFoundError,
    StalePeriodError
)

from app.utils.dates import today_ph
from app.utils.masking import mask_student_id

from app.integrations.holidays_client import (
    HolidaysAPIError
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administration"]
)


@router.post("/sync/registrar")
def sync_registrar(
    user: dict = Depends(
        require_roles("ADMIN")
    )
):
    try:
        return synchronize_registrar(
            actor_user_id=user["user_id"]
        )

    except RegistrarAPIError as error:
        logger.warning(
            "Registrar sync failed: %s",
            str(error)
        )

        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )

    except RegistrarSyncBusy as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


@router.get("/sync/registrar")
def list_registrar_sync_runs(
    limit: int = Query(default=50, ge=1, le=100),
    before: int | None = Query(default=None, gt=0, le=2**63 - 1),
    user: dict = Depends(require_roles("ADMIN"))
):
    last_id = before - 1 if before is not None else 2**63 - 1
    with get_db() as conn:
        rows = conn.execute("""
            SELECT sync_id, completed_at, rejected_count
            FROM registrar_sync_runs
            WHERE sync_id <= ?
            ORDER BY sync_id DESC
            LIMIT ?
        """, (last_id, limit + 1)).fetchall()

    return {
        "items": [dict(row) for row in rows[:limit]],
        "next_before": rows[limit - 1]["sync_id"] if len(rows) > limit else None
    }


@router.get("/sync/registrar/{sync_id}/rejections")
def get_registrar_rejections(
    sync_id: int = Path(gt=0),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),

    user: dict = Depends(
        require_roles("ADMIN")
    )
):
    with get_db() as conn:
        run = conn.execute("""
            SELECT sync_id
            FROM registrar_sync_runs
            WHERE sync_id = ?
        """, (sync_id,)).fetchone()

        if run is None:
            raise HTTPException(
                status_code=404,
                detail="Synchronization run not found."
            )

        rows = conn.execute("""
            SELECT
                record_number,
                reason,
                rejected_at
            FROM registrar_sync_rejections
            WHERE sync_id = ?
            ORDER BY record_number
            LIMIT ? OFFSET ?
        """, (
            sync_id,
            limit,
            offset
        )).fetchall()

        return {
            "sync_id": sync_id,
            "limit": limit,
            "offset": offset,
            "items": [
                dict(row) for row in rows
            ]
        }

#Periods Router
def stale_period_response():
    return HTTPException(
        status_code=409,
        detail={
            "code": "STALE_PERIOD_VERSION",
            "message": (
                "Another administrator updated this "
                "clearance period. Refresh and review "
                "the latest information before saving."
            )
        }
    )

@router.get("/periods")
def get_clearance_periods(
    user: dict = Depends(
        require_roles("ADMIN")
    )
):
    today = today_ph()

    return [
        {
            **period,
            "start_date_locked": (
                date.fromisoformat(
                    period["start_date"]
                ) <= today
            )
        }
        for period in list_periods()
    ]


@router.post("/periods", status_code=201)
def create_clearance_period(
    body: ClearancePeriodCreate,

    user: dict = Depends(
        require_roles("ADMIN")
    )
):
    start_date = date.fromisoformat(
        body.start_date
    )

    try:
        deadline = calculate_deadline(
            start_date,
            body.working_days
        )

        period_id = create_period(
            name=body.name,
            start_date=start_date,
            deadline=deadline
        )

    except HolidaysAPIError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )

    except PeriodConflictError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {
        "period_id": period_id,
        "name": body.name,
        "start_date": start_date.isoformat(),
        "working_days": body.working_days,
        "deadline": deadline.isoformat(),
        "version": 1
    }



@router.patch("/periods/{period_id}")
def update_clearance_period(
    body: ClearancePeriodUpdate,

    period_id: int = Path(gt=0),

    user: dict = Depends(
        require_roles("ADMIN")
    )
):
    existing = find_period(period_id)

    if existing is None:
        raise HTTPException(
            status_code=404,
            detail="Clearance period not found."
        )

    # 1. Reject stale forms before making
    # unnecessary external holiday API calls.
    if body.version != existing["version"]:
        raise stale_period_response()

    start_date = date.fromisoformat(
        body.start_date
    )

    original_start = date.fromisoformat(
        existing["start_date"]
    )

    # 2. Preserve started period dates.
    if (
        original_start <= today_ph()
        and start_date != original_start
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "The start date of a started "
                "period cannot be changed."
            )
        )

    try:
        # 3. Preserve or recalculate deadline.
        if body.working_days is None:

            if start_date != original_start:
                raise ValueError(
                    "Working days are required "
                    "when changing the start date."
                )

            deadline = date.fromisoformat(
                existing["deadline"]
            )

        else:
            deadline = calculate_deadline(
                start_date,
                body.working_days
            )

        # 4. Perform the authoritative version check
        # again inside the write transaction.
        updated = update_period(
            period_id=period_id,
            name=body.name,
            start_date=start_date,
            deadline=deadline,
            expected_version=body.version
        )

    except HolidaysAPIError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )

    except PeriodNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except StalePeriodError:
        raise stale_period_response()

    except PeriodConflictError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # 5. Log the administrator and version change.
    logger.info(
        "Clearance period updated: "
        "actor_user_id=%s period_id=%s "
        "old_version=%s new_version=%s "
        "old_start=%s new_start=%s "
        "old_deadline=%s new_deadline=%s",
        user["user_id"],
        period_id,
        existing["version"],
        updated["version"],
        existing["start_date"],
        updated["start_date"],
        existing["deadline"],
        updated["deadline"]
    )

    return {
        **updated,
        "working_days": body.working_days,
        "start_date_locked": (
            date.fromisoformat(
                updated["start_date"]
            ) <= today_ph()
        )
    }



#BATCH FILES IMPORTS

@router.get("/imports")
def get_imports(
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(require_roles("ADMIN"))
):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT
                b.batch_id,
                b.office,
                b.period_id,
                b.filename,
                b.source_created_at,
                b.processed_at,
                b.accepted_count,
                b.rejected_count,

                CASE
                    WHEN p.batch_id IS NULL THEN 'IMPORT'
                    ELSE 'UPLOAD'
                END AS source,

                p.actor_user_id,

                COALESCE(
                    u.username,
                    'SYSTEM_IMPORT'
                ) AS username

            FROM import_batches AS b

            LEFT JOIN import_upload_actors AS p
                ON b.batch_id = p.batch_id

            LEFT JOIN users AS u
                ON p.actor_user_id = u.user_id

            ORDER BY
                b.processed_at DESC,
                b.batch_id DESC

            LIMIT ? OFFSET ?
        """, (limit, offset)).fetchall()

        return [dict(row) for row in rows]

#Rejected Logs
@router.get("/rejections")
def get_rejections(
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(require_roles("ADMIN"))
):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT r.rejection_id,
                   r.batch_id,
                   b.office,
                   r.record_number,
                   r.student_id_masked,
                   r.reason,
                   r.rejected_at
            FROM import_rejections AS r
            JOIN import_batches AS b
                ON r.batch_id = b.batch_id
            ORDER BY r.rejection_id DESC
            LIMIT ? OFFSET ?
        """, (limit, offset)).fetchall()

        return [dict(row) for row in rows]


# Audit logs: manual and imported clearance decisions.
@router.get("/audit")
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(require_roles("ADMIN"))
):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT *
            FROM (
                SELECT
                    a.audit_id,
                    a.actor_user_id,
                    u.username,
                    a.student_id,
                    a.period_id,
                    a.office,
                    a.action,
                    a.old_status,
                    a.new_status,
                    a.reason,
                    a.created_at,
                    'MANUAL' AS source,
                    NULL AS batch_id

                FROM audit_logs AS a

                JOIN users AS u
                    ON a.actor_user_id = u.user_id

                UNION ALL

                SELECT
                    a.audit_id,
                    p.actor_user_id,
                    COALESCE(u.username, 'SYSTEM_IMPORT') AS username,
                    a.student_id,
                    b.period_id,
                    b.office,

                    CASE
                        WHEN a.new_status = 'CLEARED'
                            THEN 'SIGN_OFF'
                        ELSE 'PLACE_HOLD'
                    END AS action,

                    a.old_status,
                    a.new_status,
                    a.reason,
                    a.created_at,
                    CASE
                        WHEN p.batch_id IS NULL THEN 'IMPORT'
                        ELSE 'UPLOAD'
                    END AS source,
                    a.batch_id

                FROM import_clearance_audits AS a

                JOIN import_batches AS b
                    ON a.batch_id = b.batch_id
                    
                LEFT JOIN import_upload_actors AS p
                    ON a.batch_id = p.batch_id

                LEFT JOIN users AS u
                    ON p.actor_user_id = u.user_id
            )

            ORDER BY
                created_at DESC,
                source DESC,
                audit_id DESC

            LIMIT ? OFFSET ?
        """, (limit, offset)).fetchall()

        return [
            dict(row, student_id=mask_student_id(row["student_id"]))
            for row in rows
        ]
