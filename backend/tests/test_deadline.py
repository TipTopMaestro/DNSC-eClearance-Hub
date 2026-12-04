from app.database import get_db

from app.repositories.periods import (
    create_period,
    find_period
)

import app.repositories.periods as period_repository
import app.routers.admin as admin_router



PERIOD_URL = "/api/v1/admin/periods"


def existing_period_body(
    working_days=None
):
    return {
        "name": "Test Semester",
        "start_date": "2026-11-24",
        "working_days": working_days
    }


def freeze_period_date(monkeypatch):
    today = lambda: date(2026, 12, 4)

    monkeypatch.setattr(
        period_repository,
        "today_ph",
        today
    )

    monkeypatch.setattr(
        admin_router,
        "today_ph",
        today
    )


# List existing periods.

def test_admin_list_periods(client):
    response = client.get(
        PERIOD_URL,
        headers=make_admin(client)
    )

    assert response.status_code == 200

    periods = response.json()

    assert len(periods) == 1
    assert periods[0]["period_id"] == 1
    assert periods[0]["name"] == "Test Semester"


# Rename without recalculating the deadline.

def test_rename_period(client):
    body = existing_period_body()

    body["name"] = "Updated Test Semester"

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["period_id"] == 1

    assert updated["name"] == (
        "Updated Test Semester"
    )

    assert updated["deadline"] == "2026-12-10"


# Recalculate the deadline.

def test_update_period_deadline(client):
    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["period_id"] == 1
    assert updated["working_days"] == 15

    # Based on this test module's mocked holidays.
    assert updated["deadline"] == "2026-12-15"

    assert find_period(1)["deadline"] == (
        "2026-12-15"
    )


# Verify that clearance records are preserved.

def test_update_preserves_clearance_records(
    client
):
    staff_headers = login_headers(
        client,
        "library01"
    )

    clearance_response = client.patch(
        "/api/v1/staff/clearance/2023-0104",
        params={"period_id": 1},
        json={
            "status": "HOLD",
            "reason": "Unreturned book."
        },
        headers=staff_headers
    )

    assert clearance_response.status_code == 200

    with get_db() as conn:
        before = conn.execute("""
            SELECT *
            FROM clearance_records
            WHERE period_id = ?
        """, (1,)).fetchall()

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 200

    with get_db() as conn:
        after = conn.execute("""
            SELECT *
            FROM clearance_records
            WHERE period_id = ?
        """, (1,)).fetchall()

    assert [dict(row) for row in before] == [
        dict(row) for row in after
    ]


# Prevent unauthorized period management.

@pytest.mark.parametrize(
    "username",
    ["student01", "library01"]
)
def test_non_admin_cannot_manage_periods(
    client,
    username
):
    headers = login_headers(
        client,
        username
    )

    list_response = client.get(
        PERIOD_URL,
        headers=headers
    )

    update_response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(),
        headers=headers
    )

    assert list_response.status_code == 403
    assert update_response.status_code == 403


# Reject nonexistent periods.

def test_update_nonexistent_period(client):
    response = client.patch(
        f"{PERIOD_URL}/999999",
        json=existing_period_body(),
        headers=make_admin(client)
    )

    assert response.status_code == 404


# Reject overlapping schedules.

def test_update_overlapping_period(client):
    create_period(
        name="Next Semester",
        start_date=date(2026, 12, 20),
        deadline=date(2027, 1, 5)
    )

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=25
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 409

    # The previous deadline must remain intact.
    assert find_period(1)["deadline"] == (
        "2026-12-10"
    )


# Reject duplicate names.

def test_update_duplicate_period_name(client):
    create_period(
        name="Next Semester",
        start_date=date(2026, 12, 20),
        deadline=date(2027, 1, 5)
    )

    body = existing_period_body()
    body["name"] = "Next Semester"

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 409

    assert find_period(1)["name"] == (
        "Test Semester"
    )


# Prevent changing a started period's start date.

def test_started_period_start_date_locked(
    client,
    monkeypatch
):
    freeze_period_date(monkeypatch)

    body = existing_period_body(
        working_days=15
    )

    body["start_date"] = "2026-11-25"

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 409

    assert find_period(1)["start_date"] == (
        "2026-11-24"
    )


# Allow editing a future period's start date.

def test_update_future_period_start_date(
    client,
    monkeypatch
):
    freeze_period_date(monkeypatch)

    period_id = create_period(
        name="Future Semester",
        start_date=date(2026, 12, 24),
        deadline=date(2027, 1, 4)
    )

    response = client.patch(
        f"{PERIOD_URL}/{period_id}",
        json={
            "name": "Future Semester",
            "start_date": "2027-01-04",
            "working_days": 3
        },
        headers=make_admin(client)
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["period_id"] == period_id
    assert updated["start_date"] == "2027-01-04"
    assert updated["deadline"] == "2027-01-07"


# Require recalculation when moving a future start date.

def test_future_start_change_requires_working_days(
    client,
    monkeypatch
):
    freeze_period_date(monkeypatch)

    period_id = create_period(
        name="Future Semester",
        start_date=date(2026, 12, 24),
        deadline=date(2027, 1, 4)
    )

    response = client.patch(
        f"{PERIOD_URL}/{period_id}",
        json={
            "name": "Future Semester",
            "start_date": "2026-12-23",
            "working_days": None
        },
        headers=make_admin(client)
    )

    assert response.status_code == 400

    assert find_period(period_id)["start_date"] == (
        "2026-12-24"
    )


# Invalid working-day values.

@pytest.mark.parametrize(
    "working_days",
    [0, -1, 366, True]
)
def test_update_invalid_working_days(
    client,
    working_days
):
    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=working_days
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 422


# Holiday API failure must not update the period.

def test_holiday_failure_during_period_update(
    client,
    monkeypatch
):
    def unavailable(year):
        raise HolidaysAPIError(
            "Holidays API is unavailable.",
            503
        )

    monkeypatch.setattr(
        service,
        "get_public_holidays",
        unavailable
    )

    before = find_period(1)

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 503
    assert find_period(1) == before


# Renaming a period must not require the holiday API.

def test_rename_without_holiday_api(
    client,
    monkeypatch
):
    def unavailable(year):
        raise HolidaysAPIError(
            "Holidays API is unavailable.",
            503
        )

    monkeypatch.setattr(
        service,
        "get_public_holidays",
        unavailable
    )

    body = existing_period_body()
    body["name"] = "Renamed Semester"

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 200

    assert response.json()["deadline"] == (
        "2026-12-10"
    )
