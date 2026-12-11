import asyncio

import httpx

from models import HealthCheckResult, HealthStatus, Service


async def check_service(
    client: httpx.AsyncClient, service: Service
) -> HealthCheckResult:
    try:
        response = await client.get(service.url)
        status_code = response.status_code
        if 200 <= status_code <= 299:
            health = HealthStatus.HEALTHY
        else:
            health = HealthStatus.UNHEALTHY
    except httpx.RequestError:
        return HealthCheckResult(
            service_id=service.id,
            status_code=None,
            health=HealthStatus.UNREACHABLE,
        )

    return HealthCheckResult(
        service_id=service.id, status_code=status_code, health=health
    )


async def check_all_services(
    services: list[Service],
) -> list[HealthCheckResult]:
    async with httpx.AsyncClient(timeout=5.0) as client:
        tasks = [check_service(client, service) for service in services]
        results = await asyncio.gather(*tasks)
        return results
