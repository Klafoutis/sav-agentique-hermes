"""Compatibilité entre le SDK MCP Python 1.x (FastMCP) et 2.x (MCPServer)."""
try:  # SDK 2.x
    from mcp.server.mcpserver import MCPServer as Serveur
except ImportError:  # SDK 1.x
    from mcp.server.fastmcp import FastMCP as Serveur

from mcp.types import ToolAnnotations

LECTURE = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
ECRITURE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)

__all__ = ["Serveur", "LECTURE", "ECRITURE"]
