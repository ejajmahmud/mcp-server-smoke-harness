"""Offline JSON-RPC 2.0 compliance harness for MCP server request handlers."""
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class SmokeHarnessError(ValueError):
    """Raised when harness inputs or transport responses are invalid."""


@dataclass
class SmokeCaseResult:
    name: str
    passed: bool
    detail: str
    response: Optional[Dict[str, Any]] = None


@dataclass
class SmokeReport:
    passed: bool
    cases: List[SmokeCaseResult] = field(default_factory=list)

    @property
    def total_count(self) -> int:
        return len(self.cases)

    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.cases if c.passed)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "passed_count": self.passed_count,
            "total_count": self.total_count,
            "cases": [
                {"name": c.name, "passed": c.passed, "detail": c.detail}
                for c in self.cases
            ],
        }


class ReferenceEchoServer:
    """Minimal compliant offline MCP server handler for testing and CLI smoke demos."""

    def handle_raw(self, raw_message: str) -> str:
        try:
            req = json.loads(raw_message)
        except json.JSONDecodeError:
            return json.dumps({
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            })

        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
            return json.dumps({
                "jsonrpc": "2.0",
                "id": req.get("id") if isinstance(req, dict) else None,
                "error": {"code": -32600, "message": "Invalid Request"},
            })

        req_id = req.get("id")
        method = req["method"]
        params = req.get("params") or {}

        if method == "initialize":
            return json.dumps({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "reference-echo", "version": "0.1.0"},
                },
            })
        if method == "tools/list":
            return json.dumps({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "echo",
                            "description": "Echo back provided text",
                            "inputSchema": {
                                "type": "object",
                                "properties": {"text": {"type": "string"}},
                                "required": ["text"],
                            },
                        }
                    ]
                },
            })
        if method == "tools/call":
            t_name = params.get("name")
            t_args = params.get("arguments") or {}
            if t_name != "echo":
                return json.dumps({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Unknown tool: {t_name}"},
                })
            return json.dumps({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": str(t_args.get("text", ""))}],
                    "isError": False,
                },
            })

        return json.dumps({
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        })


class McpSmokeHarness:
    """Runs offline JSON-RPC 2.0 & MCP schema compliance checks against a handler."""

    def _invoke(self, handler: Callable[[str], str], raw_payload: str) -> Dict[str, Any]:
        raw_resp = handler(raw_payload)
        if isinstance(raw_resp, dict):
            return raw_resp
        if not isinstance(raw_resp, str):
            raise SmokeHarnessError("Handler must return a JSON string or dict")
        try:
            parsed = json.loads(raw_resp)
        except json.JSONDecodeError as exc:
            raise SmokeHarnessError(f"Handler returned invalid JSON: {exc}")
        if not isinstance(parsed, dict):
            raise SmokeHarnessError("Handler JSON response must be an object")
        return parsed

    def run(
        self,
        handler: Callable[[str], str],
        tool_name: str = "echo",
        tool_args: Optional[Dict[str, Any]] = None,
    ) -> SmokeReport:
        cases: List[SmokeCaseResult] = []
        args_payload = tool_args if tool_args is not None else {"text": "hello"}

        # 1. initialize
        init_req = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "1.0"}},
        })
        try:
            resp = self._invoke(handler, init_req)
            res = resp.get("result") or {}
            ok = (
                resp.get("jsonrpc") == "2.0"
                and resp.get("id") == 1
                and isinstance(res.get("protocolVersion"), str)
                and isinstance(res.get("capabilities"), dict)
                and isinstance(res.get("serverInfo"), dict)
                and isinstance(res["serverInfo"].get("name"), str)
            )
            cases.append(SmokeCaseResult("initialize", ok, "Handshake fields valid" if ok else "Missing initialize fields", resp))
        except SmokeHarnessError as exc:
            cases.append(SmokeCaseResult("initialize", False, str(exc)))

        # 2. tools/list + schema validity
        list_req = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        try:
            resp = self._invoke(handler, list_req)
            tools = (resp.get("result") or {}).get("tools")
            ok = isinstance(tools, list) and len(tools) > 0 and all(
                isinstance(t, dict)
                and isinstance(t.get("name"), str)
                and bool(t["name"])
                and isinstance(t.get("inputSchema"), dict)
                and t["inputSchema"].get("type") == "object"
                for t in tools
            )
            cases.append(SmokeCaseResult("tools/list", ok, f"Validated {len(tools) if isinstance(tools, list) else 0} tool schema(s)" if ok else "Invalid tools/list schema", resp))
        except SmokeHarnessError as exc:
            cases.append(SmokeCaseResult("tools/list", False, str(exc)))

        # 3. tools/call valid
        call_req = json.dumps({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": args_payload},
        })
        try:
            resp = self._invoke(handler, call_req)
            res = resp.get("result") or {}
            content = res.get("content")
            ok = (
                resp.get("id") == 3
                and isinstance(content, list)
                and len(content) > 0
                and all(isinstance(c, dict) and isinstance(c.get("type"), str) for c in content)
                and res.get("isError", False) is False
            )
            cases.append(SmokeCaseResult("tools/call_valid", ok, "Valid content array returned" if ok else "Malformed tools/call response", resp))
        except SmokeHarnessError as exc:
            cases.append(SmokeCaseResult("tools/call_valid", False, str(exc)))

        # 4. tools/call unknown tool
        unk_tool_req = json.dumps({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "__nonexistent_tool__", "arguments": {}},
        })
        try:
            resp = self._invoke(handler, unk_tool_req)
            err = resp.get("error")
            res = resp.get("result") or {}
            ok = (isinstance(err, dict) and isinstance(err.get("code"), int)) or (res.get("isError") is True)
            cases.append(SmokeCaseResult("tools/call_unknown", ok, "Rejected unknown tool cleanly" if ok else "Accepted unknown tool", resp))
        except SmokeHarnessError as exc:
            cases.append(SmokeCaseResult("tools/call_unknown", False, str(exc)))

        # 5. Malformed JSON -> -32700
        try:
            resp = self._invoke(handler, "{broken-json")
            err = resp.get("error") or {}
            ok = err.get("code") == -32700
            cases.append(SmokeCaseResult("malformed_json_parse_error", ok, f"code={err.get('code')}", resp))
        except SmokeHarnessError as exc:
            cases.append(SmokeCaseResult("malformed_json_parse_error", False, str(exc)))

        # 6. Invalid JSON-RPC request -> -32600
        try:
            resp = self._invoke(handler, json.dumps({"jsonrpc": "1.0", "id": 6}))
            err = resp.get("error") or {}
            ok = err.get("code") == -32600
            cases.append(SmokeCaseResult("invalid_jsonrpc_request", ok, f"code={err.get('code')}", resp))
        except SmokeHarnessError as exc:
            cases.append(SmokeCaseResult("invalid_jsonrpc_request", False, str(exc)))

        # 7. Unknown method -> -32601
        try:
            resp = self._invoke(handler, json.dumps({"jsonrpc": "2.0", "id": 7, "method": "nonexistent/method"}))
            err = resp.get("error") or {}
            ok = err.get("code") == -32601
            cases.append(SmokeCaseResult("unknown_method_error", ok, f"code={err.get('code')}", resp))
        except SmokeHarnessError as exc:
            cases.append(SmokeCaseResult("unknown_method_error", False, str(exc)))

        return SmokeReport(passed=all(c.passed for c in cases), cases=cases)
