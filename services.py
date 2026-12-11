from urllib.parse import urlsplit

from models import Service
from storage import load_services, save_services


def register_service(new_service: Service) -> None:
    validate_service(new_service)
    services = load_services()

    for service in services:
        if service.id == new_service.id:
            raise ValueError("Service ID already exists")

    services.append(new_service)
    save_services(services)


def get_service_by_id(service_id: int) -> Service | None:
    services = load_services()

    for service in services:
        if service.id == service_id:
            return service

    return None


def list_services() -> list[Service]:
    services = load_services()

    return services


def validate_service(service: Service) -> None:
    if service.id <= 0:
        raise ValueError("Service ID must be positive")

    if not service.name.strip():
        raise ValueError("Service name cannot be empty")

    if any(c.isspace() for c in service.url):
        raise ValueError("Invalid service URL")

    parsed = urlsplit(service.url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Invalid service URL")
