"""
Agent Executor for GE UI with A2UI extension support, runtime interceptors, and self-healing payload repair.
"""

import logging
import os
import re
from typing import Any, List, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlencode

from app.a2ui_utils import (
    _parse_concatenated_json_values,
    _split_combined_a2ui_data,
    create_progress_surface,
    a2ui_callback,
    _wrap_a2ui_part,
    _A2UI_ACTION_KEYS,
    _replace_proxy_urls,
    get_google_maps_api_key,
    _proxy_url_to_full_embed_url,
)

logger = logging.getLogger(__name__)

_PROGRESS_CELLS = 20

_TOOL_MARKERS = {"pending": "○", "running": "•", "done": "✓", "failed": "✗"}


def _repair_catalog_id(msg: dict, valid_catalog_id: str) -> None:
    """Overwrite a bad `createSurface.catalogId` with the session's active value.

    The LLM occasionally hallucinates IDs like ``"<agent_name>:<version>"``
    instead of copying the URL from the prompt example. Renderers reject
    those with ``Catalog not found`` and the surface never appears.
    """
    create_surface = msg.get("createSurface")
    if not isinstance(create_surface, dict):
        return
    actual = create_surface.get("catalogId")
    if actual == valid_catalog_id:
        return
    logger.warning(
        "Repairing invalid createSurface.catalogId %r -> %r",
        actual,
        valid_catalog_id,
    )
    create_surface["catalogId"] = valid_catalog_id


def _progress_bar_text(pct: int, *, failed: bool = False) -> str:
    """Render a pure-text progress bar, e.g. ``██████░░░░░░░░░░  30%``."""
    pct = max(0, min(100, pct))
    filled = round(pct / 100 * _PROGRESS_CELLS)
    fill_char = "▓" if failed else "█"
    return f"{fill_char * filled}{'░' * (_PROGRESS_CELLS - filled)}  {pct}%"


def _prettify_tool(name: str) -> str:
    """Map a tool name to a readable label."""
    pretty = name.removesuffix("_tool").replace("_", " ").strip()
    return pretty or name


def _tool_progress(steps: List[Dict[str, Any]]) -> Tuple[int, int, int]:
    """Return ``(done, total, pct)`` counting only tool calls across steps."""
    total = sum(len(s.get("tools", [])) for s in steps)
    done = sum(1 for s in steps for t in s.get("tools", []) if t.get("state") == "done")
    pct = round(done / total * 100) if total else 0
    return done, total, pct


def _public_progress_steps(steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return compact, UI-safe progress state for the frontend thinking panel."""
    public_steps: List[Dict[str, Any]] = []
    for step in steps:
        tools = [
            {
                "label": _prettify_tool(tool.get("name", "")),
                "state": tool.get("state", "running"),
            }
            for tool in step.get("tools", [])
        ]
        public_steps.append(
            {
                "title": step.get("title", "Working"),
                "detail": step.get("detail"),
                "state": step.get("state", "pending"),
                "tools": tools,
                "completedTools": sum(1 for tool in tools if tool["state"] == "done"),
                "totalTools": len(tools),
            }
        )
    return public_steps


try:
    from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor, A2aAgentExecutorConfig
    from a2ui.adk.send_a2ui_to_client_toolset import A2uiEventConverter

    class FieldSafetyA2aExecutor(A2aAgentExecutor):
        """A2A Agent Executor for Field Safety Agent with A2UI event conversion."""
        def __init__(self, base_url: str, agent: Any):
            from google.adk.runners import Runner
            from google.adk.sessions import InMemorySessionService
            self._base_url = base_url
            self._agent = agent
            config = A2aAgentExecutorConfig(event_converter=A2uiEventConverter())
            if hasattr(self._agent, "get_runner"):
                runner = self._agent.get_runner()
            elif isinstance(self._agent, Runner):
                runner = self._agent
            else:
                session_service = InMemorySessionService()
                runner = Runner(agent=self._agent, app_name="field_safety_a2ui", session_service=session_service)
            super().__init__(
                runner=runner,
                config=config,
                use_legacy=True,
            )
except ImportError:
    FieldSafetyA2aExecutor = None

