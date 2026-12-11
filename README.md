# WatchDesk

An asynchronous service monitoring and incident management CLI built
with Python.

WatchDesk monitors HTTP services, detects failures, automatically creates
incident tickets, and maintains incident history using local JSON storage.

## Features

- Register and manage HTTP services.
- Perform concurrent health checks using asyncio and HTTPX.
- Classify services as healthy, unhealthy, or unreachable.
- Automatically create incidents based on monitoring results.
- Prevent duplicate active incidents.
- Manage incident status and preserve incident history.
- Validate service registration inputs.
- Persist application data using JSON.

## Technology Stack

- Python 3.13
- HTTPX
- asyncio
- Dataclasses and Enums
- pytest
- mypy
- Ruff
- setuptools

## Installation

Clone the repository:

```bash
git clone https://github.com/azahrann/watchdesk.git
cd watchdesk
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install the project:

```bash
python -m pip install -e .
```

For development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Usage

Launch WatchDesk:

```bash
watchdesk
```

The following options are available:

```text
=== WatchDesk ===

1. Register a service
2. List registered services
3. Run health checks
4. List incident tickets
5. Update incident status
6. Exit
```

## Example Workflow

1. Register a service using its ID, name, and URL.
2. Run health checks.
3. WatchDesk automatically creates incidents for failing services.
4. Review incident tickets.
5. Update incidents as they are investigated and resolved.

## Health Classification

| Result | Health Status | Incident Priority |
|---|---|---|
| HTTP 2xx | Healthy | No incident |
| Other HTTP response | Unhealthy | Medium |
| Connection error or timeout | Unreachable | High |

An incident is not created if the affected service already has an
active incident.

If an incident has been resolved and the service fails again,
a new incident is created.

## Project Architecture

| Module | Responsibility |
|---|---|
| models.py | Data models and Enums |
| storage.py | JSON persistence |
| services.py | Service registration, validation, and retrieval |
| monitor.py | Asynchronous HTTP health checks |
| incidents.py | Incident management and automatic incident creation |
| main.py | Command-line interface |
| test_watchdesk.py | Automated test suite |

## Testing and Code Quality

Run automated tests:

```bash
python -m pytest -q
```

Run strict static type checking:

```bash
python -m mypy
```

Run linting:

```bash
python -m ruff check .
```

Check formatting:

```bash
python -m ruff format --check .
```

Current verification:

- 39 passing automated tests.
- Strict mypy checking across six application modules.
- Zero Ruff lint violations.

Tests use isolated temporary directories and mocked HTTP requests,
avoiding modifications to real application data and dependence on
external network services.

## Current Limitations

- Local JSON storage rather than a relational database.
- Manual initiation of health checks.
- Command-line interface only.
- Basic URL validation.
- No distributed or multi-user support.

## Potential Future Improvements

- PostgreSQL persistence.
- REST API using FastAPI.
- Scheduled background monitoring.
- Incident notifications.
- Monitoring dashboard.
- Docker deployment.