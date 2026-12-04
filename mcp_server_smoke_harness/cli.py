"""CLI for MCP Server Smoke Harness."""
import argparse
import importlib
import json
from typing import List, Optional
from .core import McpSmokeHarness, ReferenceEchoServer


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run offline JSON-RPC 2.0 smoke checks on an MCP handler")
    parser.add_argument("--handler", help="Dotted module:callable path (defaults to ReferenceEchoServer)")
    parser.add_argument("--tool-name", default="echo", help="Tool name to invoke for tools/call")
    args = parser.parse_args(argv)

    if args.handler:
        if ":" not in args.handler:
            print(json.dumps({"passed": False, "error": "--handler must use module:callable format"}))
            return 1
        mod_name, attr_name = args.handler.split(":", 1)
        fn = getattr(importlib.import_module(mod_name), attr_name)
    else:
        fn = ReferenceEchoServer().handle_raw

    report = McpSmokeHarness().run(fn, tool_name=args.tool_name)
    print(json.dumps(report.to_dict(), indent=2))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
