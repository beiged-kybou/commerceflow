"""Version 1 of the API, one module per resource."""

from fastapi import APIRouter

from commerceflow.api.v1 import (
    activations,
    auth,
    conversations,
    customers,
    events,
    imports,
    leads,
    orders,
    products,
    reports,
    tasks,
    webhooks,
)

router = APIRouter(prefix="/api/v1")
for module in (
    auth,
    customers,
    products,
    orders,
    conversations,
    leads,
    activations,
    tasks,
    imports,
    webhooks,
    events,
    reports,
):
    router.include_router(module.router)
