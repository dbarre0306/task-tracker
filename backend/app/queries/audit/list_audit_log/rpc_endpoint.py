from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.queries.audit.list_audit_log import handler
from app.queries.audit.list_audit_log.schemas import (
    AuditEntryOut,
    AuditListRequest,
    AuditListResponse,
)
from app.queries.audit.list_audit_log.unit_of_work import ListAuditLogUnitOfWork, get_uow
from app.shared.actor import Actor
from app.shared.http.auth import current_actor
from app.shared.http.pagination import ResponseMetadata
from app.shared.http.rpc import rpc_get

router = APIRouter()


@rpc_get(router, "audit.list", response_model=AuditListResponse)
async def audit_list(
    params: Annotated[AuditListRequest, Query()],
    uow: ListAuditLogUnitOfWork = Depends(get_uow),
    actor: Actor = Depends(current_actor),
) -> AuditListResponse:
    cmd = handler.ListAuditLog(
        params.team_id, params.entity_type, params.actor_id, params.cursor, params.limit
    )
    page = await handler.handle(cmd, actor, uow)
    return AuditListResponse(
        entries=[AuditEntryOut.model_validate(e, from_attributes=True) for e in page.entries],
        response_metadata=ResponseMetadata(next_cursor=page.next_cursor),
    )
