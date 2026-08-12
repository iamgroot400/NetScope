"""Route modules, aggregated into a single API router."""

from fastapi import APIRouter

from app.api.routes import graph, hosts, meta, scans, services, statistics

api_router = APIRouter()
api_router.include_router(meta.router)
api_router.include_router(scans.router)
api_router.include_router(hosts.router)
api_router.include_router(services.router)
api_router.include_router(statistics.router)
api_router.include_router(graph.router)

__all__ = ["api_router"]
