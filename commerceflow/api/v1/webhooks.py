"""Where outside systems send their events."""

from typing import Annotated, Any

from fastapi import APIRouter, Query, Request
from fastapi.responses import PlainTextResponse
from starlette.concurrency import run_in_threadpool

from commerceflow.api.envelope import Envelope, wrap
from commerceflow.connectors.meta import answer_challenge
from commerceflow.connectors.registry import get_connector
from commerceflow.core.config import get_settings
from commerceflow.core.errors import DomainError
from commerceflow.domains.events.intake import receive_webhook

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


async def _read_limited_body(request: Request) -> bytes:
    """Read the body, stopping as soon as it passes the size limit."""
    limit = get_settings().max_upload_bytes
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise DomainError("body_too_large", "The webhook body is too large.")
    return bytes(body)


@router.post("/{provider}", response_model=Envelope[dict[str, bool]])
async def accept_webhook(provider: str, request: Request) -> dict[str, Any]:
    """Store a signed event and answer at once; processing happens separately."""
    connector = get_connector(provider)
    body = await _read_limited_body(request)
    if not connector.is_ping(body):
        await run_in_threadpool(receive_webhook, connector, request.headers, body)
    return wrap({"received": True})


@router.get("/meta", response_class=PlainTextResponse)
def confirm_meta_webhook(
    mode: Annotated[str, Query(alias="hub.mode")],
    token: Annotated[str, Query(alias="hub.verify_token")],
    challenge: Annotated[str, Query(alias="hub.challenge")],
) -> str:
    """Answer the test that Meta runs when the webhook is set up."""
    return answer_challenge(mode, token, challenge)
