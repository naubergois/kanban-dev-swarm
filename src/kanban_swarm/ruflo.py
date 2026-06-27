from __future__ import annotations

import json
import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class RufloBridge:
    """
    Ponte para o MCP Ruflo (AgentDB memória hierárquica).

    Quando RUFLO_ENABLED=true e RUFLO_MCP_URL estiver configurado,
    persiste decisões em tiers working/episodic/semantic via agentdb_hierarchical-store.
    """

    def __init__(self, mcp_url: str, enabled: bool = False) -> None:
        self.mcp_url = mcp_url.rstrip("/")
        self.enabled = enabled and bool(mcp_url)

    def _call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(self.mcp_url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                if "error" in data:
                    logger.warning("Ruflo MCP error: %s", data["error"])
                    return None
                content = data.get("result", {}).get("content", [])
                if content and isinstance(content[0], dict):
                    text = content[0].get("text", "{}")
                    return json.loads(text) if text.startswith("{") else {"text": text}
                return data.get("result")
        except Exception as exc:
            logger.warning("Ruflo indisponível (%s) — continuando sem memória hierárquica", exc)
            return None

    def store_working(self, key: str, value: str) -> None:
        self._call_tool(
            "agentdb_hierarchical-store",
            {"key": key, "value": value, "tier": "working"},
        )

    def store_episodic(self, key: str, value: str) -> None:
        self._call_tool(
            "agentdb_hierarchical-store",
            {"key": key, "value": value, "tier": "episodic"},
        )

    def store_semantic(self, key: str, value: str) -> None:
        self._call_tool(
            "agentdb_hierarchical-store",
            {"key": key, "value": value, "tier": "semantic"},
        )

    def recall(self, key: str) -> str | None:
        result = self._call_tool(
            "agentdb_hierarchical-recall",
            {"key": key},
        )
        if result and isinstance(result, dict):
            return result.get("value") or result.get("text")
        return None

    def remember_card_context(self, card_id: str, agent: str, content: str) -> None:
        self.store_working(f"card:{card_id}:agent:{agent}", content)

    def remember_completion(self, card_id: str, summary: str) -> None:
        self.store_episodic(f"card:{card_id}:done", summary)
        self.store_semantic(f"pattern:{card_id}", summary)
