
from datetime import date

import pytest

import app.services.deadline_service as service
import app.repositories.periods as period_repository
import app.routers.admin as admin_router
import app.routers.deadlines as deadline_router

from app.database import get_db

from app.repositories.users import create_user

from app.repositories.periods import (
    create_period,
    find_period,
    get_current_period
)

from app.integrations.holidays_client import (
    HolidaysAPIError
)


# ==================================================
# TEST CONSTANTS
# ==================================================

PERIOD_URL = "/api/v1/admin/periods"
CURRENT_DEADLINE_URL = "/api/v1/deadlines/current"

PASSWORD = "TestPassword123!"


# ==================================================
# FIXTURES
# ==================================================

@pytest.fixture(autouse=True)
def mock_holidays(monkeypatch):
    holiday_data = {
        2026: frozenset({
            date(2026, 12, 25),
            date(2026, 12, 30),
            date(2026, 12, 31)
        }),
        2027: frozenset({
            date(2027, 1, 1)
        })
    }

    monkeypatch.setattr(
        service,
        "get_public_holidays",
        lambda year: holiday_data.get(
            year, frozenset()
        )
    )

    monkeypatch.setattr(
        service,
        "EXTRA_NON_WORKING_DATES",
        frozenset()
    )


@pytest.fixture(autouse=True)
def freeze_period_date(monkeypatch):
    # Keep period management tests independent
    # of the actual system date.

    def today():
        return date(2026, 12, 4)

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

    monkeypatch.setattr(
        deadline_router,
        "today_ph",
        today
    )


# ==================================================
# TEST HELPERS
# ==================================================

def login_headers(client, username):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": username,
            "password": PASSWORD
        }
    )

    assert response.status_code == 200

    return {
        "Authorization": (
            "Bearer "
            + response.json()["access_token"]
        )
    }


def make_admin(client):
    create_user(
        username="deadlineadmin",
        password=PASSWORD,
        role="ADMIN"
    )

    return login_headers(
        client,
        "deadlineadmin"
    )


def sample_period():
    return {
        "name": "Holiday Test Semester",
        "start_date": "2026-12-24",
        "working_days": 3
    }


def existing_period_body(
    working_days=None,
    version=1
):
    return {
        "name": "Test Semester",
        "start_date": "2026-11-24",
        "working_days": working_days,
        "version": version
    }


# ==================================================
# DEADLINE CALCULATION TESTS
# ==================================================

def test_normal_working_days():
    result = service.calculate_deadline(
        date(2026, 11, 23),
        3
    )

    assert result == date(2026, 11, 26)


def test_start_date_excluded():
    result = service.calculate_deadline(
        date(2026, 11, 23),
        1
    )

    assert result == date(2026, 11, 24)


def test_skip_weekend():
    result = service.calculate_deadline(
        date(2026, 11, 27),
        1
    )

    assert result == date(2026, 11, 30)


def test_skip_public_holiday():
    result = service.calculate_deadline(
        date(2026, 12, 24),
        1
    )

    assert result == date(2026, 12, 28)


def test_cross_year_boundary():
    result = service.calculate_deadline(
        date(2026, 12, 24),
        3
    )

    assert result == date(2027, 1, 4)


def test_start_on_weekend():
    result = service.calculate_deadline(
        date(2026, 12, 26),
        1
    )

    assert result == date(2026, 12, 28)


def test_extra_campus_closure(monkeypatch):
    monkeypatch.setattr(
        service,
        "EXTRA_NON_WORKING_DATES",
        frozenset({date(2026, 12, 28)})
    )

    result = service.calculate_deadline(
        date(2026, 12, 24),
        1
    )

    assert result == date(2026, 12, 29)


@pytest.mark.parametrize(
    "working_days",
    [0, -1, 366, True]
)
def test_invalid_working_days(working_days):
    with pytest.raises(ValueError):
        service.calculate_deadline(
            date(2026, 12, 24),
            working_days
        )


# ==================================================
# CLEARANCE PERIOD CREATION TESTS
# ==================================================

