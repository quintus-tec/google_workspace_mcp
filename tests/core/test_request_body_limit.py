"""The MCP endpoint takes inline uploads up to an explicit, bounded request size."""

import base64
import json

import httpx
import pytest

from core import server as core_server
from gmail.gmail_tools import MAX_EMAIL_ATTACHMENT_BYTES


async def _post_upload(content: str) -> tuple[httpx.Response, list[int]]:
    """Call a tool carrying `content` through the real HTTP app."""
    received: list[int] = []
    server = core_server.SecureFastMCP("body-limit-test")

    @server.tool
    def upload(base64_content: str) -> str:
        received.append(len(base64_content))
        return "stored"

    app = server.http_app(path="/mcp", stateless_http=True, json_response=True)
    call = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "upload", "arguments": {"base64_content": content}},
    }
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            response = await client.post(
                "/mcp",
                content=json.dumps(call),
                headers={
                    "content-type": "application/json",
                    "accept": "application/json, text/event-stream",
                },
            )
    return response, received


@pytest.mark.asyncio
async def test_largest_gmail_attachment_reaches_the_tool():
    content = base64.b64encode(bytes(MAX_EMAIL_ATTACHMENT_BYTES)).decode("ascii")

    response, received = await _post_upload(content)

    assert response.status_code == 200
    assert received == [len(content)]


@pytest.mark.asyncio
async def test_body_above_the_limit_is_refused():
    content = "A" * core_server.MCP_MAX_REQUEST_BODY_BYTES

    response, received = await _post_upload(content)

    assert response.status_code == 413
    assert received == []
