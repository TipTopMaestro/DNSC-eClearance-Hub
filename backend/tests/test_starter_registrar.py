
import json

from pathlib import Path

import httpx
import pytest

import app.integrations.registrar_client as integration
import app.services.registrar_service as service

from app.mappers.registrar_mapper import (
    map_registrar_record
)

from app.repositories.students import (
    find_student
)

from app.repositories.users import create_user


STARTER_DIR = (
    Path(__file__).resolve().parents[1]
    / "mock_sources"
    / "starter_kit"
)


@pytest.fixture
def official_students():
    with (
        STARTER_DIR / "registrar_students.json"
    ).open(encoding="utf-8") as file:
        return json.load(file)["students"]


def test_map_all_official_students(
    official_students
):
    mapped = [
        map_registrar_record(source)
        for source in official_students
    ]

    assert len(mapped) == 40

    assert len({
        student.student_id
        for student in mapped
    }) == 40

    assert {
        student.program
        for student in mapped
    } == {
        "BSIT",
        "BSIS",
        "BSA",
        "BSCRIM",
        "BSED-MATH"
    }

    assert sum(
        student.enrollment_status == "LOA"
        for student in mapped
    ) == 1

    assert sum(
        student.enrollment_status == "ENROLLED"
        for student in mapped
    ) == 39


def test_official_id_requires_five_digits(
    official_students
):
    source = official_students[0].copy()

    source["student_id"] = "2026-1234"

    with pytest.raises(
        ValueError,
        match="Invalid student ID"
    ):
        map_registrar_record(source)


def test_official_loa_mapping(
    official_students
):
    source = next(
        student
        for student in official_students
        if student["status"] == "LOA"
    )

    mapped = map_registrar_record(source)

    assert mapped.student_id == "2025-81367"
    assert mapped.enrollment_status == "LOA"


def test_official_registrar_sync(
    client,
    monkeypatch,
    official_students
):
    monkeypatch.setattr(
        service,
        "fetch_registrar_students",
        lambda: official_students
    )

    create_user(
        username="starteradmin",
        password="TestPassword123!",
        role="ADMIN"
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "username": "starteradmin",
            "password": "TestPassword123!"
        }
    )

    assert login.status_code == 200

    headers = {
        "Authorization": (
            "Bearer "
            + login.json()["access_token"]
        )
    }

    response = client.post(
        "/api/v1/admin/sync/registrar",
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    assert result["received"] == 40
    assert result["accepted"] == 40
    assert result["rejected"] == 0

    student = find_student("2025-81367")

    assert student is not None
    assert student["enrollment_status"] == "LOA"

    # A repeated synchronization must update
    # existing students without creating duplicates.
    second = client.post(
        "/api/v1/admin/sync/registrar",
        headers=headers
    )

    assert second.status_code == 200
    assert second.json()["accepted"] == 40

    assert find_student("2025-81367") == student


def test_registrar_api_key_and_pagination(
    monkeypatch,
    official_students
):
    real_client = httpx.Client

    requests = []

    def handler(request):
        assert request.headers["X-API-Key"] == (
            "test-registrar-key"
        )

        assert request.url.path == (
            "/api/v1/students"
        )

        page = int(request.url.params["page"])
        size = int(request.url.params["size"])

        requests.append(page)

        start = (page - 1) * size

        return httpx.Response(
            200,
            json={
                "page": page,
                "size": size,
                "total": len(official_students),
                "has_next": (
                    start + size < len(official_students)
                ),
                "data": official_students[
                    start:start + size
                ]
            }
        )

    def make_client(**kwargs):
        return real_client(
            transport=httpx.MockTransport(handler),
            **kwargs
        )

    monkeypatch.setattr(
        integration.httpx,
        "Client",
        make_client
    )

    monkeypatch.setattr(
        integration,
        "REGISTRAR_API_URL",
        "http://registrar.test/api/v1"
    )

    monkeypatch.setattr(
        integration,
        "REGISTRAR_API_KEY",
        "test-registrar-key"
    )

    monkeypatch.setattr(
        integration,
        "REGISTRAR_PAGE_SIZE",
        10
    )

    result = integration.fetch_registrar_students()

    assert len(result) == 40
    assert requests == [1, 2, 3, 4]


def test_registrar_retries_503(
    monkeypatch
):
    attempts = []
    delays = []

    def handler(request):
        attempts.append(1)

        if len(attempts) == 1:
            return httpx.Response(
                503,
                headers={"Retry-After": "2"}
            )

        return httpx.Response(
            200,
            json={
                "page": 1,
                "size": 10,
                "total": 0,
                "has_next": False,
                "data": []
            }
        )

    monkeypatch.setattr(
        integration.time,
        "sleep",
        lambda seconds: delays.append(seconds)
    )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="http://registrar.test/api/v1/"
    ) as http_client:
        result = integration.fetch_students(
            http_client,
            page_size=10
        )

    assert result == []
    assert len(attempts) == 2
    assert delays == [2]


def test_invalid_has_next():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "page": 1,
                "size": 10,
                "total": 0,
                "has_next": True,
                "data": []
            }
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="http://registrar.test/api/v1/"
    ) as http_client:
        with pytest.raises(
            integration.RegistrarAPIError
        ):
            integration.fetch_students(
                http_client,
                page_size=10
            )


def test_missing_registrar_api_key(
    monkeypatch
):
    monkeypatch.setattr(
        integration,
        "REGISTRAR_API_KEY",
        ""
    )

    with pytest.raises(
        integration.RegistrarAPIError
    ) as error:
        integration.fetch_registrar_students()

    assert error.value.status_code == 503


@pytest.mark.parametrize(
    "size",
    [0, 21, True]
)
def test_invalid_official_page_size(size):
    with httpx.Client(
        base_url="http://registrar.test"
    ) as http_client:
        with pytest.raises(ValueError):
            integration.fetch_students(
                http_client,
                page_size=size
            )