def test_admin_create_period(client):
    response = client.post(
        PERIOD_URL,
        json=sample_period(),
        headers=make_admin(client)
    )

    assert response.status_code == 201

    data = response.json()

    assert data["deadline"] == "2027-01-04"
    assert data["version"] == 1

    saved = find_period(data["period_id"])

    assert saved["version"] == 1


def test_student_cannot_create_period(client):
    response = client.post(
        PERIOD_URL,
        json=sample_period(),
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 403


def test_invalid_period_date(client):
    body = sample_period()
    body["start_date"] = "2026-02-30"

    response = client.post(
        PERIOD_URL,
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 422


def test_duplicate_period(client):
    headers = make_admin(client)

    first = client.post(
        PERIOD_URL,
        json=sample_period(),
        headers=headers
    )

    assert first.status_code == 201

    second = client.post(
        PERIOD_URL,
        json=sample_period(),
        headers=headers
    )

    assert second.status_code == 409


def test_overlapping_period(client):
    body = sample_period()

    # Existing test period:
    # November 24 to December 10.
    body["start_date"] = "2026-11-25"

    response = client.post(
        PERIOD_URL,
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 409


def test_holiday_failure_does_not_create_period(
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

    before = period_repository.list_periods()

    response = client.post(
        PERIOD_URL,
        json=sample_period(),
        headers=make_admin(client)
    )

    assert response.status_code == 503

    period = get_current_period(
        date(2026, 12, 25)
    )

    assert period["name"] == "Test Semester"

    assert period_repository.list_periods() == before


# ==================================================
# CURRENT CLEARANCE DEADLINE TESTS
# ==================================================

def test_get_current_deadline(client, monkeypatch):
    monkeypatch.setattr(
        deadline_router,
        "today_ph",
        lambda: date(2026, 11, 27)
    )

    response = client.get(
        CURRENT_DEADLINE_URL,
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 200

    data = response.json()

    assert data["deadline"] == "2026-12-10"
    assert data["days_remaining"] == 13
    assert data["is_open"] is True


def test_deadline_has_passed(client, monkeypatch):
    monkeypatch.setattr(
        deadline_router,
        "today_ph",
        lambda: date(2026, 12, 11)
    )

    response = client.get(
        CURRENT_DEADLINE_URL,
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 200
    assert response.json()["deadline_passed"] is True
    assert response.json()["is_open"] is False


def test_no_started_period(client, monkeypatch):
    monkeypatch.setattr(
        deadline_router,
        "today_ph",
        lambda: date(2026, 1, 1)
    )

    response = client.get(
        CURRENT_DEADLINE_URL,
        headers=login_headers(client, "student01")
    )

    assert response.status_code == 404


# ==================================================
# ADMIN PERIOD LISTING TESTS
# ==================================================

def test_admin_list_periods(client):
    response = client.get(
        PERIOD_URL,
        headers=make_admin(client)
    )

    assert response.status_code == 200

    periods = response.json()

    assert len(periods) == 1

    period = periods[0]

    assert period["period_id"] == 1
    assert period["name"] == "Test Semester"
    assert period["start_date"] == "2026-11-24"
    assert period["deadline"] == "2026-12-10"
    assert period["version"] == 1
    assert period["start_date_locked"] is True


# ==================================================
# CLEARANCE PERIOD UPDATE TESTS
# ==================================================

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
    assert updated["version"] == 2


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
    assert updated["version"] == 2

    # Based on the mocked holiday data.
    assert updated["deadline"] == "2026-12-15"

    saved = find_period(1)

    assert saved["deadline"] == "2026-12-15"
    assert saved["version"] == 2


def test_update_preserves_clearance_records(client):
    staff_headers = login_headers(
        client,
        "library01"
    )

    clearance_response = client.patch(
        "/api/v1/staff/clearance/2023-00104",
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
            ORDER BY record_id
        """, (1,)).fetchall()

    assert len(before) > 0

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 200
    assert response.json()["version"] == 2

    with get_db() as conn:
        after = conn.execute("""
            SELECT *
            FROM clearance_records
            WHERE period_id = ?
            ORDER BY record_id
        """, (1,)).fetchall()

    assert [dict(row) for row in before] == [
        dict(row) for row in after
    ]


def test_updated_deadline_visible_to_student(client):
    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 200

    student_response = client.get(
        CURRENT_DEADLINE_URL,
        headers=login_headers(
            client,
            "student01"
        )
    )

    assert student_response.status_code == 200

    data = student_response.json()

    assert data["period_id"] == 1
    assert data["deadline"] == "2026-12-15"
    assert data["days_remaining"] == 11
    assert data["is_open"] is True


def test_update_nonexistent_period(client):
    response = client.patch(
        f"{PERIOD_URL}/999999",
        json=existing_period_body(),
        headers=make_admin(client)
    )

    assert response.status_code == 404


def test_update_overlapping_period(client):
    create_period(
        name="Next Semester",
        start_date=date(2026, 12, 20),
        deadline=date(2027, 1, 5)
    )

    before = find_period(1)

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=25
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 409

    # Neither the deadline nor the version
    # should change after rejection.
    assert find_period(1) == before

    assert find_period(1)["deadline"] == (
        "2026-12-10"
    )

    assert find_period(1)["version"] == 1


def test_update_duplicate_period_name(client):
    create_period(
        name="Next Semester",
        start_date=date(2026, 12, 20),
        deadline=date(2027, 1, 5)
    )

    before = find_period(1)

    body = existing_period_body()
    body["name"] = "Next Semester"

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 409

    assert find_period(1) == before

    assert find_period(1)["name"] == (
        "Test Semester"
    )

    assert find_period(1)["version"] == 1


# ==================================================
# START DATE LOCKING TESTS
# ==================================================

def test_started_period_start_date_locked(client):
    before = find_period(1)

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

    assert find_period(1) == before

    assert find_period(1)["start_date"] == (
        "2026-11-24"
    )

    assert find_period(1)["version"] == 1


def test_update_future_period_start_date(client):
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
            "working_days": 3,
            "version": 1
        },
        headers=make_admin(client)
    )

    assert response.status_code == 200

    updated = response.json()

    assert updated["period_id"] == period_id
    assert updated["start_date"] == "2027-01-04"
    assert updated["deadline"] == "2027-01-07"
    assert updated["version"] == 2

    assert updated["start_date_locked"] is False


def test_future_start_change_requires_working_days(
    client
):
    period_id = create_period(
        name="Future Semester",
        start_date=date(2026, 12, 24),
        deadline=date(2027, 1, 4)
    )

    before = find_period(period_id)

    response = client.patch(
        f"{PERIOD_URL}/{period_id}",
        json={
            "name": "Future Semester",
            "start_date": "2026-12-23",
            "working_days": None,
            "version": 1
        },
        headers=make_admin(client)
    )

    assert response.status_code == 400

    assert find_period(period_id) == before

    assert find_period(period_id)["version"] == 1


# ==================================================
# AUTHENTICATION AND AUTHORIZATION TESTS
# ==================================================

def test_period_management_requires_authentication(
    client
):
    list_response = client.get(
        PERIOD_URL
    )

    update_response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body()
    )

    assert list_response.status_code == 401
    assert update_response.status_code == 401

    assert find_period(1)["version"] == 1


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

    before = find_period(1)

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

    assert find_period(1) == before


# ==================================================
# UPDATE REQUEST VALIDATION TESTS
# ==================================================

@pytest.mark.parametrize(
    "working_days",
    [0, -1, 366, True]
)
def test_update_invalid_working_days(
    client,
    working_days
):
    before = find_period(1)

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=working_days
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 422
    assert find_period(1) == before


@pytest.mark.parametrize(
    "version",
    [0, -1, "1", True, None]
)
def test_invalid_period_version(
    client,
    version
):
    before = find_period(1)

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            version=version
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 422

    assert find_period(1) == before
    assert find_period(1)["version"] == 1


def test_missing_period_version(client):
    body = existing_period_body()

    del body["version"]

    before = find_period(1)

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=body,
        headers=make_admin(client)
    )

    assert response.status_code == 422

    assert find_period(1) == before
    assert find_period(1)["version"] == 1


# ==================================================
# HOLIDAY API FAILURE TESTS
# ==================================================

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
    assert find_period(1)["version"] == 1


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

    updated = response.json()

    assert updated["name"] == "Renamed Semester"

    assert updated["deadline"] == (
        "2026-12-10"
    )

    assert updated["version"] == 2


# ==================================================
# OPTIMISTIC CONCURRENCY CONTROL TESTS
# ==================================================

def test_period_version_increments(client):
    headers = make_admin(client)

    first = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15,
            version=1
        ),
        headers=headers
    )

    assert first.status_code == 200
    assert first.json()["version"] == 2

    second = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=20,
            version=2
        ),
        headers=headers
    )

    assert second.status_code == 200
    assert second.json()["version"] == 3

    assert find_period(1)["version"] == 3


def test_stale_admin_update_is_rejected(client):
    admin_a = make_admin(client)

    create_user(
        username="secondadmin",
        password=PASSWORD,
        role="ADMIN"
    )

    admin_b = login_headers(
        client,
        "secondadmin"
    )

    # Both administrators load the same period.
    response_a = client.get(
        PERIOD_URL,
        headers=admin_a
    )

    response_b = client.get(
        PERIOD_URL,
        headers=admin_b
    )

    assert response_a.status_code == 200
    assert response_b.status_code == 200

    version_a = response_a.json()[0]["version"]
    version_b = response_b.json()[0]["version"]

    assert version_a == version_b == 1

    # Admin A submits the first update.
    first = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15,
            version=version_a
        ),
        headers=admin_a
    )

    assert first.status_code == 200
    assert first.json()["version"] == 2

    saved_period = find_period(1)

    # Admin B submits the outdated form.
    second = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=20,
            version=version_b
        ),
        headers=admin_b
    )

    assert second.status_code == 409

    assert (
        second.json()["detail"]["code"]
        == "STALE_PERIOD_VERSION"
    )

    # Admin A's successful update must survive.
    assert find_period(1) == saved_period
    assert find_period(1)["version"] == 2

    # Admin B refreshes the period.
    refreshed = client.get(
        PERIOD_URL,
        headers=admin_b
    )

    assert refreshed.status_code == 200

    new_version = refreshed.json()[0]["version"]

    assert new_version == 2

    # Admin B intentionally resubmits using
    # the newly loaded version.
    third = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=20,
            version=new_version
        ),
        headers=admin_b
    )

    assert third.status_code == 200
    assert third.json()["version"] == 3

    assert find_period(1)["version"] == 3


def test_concurrent_change_during_calculation(
    client,
    monkeypatch
):
    original_calculate = (
        admin_router.calculate_deadline
    )

    def calculate_with_concurrent_update(
        start_date,
        working_days
    ):
        deadline = original_calculate(
            start_date,
            working_days
        )

        # Simulate another committed update
        # after the first version check.
        period_repository.update_period(
            period_id=1,
            name="Concurrent Admin Update",
            start_date=date(2026, 11, 24),
            deadline=date(2026, 12, 18),
            expected_version=1
        )

        return deadline

    monkeypatch.setattr(
        admin_router,
        "calculate_deadline",
        calculate_with_concurrent_update
    )

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15,
            version=1
        ),
        headers=make_admin(client)
    )

    assert response.status_code == 409

    assert (
        response.json()["detail"]["code"]
        == "STALE_PERIOD_VERSION"
    )

    saved = find_period(1)

    assert saved["version"] == 2

    assert saved["name"] == (
        "Concurrent Admin Update"
    )

    assert saved["deadline"] == (
        "2026-12-18"
    )


def test_stale_version_skips_holiday_calculation(
    client,
    monkeypatch
):
    headers = make_admin(client)

    first = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            version=1
        ),
        headers=headers
    )

    assert first.status_code == 200

    before = find_period(1)

    def unexpected_calculation(*args, **kwargs):
        pytest.fail(
            "Stale requests must not calculate deadlines."
        )

    monkeypatch.setattr(
        admin_router,
        "calculate_deadline",
        unexpected_calculation
    )

    response = client.patch(
        f"{PERIOD_URL}/1",
        json=existing_period_body(
            working_days=15,
            version=1
        ),
        headers=headers
    )

    assert response.status_code == 409

    assert (
        response.json()["detail"]["code"]
        == "STALE_PERIOD_VERSION"
    )

    assert find_period(1) == before
    assert find_period(1)["version"] == 2
