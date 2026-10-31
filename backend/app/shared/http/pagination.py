"""Slack-style cursor pagination fields. Used by `.list` methods from S4 onward."""

from pydantic import BaseModel, Field

from app.shared.http.rpc import RpcRequest


class PagedRequest(RpcRequest):
    cursor: str = ""
    limit: int = Field(default=25, ge=1, le=100)


class ResponseMetadata(BaseModel):
    next_cursor: str = ""
