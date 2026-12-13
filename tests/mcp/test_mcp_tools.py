"""
Unit tests for the NetCheck MCP tools registry and call dispatcher.
"""
import json
from unittest.mock import patch

from netcheck.mcp.tools import TOOLS_LIST, call_tool


def test_mcp_tools_list():
    tool_names = [t["name"] for t in TOOLS_LIST]
    assert "check_tcp_connectivity" in tool_names
    assert "check_http_status" in tool_names
    assert "get_network_interfaces" in tool_names


@patch("netcheck.mcp.tools.dns_lookup")
def test_mcp_tool_call_dns(mock_dns):
    mock_dns.return_value = {
        "success": True,
        "status": "SUCCESS",
        "metadata": {"ips": ["1.1.1.1"]}
    }

    res = call_tool("dns_lookup", {"host": "one.one.one.one"})
    assert "content" in res
    content_text = res["content"][0]["text"]
    parsed = json.loads(content_text)
    assert parsed["success"] is True
    assert parsed["ips"] == ["1.1.1.1"]
    assert parsed["metadata"]["ips"] == ["1.1.1.1"]
    assert res.get("isError") is None or res.get("isError") is False


@patch("netcheck.mcp.tools.dns_lookup")
def test_mcp_tool_failure_sets_is_error(mock_dns):
    mock_dns.return_value = {
        "success": False,
        "status": "FAILED",
        "error": "Resolution error",
        "metadata": {}
    }
    res = call_tool("dns_lookup", {"host": "bad.domain.invalid"})
    assert res.get("isError") is True
    parsed = json.loads(res["content"][0]["text"])
    assert parsed["success"] is False


def test_mcp_tcp_range_safety_limit():
    # 192.168.1.0/23 = 512 hosts (> 256)
    res = call_tool("check_tcp_connectivity", {"host": "192.168.1.0/23", "port": "80"})
    assert res.get("isError") is True
    assert "exceeds safety limit" in res["content"][0]["text"]


def test_mcp_scan_port_safety_limit():
    ports = list(range(1, 1002))
    res = call_tool("scan_ports", {"host": "127.0.0.1", "ports": ports})
    assert res.get("isError") is True
    assert "safety limit of 1000 ports" in res["content"][0]["text"]


@patch("netcheck.modules.port_scanner.scan_ports")
def test_mcp_scan_ports_fast_banner_delay(mock_scan):
    mock_scan.return_value = {
        "type": "scan",
        "target": "127.0.0.1",
        "status": "SUCCESS",
        "success": True,
        "metadata": {"open_ports": [], "closed_ports": [], "filtered_ports": []},
    }
    res = call_tool("scan_ports", {"host": "127.0.0.1", "fast": True, "banner": True, "delay": 0.05})
    assert res.get("isError") is not True
    mock_scan.assert_called_once()
    kwargs = mock_scan.call_args[1]
    assert len(kwargs["ports"]) == 100
    assert kwargs["banner"] is True
    assert kwargs["delay"] == 0.05


def test_mcp_scan_ports_invalid_top_ports_and_delay():
    res1 = call_tool("scan_ports", {"host": "127.0.0.1", "top_ports": 2000})
    assert res1.get("isError") is True
    assert "between 1 and 1000" in res1["content"][0]["text"]

    res2 = call_tool("scan_ports", {"host": "127.0.0.1", "delay": -0.5})
    assert res2.get("isError") is True
    assert "non-negative" in res2["content"][0]["text"]


@patch("netcheck.modules.diagnose.diagnose_host")
def test_mcp_diagnose_host_success_and_limits(mock_diag):
    mock_diag.return_value = {
        "type": "diagnose",
        "target": "example.com",
        "status": "SUCCESS",
        "latency_ms": 33.2,
        "success": True,
        "error": None,
        "ips": ["93.184.216.34"],
        "metadata": {"summary": {"dns_ok": True}, "checks": {}},
    }
    res = call_tool("diagnose_host", {"target": "example.com"})
    assert res.get("isError") is not True
    parsed = json.loads(res["content"][0]["text"])
    assert parsed["type"] == "diagnose"

    res_err = call_tool("diagnose_host", {"target": "example.com", "ports": list(range(1, 105))})
    assert res_err.get("isError") is True
    assert "safety limit of 100" in res_err["content"][0]["text"]


@patch("netcheck.modules.dns.reverse_dns")
def test_mcp_dns_lookup_reverse_flag(mock_rev):
    mock_rev.return_value = {
        "type": "dns",
        "target": "8.8.8.8",
        "status": "SUCCESS",
        "latency_ms": 8.0,
        "success": True,
        "error": None,
        "metadata": {"query_type": "PTR", "ip": "8.8.8.8", "hostname": "dns.google"},
    }
    res = call_tool("dns_lookup", {"host": "8.8.8.8", "reverse": True})
    assert res.get("isError") is not True
    assert json.loads(res["content"][0]["text"])["metadata"]["hostname"] == "dns.google"
