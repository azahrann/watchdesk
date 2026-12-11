from models import (
    HealthCheckResult,
    HealthStatus,
    IncidentTicket,
    Service,
    TicketPriority,
    TicketStatus,
)
from services import get_service_by_id
from storage import load_tickets, save_tickets


def create_ticket(new_ticket: IncidentTicket) -> None:
    tickets = load_tickets()
    for ticket in tickets:
        if ticket.id == new_ticket.id:
            raise ValueError("ID already exists")

    if get_service_by_id(new_ticket.service_id) is None:
        raise ValueError("Service doesn't exist")

    tickets.append(new_ticket)
    save_tickets(tickets)


def get_ticket_by_id(ticket_id: int) -> IncidentTicket | None:
    tickets = load_tickets()

    for ticket in tickets:
        if ticket.id == ticket_id:
            return ticket

    return None


def list_tickets() -> list[IncidentTicket]:
    tickets = load_tickets()

    return tickets


def update_ticket_status(ticket_id: int, new_status: TicketStatus) -> None:
    tickets = load_tickets()

    for ticket in tickets:
        if ticket.id == ticket_id:
            ticket.status = new_status
            save_tickets(tickets)
            return

    raise ValueError("Ticket does not exist")


def has_active_incident(service_id: int) -> bool:
    tickets = list_tickets()

    for ticket in tickets:
        if ticket.service_id == service_id and ticket.status in [
            TicketStatus.OPEN,
            TicketStatus.IN_PROGRESS,
        ]:
            return True

    return False


def generate_ticket_id() -> int:
    tickets = list_tickets()

    if not tickets:
        return 1

    ids = [ticket.id for ticket in tickets]
    highest = max(ids)

    return highest + 1


def create_incident_from_result(
    service: Service, result: HealthCheckResult
) -> IncidentTicket | None:

    if result.health == HealthStatus.HEALTHY:
        return None

    if has_active_incident(service.id):
        return None

    if result.health == HealthStatus.UNHEALTHY:
        priority = TicketPriority.MEDIUM
        description = f"HTTP status code: {result.status_code}"
    else:
        priority = TicketPriority.HIGH
        description = "HTTP request failed"

    ticket = IncidentTicket(
        id=generate_ticket_id(),
        service_id=service.id,
        title=f"{service.name} - {result.health.value}",
        description=description,
        priority=priority,
        status=TicketStatus.OPEN,
    )
    create_ticket(ticket)
    return ticket
