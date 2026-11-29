import base64
import qrcode

from datetime import datetime, timedelta, timezone
from io import BytesIO
from uuid import uuid4

from app.database import get_db

from app.security.slip_tokens import (
    sign_slip,
    verify_slip_token
)

from app.services.clearance_service import (
    calculate_overall_status
)


SLIP_VALIDITY_HOURS = 24


class SlipNotFoundError(Exception):
    pass


class SlipNotEligibleError(Exception):
    pass


def get_current_status(conn, student_id, period_id):
    records = conn.execute("""
        SELECT office, status, reason, updated_at
        FROM clearance_records
        WHERE student_id = ?
            AND period_id = ?
    """, (
        student_id,
        period_id
    )).fetchall()

    summary = calculate_overall_status(
        [dict(record) for record in records]
    )

    return summary["overall_status"]


def generate_qr(token: str) -> str:
    image = qrcode.make(token)

    buffer = BytesIO()

    image.save(buffer, format="PNG")

    encoded = base64.b64encode(
        buffer.getvalue()
    ).decode("ascii")

    return f"data:image/png;base64,{encoded}"


def issue_slip(student_id: str, period_id: int):
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")

        student = conn.execute("""
            SELECT student_id, full_name
            FROM students
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        if student is None:
            raise SlipNotFoundError("Student not found.")

        period = conn.execute("""
            SELECT period_id, name
            FROM clearance_periods
            WHERE period_id = ?
        """, (period_id,)).fetchone()

        if period is None:
            raise SlipNotFoundError(
                "Clearance period not found."
            )

        status = get_current_status(
            conn,
            student_id,
            period_id
        )

        if status != "CLEARED":
            raise SlipNotEligibleError(
                "All offices must be cleared before issuing a slip."
            )

        slip_id = uuid4().hex

        issued_at = datetime.now(
            timezone.utc
        ).replace(microsecond=0)

        expires_at = issued_at + timedelta(
            hours=SLIP_VALIDITY_HOURS
        )

        token = sign_slip(slip_id)

        qr_code = generate_qr(token)

        conn.execute("""
            INSERT INTO clearance_slips (
                slip_id,
                student_id,
                period_id,
                issued_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            slip_id,
            student_id,
            period_id,
            issued_at.isoformat(),
            expires_at.isoformat()
        ))

        return {
            "slip_id": slip_id,
            "student_id": student_id,
            "full_name": student["full_name"],
            "period_id": period_id,
            "period_name": period["name"],
            "status": "CLEARED",
            "issued_at": issued_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "token": token,
            "qr_code": qr_code
        }

#SLIPS VERIFICATIONS

def verify_slip(token: str):
    slip_id = verify_slip_token(token)

    if slip_id is None:
        return {
            "valid": False,
            "reason": "Invalid clearance token."
        }

    with get_db() as conn:
        conn.execute("BEGIN")

        slip = conn.execute("""
            SELECT cs.slip_id,
                   cs.student_id,
                   cs.period_id,
                   cs.issued_at,
                   cs.expires_at,
                   cs.revoked_at,
                   s.full_name,
                   p.name AS period_name

            FROM clearance_slips AS cs

            JOIN students AS s
                ON cs.student_id = s.student_id

            JOIN clearance_periods AS p
                ON cs.period_id = p.period_id

            WHERE cs.slip_id = ?
        """, (slip_id,)).fetchone()

        if slip is None:
            return {
                "valid": False,
                "reason": "Clearance slip not found."
            }

        if slip["revoked_at"] is not None:
            return {
                "valid": False,
                "reason": "Clearance slip has been revoked."
            }

        expires_at = datetime.fromisoformat(
            slip["expires_at"]
        )

        if datetime.now(timezone.utc) >= expires_at:
            return {
                "valid": False,
                "reason": "Clearance slip has expired."
            }

        status = get_current_status(
            conn,
            slip["student_id"],
            slip["period_id"]
        )

        if status != "CLEARED":
            return {
                "valid": False,
                "reason": "Student clearance is no longer complete."
            }

        return {
            "valid": True,
            "slip_id": slip["slip_id"],
            "student_id": slip["student_id"],
            "full_name": slip["full_name"],
            "period_id": slip["period_id"],
            "period_name": slip["period_name"],
            "issued_at": slip["issued_at"],
            "expires_at": slip["expires_at"],
            "status": "CLEARED"
        }
