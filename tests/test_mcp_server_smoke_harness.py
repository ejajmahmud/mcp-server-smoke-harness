import contextlib
import io
import json
import unittest
from mcp_server_smoke_harness import McpSmokeHarness, ReferenceEchoServer
from mcp_server_smoke_harness.cli import main


class TestMcpServerSmokeHarness(unittest.TestCase):
    def test_reference_server_passes_all_seven_checks(self):
        report = McpSmokeHarness().run(ReferenceEchoServer().handle_raw)
        self.assertTrue(report.passed)
        self.assertEqual(report.passed_count, 7)
        self.assertEqual(report.total_count, 7)

    def test_detects_missing_parse_error_and_bad_schema(self):
        def buggy_handler(raw: str) -> str:
            try:
                req = json.loads(raw)
            except Exception:
                return json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32000, "message": "oops"}})
            m = req.get("method")
            if m == "initialize":
                return json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": {"protocolVersion": "2025-03-26", "capabilities": {}, "serverInfo": {"name": "b"}}})
            if m == "tools/list":
                return json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": {"tools": [{"name": "x", "inputSchema": {"type": "string"}}]}})
            return json.dumps({"jsonrpc": "2.0", "id": req.get("id"), "result": {"content": [{"type": "text", "text": "ok"}]}})

        report = McpSmokeHarness().run(buggy_handler, tool_name="x")
        self.assertFalse(report.passed)
        failed = {c.name for c in report.cases if not c.passed}
        self.assertIn("tools/list", failed)
        self.assertIn("malformed_json_parse_error", failed)
        self.assertIn("unknown_method_error", failed)

    def test_handles_non_json_handler_output_gracefully(self):
        def broken_transport(_raw: str) -> str:
            return "not-json-at-all"

        report = McpSmokeHarness().run(broken_transport)
        self.assertFalse(report.passed)
        self.assertEqual(report.passed_count, 0)

    def test_cli_main_default(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["passed"])
        self.assertEqual(data["passed_count"], 7)


if __name__ == "__main__":
    unittest.main()
