"""The HTTP entry point maps the environment to the Streamable HTTP transport."""

from mcp.server import MCPServer

from ds_search_mcp.server import main_http


def test_http_entry_reads_host_and_port(monkeypatch):
    seen = {}
    monkeypatch.setenv("DS_MCP_HOST", "127.0.0.1")
    monkeypatch.setenv("DS_MCP_PORT", "9999")

    def fake_run(self, transport="stdio", **kwargs):
        seen.update(transport=transport, **kwargs)

    monkeypatch.setattr(MCPServer, "run", fake_run)
    main_http()
    assert seen == {"transport": "streamable-http", "host": "127.0.0.1", "port": 9999}


def test_http_entry_defaults_to_all_interfaces_on_8000(monkeypatch):
    seen = {}
    monkeypatch.delenv("DS_MCP_HOST", raising=False)
    monkeypatch.delenv("DS_MCP_PORT", raising=False)

    def fake_run(self, transport="stdio", **kwargs):
        seen.update(transport=transport, **kwargs)

    monkeypatch.setattr(MCPServer, "run", fake_run)
    main_http()
    assert seen == {"transport": "streamable-http", "host": "0.0.0.0", "port": 8000}
