"""NX MCP server configuration + the full/read-only tool-name partitions.

The server lives in ``vendor/NX_MCP`` (our fork of ``DreamEnding/NX_MCP``, see README's
"Windows setup" section). We register it as a stdio MCP server via ``langchain-mcp-adapters``
and load its 47 tools once at process startup; the two subagents then get disjoint tool
subsets (see agent/subagents/).

Tool names below were pulled directly from the vendored source
(``src/nx_mcp/tools/*.py``), not the README's category summary, so they're exact.
"""
from __future__ import annotations

import os
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_NAME = "nx-mcp"

# --- file_ops.py (8) ---------------------------------------------------------------
FILE_OPS_TOOLS = [
    "nx_create_part",
    "nx_open_part",
    "nx_save_part",
    "nx_save_as",
    "nx_close_part",
    "nx_export_step",
    "nx_import_geometry",
    "nx_list_open_parts",
]

# --- sketch.py (6) -------------------------------------------------------------------
SKETCH_TOOLS = [
    "nx_create_sketch",
    "nx_sketch_line",
    "nx_sketch_arc",
    "nx_sketch_rectangle",
    "nx_sketch_constraint",
    "nx_finish_sketch",
]

# --- modeling.py (11) ----------------------------------------------------------------
MODELING_TOOLS = [
    "nx_extrude",
    "nx_revolve",
    "nx_sweep",
    "nx_blend",
    "nx_chamfer",
    "nx_hole",
    "nx_pattern",
    "nx_boolean",
    "nx_delete_feature",
    "nx_edit_feature",
    "nx_mirror_body",
]

# --- feature_tree.py (3) — read-only ---------------------------------------------------
FEATURE_TREE_TOOLS = [
    "nx_list_features",
    "nx_get_feature_info",
    "nx_get_bounding_box",
]

# --- assembly.py (4) -------------------------------------------------------------------
ASSEMBLY_TOOLS = [
    "nx_add_component",
    "nx_mate_component",
    "nx_list_components",
    "nx_reposition_component",
]

# --- drawing.py (5) — confirmed synchronous, no cloud-job polling ----------------------
DRAWING_TOOLS = [
    "nx_create_drawing",
    "nx_add_base_view",
    "nx_add_projection_view",
    "nx_add_dimension",
    "nx_export_drawing_pdf",
]

# --- measure.py (3) — read-only ---------------------------------------------------------
MEASURE_TOOLS = [
    "nx_measure_distance",
    "nx_measure_angle",
    "nx_measure_volume",
]

# --- utility.py (7) ----------------------------------------------------------------------
# nx_undo, nx_run_journal, nx_record_start/stop mutate session state or run arbitrary NX Open
# script — excluded from the read-only set below on purpose.
UTILITY_TOOLS = [
    "nx_fit_view",
    "nx_set_view",
    "nx_undo",
    "nx_screenshot",
    "nx_run_journal",
    "nx_record_start",
    "nx_record_stop",
]

ALL_TOOLS = (
    FILE_OPS_TOOLS
    + SKETCH_TOOLS
    + MODELING_TOOLS
    + FEATURE_TREE_TOOLS
    + ASSEMBLY_TOOLS
    + DRAWING_TOOLS
    + MEASURE_TOOLS
    + UTILITY_TOOLS
)
assert len(ALL_TOOLS) == 47, f"expected 47 NX_MCP tools, got {len(ALL_TOOLS)}"

# Tools nx-qa is allowed to call: pure queries against the live session, nothing that
# mutates the model or could execute arbitrary NX Open code. This is what makes the QA
# subagent's verdict independent of the modeler's self-report instead of "ask the LLM if
# it looks right."
READ_ONLY_TOOLS = (
    FEATURE_TREE_TOOLS
    + MEASURE_TOOLS
    + ["nx_list_open_parts", "nx_list_components", "nx_fit_view", "nx_set_view", "nx_screenshot"]
)


def nx_mcp_path() -> Path:
    raw = os.environ.get("NX_MCP_PATH", "./vendor/NX_MCP")
    path = Path(raw).expanduser().resolve()
    if not (path / "src" / "nx_mcp" / "server.py").exists():
        raise FileNotFoundError(
            f"NX_MCP not found at {path}. Run `make nx-mcp` to init the vendor/NX_MCP submodule."
        )
    return path


def nx_mcp_server_config() -> dict:
    """Config entry for MultiServerMCPClient.

    Two modes, switched by NX_MCP_TRANSPORT (default "stdio"):

    - "stdio" (default, local dev / running colocated with NX): spawns NX_MCP as a local
      subprocess, same as before deployment ever entered the picture.
    - "http" (deployed to Railway): NX still only runs on the Windows box, so this connects
      instead to bridge/auth_proxy.py's public URL (via a Cloudflare tunnel — see
      bridge/README.md), which forwards to supergateway's streamable-HTTP wrapper around the
      *same* local NX_MCP stdio process running on Windows. The subagents downstream don't know
      or care which mode is active — only this function changes.
    """
    if os.environ.get("NX_MCP_TRANSPORT", "stdio") == "http":
        return {
            "transport": "http",
            "url": os.environ["NX_MCP_URL"],
            "headers": {"Authorization": f"Bearer {os.environ['NX_GATEWAY_SECRET']}"},
        }
    path = nx_mcp_path()
    return {
        "command": "python",
        "args": ["-m", "nx_mcp.server"],
        "transport": "stdio",
        "cwd": str(path),
        "env": {"UGII_BASE_DIR": os.environ["UGII_BASE_DIR"]},
    }


async def load_nx_tools() -> list:
    """Fetch all 47 NX_MCP tools as LangChain tool objects. Call once at startup — this is an
    async network/subprocess round trip, not something to repeat per request."""
    client = MultiServerMCPClient({SERVER_NAME: nx_mcp_server_config()})
    tools = await client.get_tools()
    names = {t.name for t in tools}
    missing = set(ALL_TOOLS) - names
    if missing:
        raise RuntimeError(
            f"NX_MCP server did not expose expected tools: {sorted(missing)}. "
            "Its tool names may have changed upstream — update agent/tools/mcp_nx.py."
        )
    return tools


def split_tools(tools: list, names: list[str]) -> list:
    """Filter a loaded tool list down to the given tool names, preserving order in `names`."""
    by_name = {t.name: t for t in tools}
    return [by_name[n] for n in names if n in by_name]
