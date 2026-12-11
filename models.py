from dataclasses import dataclass
from enum import Enum


@dataclass
class Service:
    id: int
    name: str
    url: str


class TicketPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TicketStatus(Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


@dataclass
class IncidentTicket:
    id: int
    service_id: int
    title: str
    description: str
    priority: TicketPriority
    status: TicketStatus


class HealthStatus(Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    UNREACHABLE = "unreachable"


@dataclass
class HealthCheckResult:
    service_id: int
    status_code: int | None
    health: HealthStatus
