import asyncio

from incidents import (
    create_incident_from_result,
    list_tickets,
    update_ticket_status,
)
from models import Service, TicketStatus
from monitor import check_all_services
from services import list_services, register_service


def register_service_cli() -> None:
    service_id = read_integer("Enter service ID: ")

    if service_id is None:
        return

    name = input("Enter name: ").strip()
    url = input("Enter URL: ").strip()

    service = Service(id=service_id, name=name, url=url)

    try:
        register_service(service)
        print("Service registered successfully.")
    except ValueError as error:
        print(error)

    try:
        service = Service(id=service_id, name=name, url=url)
        register_service(service)
        print("Service registered successfully.")
    except ValueError as error:
        print(error)


async def run_health_checks() -> None:
    print("Starting health checks run...")
    items = list_services()
    if not items:
        print("No items found")
        return

    results = await check_all_services(items)

    for service, result in zip(items, results):
        print(f"{service.name} - {result.status_code} - {result.health.value}")
        resulting_ticket = create_incident_from_result(service, result)
        if resulting_ticket is not None:
            print(f"{resulting_ticket.id} - {resulting_ticket.title}")

    print("Health checks completed.")


def display_services() -> None:
    services = list_services()
    if not services:
        print("No services registered")
        return

    for service in services:
        print(f"{service.id} - {service.name} - {service.url}")


def display_incidents() -> None:
    tickets = list_tickets()
    if not tickets:
        print("No incident tickets")
        return

    for ticket in tickets:
        print(
            f"{ticket.id} - {ticket.service_id} - {ticket.title} - "
            f"{ticket.priority.value} - {ticket.status.value}"
        )


def update_incident_cli() -> None:
    ticket_id = read_integer("Enter ticket ID: ")

    if ticket_id is None:
        return

    print("Available statuses: open, in_progress, resolved")
    new_status = input("Enter new status: ").strip().lower()

    try:
        ticket_status = TicketStatus(new_status)
    except ValueError:
        print("Invalid status.")
        return

    try:
        update_ticket_status(ticket_id, ticket_status)
        print("Ticket status successfully updated.")
    except ValueError as error:
        print(error)


def read_integer(prompt: str) -> int | None:
    try:
        return int(input(prompt))
    except ValueError:
        print("ID must be an integer.")
        return None


def main() -> None:
    while True:
        print("""
        === WatchDesk ===

        1. Register a service
        2. List registered services
        3. Run health checks
        4. List incident tickets
        5. Update incident status
        6. Exit
        """)

        choice = input("Enter choice: ")
        if choice == "6":
            print("Goodbye")
            break
        elif choice == "1":
            register_service_cli()
        elif choice == "2":
            display_services()
        elif choice == "3":
            asyncio.run(run_health_checks())
        elif choice == "4":
            display_incidents()
        elif choice == "5":
            update_incident_cli()
        else:
            print("Invalid option")


if __name__ == "__main__":
    main()
