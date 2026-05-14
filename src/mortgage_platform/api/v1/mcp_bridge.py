from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from mortgage_platform.mcp.invoke import TOOL_HANDLERS, invoke_tool

router = APIRouter(prefix="/mcp", tags=["MCP Bridge"])


class InvokeBody(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)


@router.post("/tools/{tool_name}/invoke")
async def invoke_mcp_tool(tool_name: str, body: InvokeBody) -> dict[str, Any]:
    if tool_name not in TOOL_HANDLERS:
        raise HTTPException(status_code=404, detail="unknown_tool")
    return await invoke_tool(tool_name, body.arguments)
