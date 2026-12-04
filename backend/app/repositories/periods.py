from datetime import date

from app.database import get_db

class PeriodConflictError(Exception):
    pass

class PeriodNotFoundError(Exception):
    pass

class StalePeriodError(PeriodConflictError):
    pass

from app.utils.dates import today_ph


def check_period_conflicts(
    conn,
    name: str,
    start_date: date,
    deadline: date,
    exclude_id: int | None = None
):
    existing_name = conn.execute("""
        SELECT period_id
        FROM clearance_periods
        WHERE name = ?
            AND (? IS NULL OR period_id <> ?)
    """, (
        name,
        exclude_id,
        exclude_id
    )).fetchone()

    if existing_name:
        raise PeriodConflictError(
            "A period with this name already exists."
        )

    overlapping = conn.execute("""
        SELECT period_id
        FROM clearance_periods
        WHERE start_date <= ?
            AND deadline >= ?
            AND (? IS NULL OR period_id <> ?)
    """, (
        deadline.isoformat(),
        start_date.isoformat(),
        exclude_id,
        exclude_id
    )).fetchone()

    if overlapping:
        raise PeriodConflictError(
            "Clearance period overlaps an existing period."
        )


def create_period(
    name: str,
    start_date: date,
    deadline: date
):
    name = name.strip()

    if not name:
        raise ValueError(
            "Period name is required."
        )

    if deadline < start_date:
        raise ValueError(
            "Deadline cannot be before the start date."
        )

    with get_db() as conn:

        # Prevent another writer from inserting
        # a conflicting period between our check
        # and INSERT operation.
        conn.execute("BEGIN IMMEDIATE")

        existing_name = conn.execute("""
            SELECT period_id
            FROM clearance_periods
            WHERE name = ?
        """, (name,)).fetchone()

        if existing_name:
            raise PeriodConflictError(
                "A period with this name already exists."
            )

        overlapping = conn.execute("""
            SELECT period_id
            FROM clearance_periods
            WHERE start_date <= ?
                AND deadline >= ?
        """, (
            deadline.isoformat(),
            start_date.isoformat()
        )).fetchone()

        if overlapping:
            raise PeriodConflictError(
                "Clearance period overlaps an existing period."
            )

        cursor = conn.execute("""
            INSERT INTO clearance_periods (
                name,
                start_date,
                deadline
            )
            VALUES (?, ?, ?)
        """, (
            name,
            start_date.isoformat(),
            deadline.isoformat()
        ))

        return cursor.lastrowid


def find_period(period_id: int):
    with get_db() as conn:
        row = conn.execute("""
            SELECT *
            FROM clearance_periods
            WHERE period_id = ?
        """, (period_id,)).fetchone()

        return dict(row) if row else None


def list_periods():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT *
            FROM clearance_periods
            ORDER BY start_date DESC
        """).fetchall()

        return [dict(row) for row in rows]

def get_current_period(today: date):
    with get_db() as conn:
        row = conn.execute("""
            SELECT
                period_id,
                name,
                start_date,
                deadline

            FROM clearance_periods

            WHERE start_date <= ?

            ORDER BY
                start_date DESC,
                period_id DESC

            LIMIT 1
        """, (
            today.isoformat(),
        )).fetchone()

        return dict(row) if row else None




def update_period(
    period_id: int,
    name: str,
    start_date: date,
    deadline: date,
    *,
    expected_version: int
):
    name = name.strip()

    if not name:
        raise ValueError(
            "Period name is required."
        )

    if deadline < start_date:
        raise ValueError(
            "Deadline cannot be before the start date."
        )

    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")

        # 1. Retrieve the existing period.
        existing = conn.execute("""
            SELECT *
            FROM clearance_periods
            WHERE period_id = ?
        """, (
            period_id,
        )).fetchone()

        if existing is None:
            raise PeriodNotFoundError(
                "Clearance period not found."
            )

        # 2. Detect stale administrator forms.
        if existing["version"] != expected_version:
            raise StalePeriodError(
                "This clearance period has changed. "
                "Refresh and review it before saving."
            )

        # 3. Preserve the starting date of
        # periods that have already started.
        original_start = date.fromisoformat(
            existing["start_date"]
        )

        if (
            original_start <= today_ph()
            and start_date != original_start
        ):
            raise PeriodConflictError(
                "The start date of an existing started "
                "period cannot be changed."
            )

        # 4. Reject conflicts with other periods.
        check_period_conflicts(
            conn,
            name,
            start_date,
            deadline,
            exclude_id=period_id
        )

        # 5. Atomically update the matching version.
        cursor = conn.execute("""
            UPDATE clearance_periods
            SET
                name = ?,
                start_date = ?,
                deadline = ?,
                version = version + 1
            WHERE period_id = ?
                AND version = ?
        """, (
            name,
            start_date.isoformat(),
            deadline.isoformat(),
            period_id,
            expected_version
        ))

        # 6. Ensure exactly one row was updated.
        if cursor.rowcount != 1:
            raise StalePeriodError(
                "This clearance period has changed. "
                "Refresh and review it before saving."
            )

        # 7. Return the committed update's values.
        updated = conn.execute("""
            SELECT *
            FROM clearance_periods
            WHERE period_id = ?
        """, (
            period_id,
        )).fetchone()

        return dict(updated)

