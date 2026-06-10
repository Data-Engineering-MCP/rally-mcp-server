import json
import logging

import mcp.server.stdio
import mcp.types as types
from mcp.server import Server

from rally_mcp.connection import RallyConnection

logger = logging.getLogger(__name__)


class RallyServer(Server):
    """MCP server exposing Rally work-item tools."""

    def __init__(self):
        super().__init__("rally-mcp-server")
        self.rally = RallyConnection()
        self._register_tools()
        self._register_call_handler()

    # ------------------------------------------------------------------
    # Tool registration
    # ------------------------------------------------------------------

    def _register_tools(self):
        @self.list_tools()
        async def list_tools() -> list[types.Tool]:
            return [
                types.Tool(
                    name="get_work_item",
                    description=(
                        "Retrieve a Rally work item by its FormattedID "
                        "(e.g. US12345, DE6789, TA111). Returns fields such as "
                        "name, description, schedule state, priority, owner, "
                        "project, iteration, release, estimates, tags, and notes."
                    ),
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "formatted_id": {
                                "type": "string",
                                "description": (
                                    "The Rally FormattedID of the work item, "
                                    "e.g. 'US12345' or 'DE6789'."
                                ),
                            }
                        },
                        "required": ["formatted_id"],
                    },
                )
            ]

    # ------------------------------------------------------------------
    # Tool invocation
    # ------------------------------------------------------------------

    def _register_call_handler(self):
        @self.call_tool()
        async def call_tool(
            name: str, arguments: dict
        ) -> list[types.TextContent]:
            logger.debug("call_tool name=%s arguments=%s", name, arguments)

            try:
                if name == "get_work_item":
                    formatted_id = arguments.get("formatted_id", "").strip()
                    if not formatted_id:
                        raise ValueError("'formatted_id' is required.")
                    result = self.rally.get_work_item(formatted_id)
                else:
                    result = {"error": f"Unknown tool: '{name}'"}

            except Exception as exc:
                logger.error("Tool '%s' raised an exception: %s", name, exc)
                result = {"error": str(exc)}

            return [
                types.TextContent(
                    type="text",
                    text=json.dumps(result, indent=2),
                )
            ]
