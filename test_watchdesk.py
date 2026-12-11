import asyncio
from dataclasses import replace
from unittest.mock import AsyncMock

import httpx
import pytest

from incidents import (
    create_incident_from_result,
    create_ticket,
    generate_ticket_id,
    get_ticket_by_id,
    has_active_incident,
    list_tickets,
    update_ticket_status,
)
from models import (
    HealthCheckResult,
    HealthStatus,
    IncidentTicket,
    Service,
    TicketPriority,
    TicketStatus,
)
from monitor import check_all_services, check_service
from services import get_service_by_id, list_services, register_service
from storage import load_services, load_tickets, save_services, save_tickets

# ==================== FIXTURES ====================


@pytest.fixture(autouse=True)
def isolate_storage(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def sample_service():
    return Service(
        id=1,
        name="Test API",
        url="https://example.com",
    )


@pytest.fixture
def second_service():
    return Service(
        id=2,
        name="Another API",
        url="https://example.com/blog",
    )


@pytest.fixture
def existing_service(sample_service):
    register_service(sample_service)
    return sample_service


@pytest.fixture
def sample_ticket():
    return IncidentTicket(
        id=1,
        service_id=1,
        title="API Failure",
        description="HTTP request failed",
        priority=TicketPriority.HIGH,
        status=TicketStatus.OPEN,
    )


@pytest.fixture
def second_ticket(sample_ticket):
    return replace(
        sample_ticket,
        id=2,
        service_id=2,
        title="Connection Failure",
        description="Previously resolved incident",
        priority=TicketPriority.MEDIUM,
        status=TicketStatus.RESOLVED,
    )


@pytest.fixture
def existing_ticket(existing_service, sample_ticket):
    create_ticket(sample_ticket)
    return sample_ticket


@pytest.fixture
def healthy_result():
    return HealthCheckResult(1, 200, HealthStatus.HEALTHY)


@pytest.fixture
def unhealthy_result():
    return HealthCheckResult(1, 503, HealthStatus.UNHEALTHY)


@pytest.fixture
def unreachable_result():
    return HealthCheckResult(1, None, HealthStatus.UNREACHABLE)


# ==================== STORAGE TESTS ====================


def test_load_missing_services():
    assert load_services() == []


def test_service_round_trip(sample_service, second_service):
    services = [sample_service, second_service]
    save_services(services)

    assert load_services() == services


def test_load_missing_tickets():
    assert load_tickets() == []


def test_ticket_round_trip(sample_ticket, second_ticket):
    tickets = [sample_ticket, second_ticket]
    save_tickets(tickets)

    assert load_tickets() == tickets


# ==================== SERVICE MANAGEMENT TESTS ====================


def test_register_service(sample_service):
    register_service(sample_service)

    assert list_services() == [sample_service]


def test_duplicate_service(existing_service):
    with pytest.raises(ValueError, match="Service ID already exists"):
        register_service(existing_service)

    assert list_services() == [existing_service]


def test_get_existing_service(existing_service, second_service):
    register_service(second_service)

    assert get_service_by_id(2) == second_service


def test_get_missing_service(existing_service):
    assert get_service_by_id(2) is None


# ==================== INCIDENT MANAGEMENT TESTS ====================


def test_create_ticket(existing_service, sample_ticket):
    create_ticket(sample_ticket)

    assert list_tickets() == [sample_ticket]


def test_duplicate_ticket(existing_ticket):
    with pytest.raises(ValueError, match="ID already exists"):
        create_ticket(existing_ticket)

    assert list_tickets() == [existing_ticket]


def test_ticket_missing_service(sample_ticket):
    ticket = replace(sample_ticket, service_id=999)

    with pytest.raises(ValueError, match="Service doesn't exist"):
        create_ticket(ticket)

    assert list_tickets() == []


def test_get_existing_ticket(existing_ticket):
    assert get_ticket_by_id(1) == existing_ticket


def test_get_missing_ticket(existing_ticket):
    assert get_ticket_by_id(999) is None


def test_update_ticket_status(existing_ticket):
    update_ticket_status(1, TicketStatus.IN_PROGRESS)
    updated_ticket = get_ticket_by_id(1)

    assert updated_ticket is not None
    assert updated_ticket.status == TicketStatus.IN_PROGRESS

    update_ticket_status(1, TicketStatus.RESOLVED)
    resolved_ticket = get_ticket_by_id(1)

    assert resolved_ticket is not None
    assert resolved_ticket.status == TicketStatus.RESOLVED


def test_update_missing_ticket(existing_ticket):
    with pytest.raises(ValueError):
        update_ticket_status(999, TicketStatus.RESOLVED)

    assert list_tickets() == [existing_ticket]


# ==================== AUTOMATIC INCIDENT TESTS ====================


def test_healthy_no_incident(existing_service, healthy_result):
    ticket = create_incident_from_result(existing_service, healthy_result)

    assert ticket is None
    assert list_tickets() == []
    assert not has_active_incident(existing_service.id)


def test_unhealthy_incident(existing_service, unhealthy_result):
    ticket = create_incident_from_result(existing_service, unhealthy_result)

    assert ticket is not None
    assert ticket.id == 1
    assert ticket.service_id == existing_service.id
    assert ticket.priority == TicketPriority.MEDIUM
    assert ticket.status == TicketStatus.OPEN
    assert ticket.description == "HTTP status code: 503"
    assert list_tickets() == [ticket]
    assert has_active_incident(existing_service.id)


def test_unreachable_incident(existing_service, unreachable_result):
    ticket = create_incident_from_result(existing_service, unreachable_result)

    assert ticket is not None
    assert ticket.id == 1
    assert ticket.service_id == existing_service.id
    assert ticket.priority == TicketPriority.HIGH
    assert ticket.status == TicketStatus.OPEN
    assert ticket.description == "HTTP request failed"
    assert list_tickets() == [ticket]
    assert has_active_incident(existing_service.id)


def test_prevent_duplicate_incident(
    existing_service, existing_ticket, unhealthy_result
):
    ticket = create_incident_from_result(existing_service, unhealthy_result)

    assert ticket is None
    assert list_tickets() == [existing_ticket]

    update_ticket_status(existing_ticket.id, TicketStatus.IN_PROGRESS)

    ticket = create_incident_from_result(existing_service, unhealthy_result)
    expected_ticket = replace(existing_ticket, status=TicketStatus.IN_PROGRESS)

    assert ticket is None
    assert list_tickets() == [expected_ticket]
    assert has_active_incident(existing_service.id)


def test_new_incident_after_resolution(
    existing_service, existing_ticket, unhealthy_result
):
    update_ticket_status(existing_ticket.id, TicketStatus.RESOLVED)

    assert not has_active_incident(existing_service.id)

    ticket = create_incident_from_result(existing_service, unhealthy_result)
    resolved_ticket = replace(existing_ticket, status=TicketStatus.RESOLVED)

    assert ticket is not None
    assert ticket.id == 2
    assert ticket.service_id == existing_service.id
    assert ticket.priority == TicketPriority.MEDIUM
    assert ticket.status == TicketStatus.OPEN
    assert list_tickets() == [resolved_ticket, ticket]
    assert has_active_incident(existing_service.id)


def test_generate_ticket_id_empty():
    assert generate_ticket_id() == 1


def test_generate_ticket_id_existing(existing_ticket):
    assert generate_ticket_id() == 2


# ==================== HEALTH MONITORING TESTS ====================


def test_healthy_service(sample_service):
    client = AsyncMock()
    client.get.return_value = httpx.Response(200)

    result = asyncio.run(check_service(client, sample_service))

    assert result.service_id == sample_service.id
    assert result.status_code == 200
    assert result.health == HealthStatus.HEALTHY
    client.get.assert_awaited_once_with(sample_service.url)


def test_unhealthy_service(sample_service):
    client = AsyncMock()
    client.get.return_value = httpx.Response(503)

    result = asyncio.run(check_service(client, sample_service))

    assert result.service_id == sample_service.id
    assert result.status_code == 503
    assert result.health == HealthStatus.UNHEALTHY
    client.get.assert_awaited_once_with(sample_service.url)


def test_unreachable_service(sample_service):
    client = AsyncMock()
    client.get.side_effect = httpx.ConnectError("Connection failed")

    result = asyncio.run(check_service(client, sample_service))

    assert result.service_id == sample_service.id
    assert result.status_code is None
    assert result.health == HealthStatus.UNREACHABLE
    client.get.assert_awaited_once_with(sample_service.url)


def test_timeout_service(sample_service):
    client = AsyncMock()
    client.get.side_effect = httpx.ReadTimeout("Request timed out")

    result = asyncio.run(check_service(client, sample_service))

    assert result.service_id == sample_service.id
    assert result.status_code is None
    assert result.health == HealthStatus.UNREACHABLE
    client.get.assert_awaited_once_with(sample_service.url)


def test_check_all_services(sample_service, second_service, monkeypatch):
    services = [sample_service, second_service]

    expected_results = [
        HealthCheckResult(1, 200, HealthStatus.HEALTHY),
        HealthCheckResult(2, 503, HealthStatus.UNHEALTHY),
    ]

    mock_check = AsyncMock(side_effect=expected_results)
    monkeypatch.setattr("monitor.check_service", mock_check)

    results = asyncio.run(check_all_services(services))

    assert results == expected_results
    assert mock_check.await_count == 2
    assert mock_check.await_args_list[0].args[1] == sample_service
    assert mock_check.await_args_list[1].args[1] == second_service


def test_check_all_services_empty(monkeypatch):
    mock_check = AsyncMock()
    monkeypatch.setattr("monitor.check_service", mock_check)

    results = asyncio.run(check_all_services([]))

    assert results == []
    mock_check.assert_not_awaited()


def test_not_found_service(sample_service):
    client = AsyncMock()

    client.get.return_value = httpx.Response(404)

    result = asyncio.run(check_service(client, sample_service))

    assert result.service_id == sample_service.id
    assert result.status_code == 404
    assert result.health == HealthStatus.UNHEALTHY

    client.get.assert_awaited_once_with(sample_service.url)


@pytest.mark.parametrize(
    "changes, expected_error",
    [
        ({"id": 0}, "Service ID must be positive"),
        ({"id": -1}, "Service ID must be positive"),
        ({"name": ""}, "Service name cannot be empty"),
        ({"name": "   "}, "Service name cannot be empty"),
        ({"url": "ssdasd"}, "Invalid service URL"),
        ({"url": "ftp://example.com"}, "Invalid service URL"),
        ({"url": "https://"}, "Invalid service URL"),
        ({"url": "https://exam ple.com"}, "Invalid service URL"),
        ({"url": " https://example.com"}, "Invalid service URL"),
        ({"url": "https://example.com "}, "Invalid service URL"),
    ],
)
def test_invalid_service(sample_service, changes, expected_error):
    invalid_service = replace(sample_service, **changes)

    with pytest.raises(ValueError, match=expected_error):
        register_service(invalid_service)

    assert list_services() == []
