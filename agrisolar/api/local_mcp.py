"""Local MCP server over stdio for Claude Desktop (no internet needed).
Claude Desktop config (claude_desktop_config.json):
  {"mcpServers": {"agrisolar": {"command": "python", "args": ["C:\\\\Research_Data\\\\FoodVsPower\\\\agrisolar\\\\api\\\\local_mcp.py"]}}}"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp_tools import _rpc
for line in sys.stdin:
    line = line.strip()
    if not line: continue
    try: msg = json.loads(line)
    except json.JSONDecodeError:
        print(json.dumps({'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}}), flush=True); continue
    msgs = msg if isinstance(msg, list) else [msg]
    out = [r for r in (_rpc(m) for m in msgs) if r is not None]
    if out: print(json.dumps(out if isinstance(msg, list) else out[0], ensure_ascii=False), flush=True)
