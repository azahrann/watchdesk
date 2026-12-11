import json
from dataclasses import asdict

from models import IncidentTicket, Service, TicketPriority, TicketStatus


def save_services(services: list[Service]) -> None:
    data = [asdict(service) for service in services]
    with open("services.json", "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def load_services() -> list[Service]:
    try:
        with open("services.json", "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return []

    results = []

    for item in data:
        service = Service(item["id"], item["name"], item["url"])
        results.append(service)

    return results


def save_tickets(tickets: list[IncidentTicket]) -> None:
    data = []
    for ticket in tickets:
        ticket_dict = asdict(ticket)
        ticket_dict["priority"] = ticket.priority.value
        ticket_dict["status"] = ticket.status.value
        data.append(ticket_dict)

    with open("incidents.json", "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def load_tickets() -> list[IncidentTicket]:
    try:
        with open("incidents.json", "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return []

    results = []

    for item in data:
        ticket = IncidentTicket(
            id=item["id"],
            service_id=item["service_id"],
            title=item["title"],
            description=item["description"],
            priority=TicketPriority(item["priority"]),
            status=TicketStatus(item["status"]),
        )
        results.append(ticket)

    return results
