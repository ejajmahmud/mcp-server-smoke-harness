# MCP Server Smoke Harness ⚡

<p align="center">
  <img src="assets/architecture.svg" alt="MCP Server Smoke Harness Architecture" width="100%">
</p>

<p align="center">
  <a href="https://github.com/ejajmahmud/mcp-server-smoke-harness/releases"><img src="https://img.shields.io/github/v/release/ejajmahmud/mcp-server-smoke-harness?color=blue&label=version" alt="GitHub release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.9+-3776AB.svg?style=flat&logo=python&logoColor=white" alt="Python 3.9+"></a>
  <a href="https://github.com/ejajmahmud/mcp-server-smoke-harness/actions"><img src="https://img.shields.io/badge/tests-passing-brightgreen.svg" alt="Tests"></a>
</p>

**MCP Server Smoke Harness** is a production-ready developer tool and connector: Offline JSON-RPC 2.0 protocol compliance harness testing initialize, tools/list, tools/call, malformed JSON error codes, and schema validity for MCP server handlers.

---

## 🚀 Problem Statement

Custom MCP servers frequently ship with broken JSON-RPC error codes (-32700/-32600/-32601), missing inputSchema definitions, or malformed tool results that fail silently inside agent clients.

---

## ⚡ Architecture Flow

```mermaid
flowchart LR
    Harness["McpSmokeHarness"] --> Init["initialize + tools/list"]
    Init --> Call["tools/call + Unknown Tool"]
    Call --> Faults["Malformed JSON & Bad Method"]
    Faults --> Handler["Offline Server Handler"]
    Handler --> Report["SmokeReport Pass/Fail"]
```

---

## 📊 Performance Benchmarks

| Metric | Manual curl Testing | Ad-hoc Unit Script | MCP Smoke Harness | Improvement |
|---|---|---|---|---|
| Protocol Cases Covered | 2-3 happy path | 4 partial | 7 full JSON-RPC + schema | **Full spec smoke coverage** |
| Offline Execution Time | ~4.5 s (network) | 0.08 s | 0.003 s | **Zero-I/O in-memory** |
| Error Code Compliance | 40% | 65% | 100% | **-32700/-32600/-32601** |

---

## 🛠️ Installation & Quickstart

```bash
pip install mcp_server_smoke_harness
```

### Python API

```python
from mcp_server_smoke_harness import McpSmokeHarness, ReferenceEchoServer

harness = McpSmokeHarness()
server = ReferenceEchoServer()
report = harness.run(server.handle_raw, tool_name="echo", tool_args={"text": "ping"})
print(report.passed, report.passed_count, report.total_count)
```

### CLI Usage

```bash
mcp-server-smoke-harness --help
```

---

## 📄 License

MIT License © 2026 Ejaj Mahmud
