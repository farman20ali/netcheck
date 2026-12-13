"""
Unit tests for netcheck.modules.diagnose and diagnose formatters.
"""
import csv
import io
import json
import xml.etree.ElementTree as ET
from unittest.mock import patch

from netcheck.modules.diagnose import diagnose_host
from netcheck.utils.formatters import format_csv, format_json, format_text, format_xml


class TestDiagnoseHost:
    def test_empty_target(self):
        res = diagnose_host("")
        assert res["success"] is False
        assert res["status"] == "FAILED"
        assert "Empty host target" in res["error"]

    def test_port_safety_limit(self):
        res = diagnose_host("example.com", ports=list(range(1, 105)))
        assert res["success"] is False
        assert res["status"] == "FAILED"
        assert "safety limit of 100" in res["error"]

    @patch("netcheck.modules.diagnose.ping_host")
    @patch("netcheck.modules.diagnose.dns_lookup")
    def test_dns_failure_short_circuits(self, mock_dns, mock_ping):
        mock_dns.return_value = {
            "type": "dns",
            "target": "bad.invalid",
            "status": "FAILED",
            "latency_ms": 12.0,
            "success": False,
            "error": "Name not resolved",
            "ips": [],
            "metadata": {"ips": []},
        }
        res = diagnose_host("bad.invalid")
        assert res["success"] is False
        assert res["status"] == "FAILED"
        assert "DNS resolution failed" in res["error"]
        mock_ping.assert_not_called()

    @patch("netcheck.modules.diagnose.check_ssl_certificate")
    @patch("netcheck.modules.diagnose.check_http_status")
    @patch("netcheck.modules.diagnose.scan_ports")
    @patch("netcheck.modules.diagnose.ping_host")
    @patch("netcheck.modules.diagnose.dns_lookup")
    def test_all_checks_success(self, mock_dns, mock_ping, mock_scan, mock_http, mock_ssl):
        mock_dns.return_value = {
            "type": "dns", "target": "example.com", "status": "SUCCESS", "success": True,
            "latency_ms": 5.0, "ips": ["93.184.216.34"], "metadata": {"ips": ["93.184.216.34"]},
        }
        mock_ping.return_value = {"type": "ping", "success": True, "status": "SUCCESS", "latency_ms": 10.0, "metadata": {}}
        mock_scan.return_value = {
            "type": "scan", "success": True, "status": "SUCCESS", "latency_ms": 15.0,
            "metadata": {"open_ports": [{"port": 80}, {"port": 443}], "closed_ports": [], "filtered_ports": []},
        }
        mock_http.return_value = {"type": "http", "success": True, "status": "SUCCESS", "latency_ms": 30.0, "metadata": {"status_code": 200}}
        mock_ssl.return_value = {"type": "ssl", "success": True, "status": "SUCCESS", "latency_ms": 25.0, "metadata": {"days_until_expiry": 90}}

        res = diagnose_host("example.com")
        assert res["success"] is True
        assert res["status"] == "SUCCESS"
        assert res["ips"] == ["93.184.216.34"]
        assert res["metadata"]["summary"]["open_ports"] == [80, 443]
        assert res["metadata"]["summary"]["http_status"] == 200
        assert res["metadata"]["summary"]["ssl_valid"] is True

    @patch("netcheck.modules.diagnose.check_ssl_certificate")
    @patch("netcheck.modules.diagnose.check_http_status")
    @patch("netcheck.modules.diagnose.scan_ports")
    @patch("netcheck.modules.diagnose.ping_host")
    @patch("netcheck.modules.diagnose.dns_lookup")
    def test_partial_when_ping_blocked(self, mock_dns, mock_ping, mock_scan, mock_http, mock_ssl):
        mock_dns.return_value = {
            "type": "dns", "target": "example.com", "status": "SUCCESS", "success": True,
            "latency_ms": 5.0, "ips": ["93.184.216.34"], "metadata": {"ips": ["93.184.216.34"]},
        }
        mock_ping.return_value = {"type": "ping", "success": False, "status": "FAILED", "latency_ms": None, "metadata": {}}
        mock_scan.return_value = {
            "type": "scan", "success": True, "status": "SUCCESS", "latency_ms": 15.0,
            "metadata": {"open_ports": [{"port": 443}], "closed_ports": [], "filtered_ports": []},
        }
        mock_http.return_value = {"type": "http", "success": True, "status": "SUCCESS", "latency_ms": 30.0, "metadata": {"status_code": 200}}
        mock_ssl.return_value = {"type": "ssl", "success": True, "status": "SUCCESS", "latency_ms": 25.0, "metadata": {}}

        res = diagnose_host("example.com")
        assert res["success"] is True
        assert res["status"] == "PARTIAL"
        assert "ping" in res["error"]

    @patch("netcheck.modules.diagnose.check_ssl_certificate")
    @patch("netcheck.modules.diagnose.check_http_status")
    @patch("netcheck.modules.diagnose.scan_ports")
    @patch("netcheck.modules.diagnose.ping_host")
    @patch("netcheck.modules.diagnose.dns_lookup")
    def test_failed_when_all_probes_unreachable(self, mock_dns, mock_ping, mock_scan, mock_http, mock_ssl):
        mock_dns.return_value = {
            "type": "dns", "target": "dead.example", "status": "SUCCESS", "success": True,
            "latency_ms": 5.0, "ips": ["192.0.2.99"], "metadata": {"ips": ["192.0.2.99"]},
        }
        mock_ping.return_value = {"type": "ping", "success": False, "status": "FAILED", "latency_ms": None, "metadata": {}}
        mock_scan.return_value = {
            "type": "scan", "success": True, "status": "SUCCESS", "latency_ms": 15.0,
            "metadata": {"open_ports": [], "closed_ports": [], "filtered_ports": []},
        }
        mock_http.return_value = {"type": "http", "success": False, "status": "FAILED", "latency_ms": None, "metadata": {}}
        mock_ssl.return_value = {"type": "ssl", "success": False, "status": "FAILED", "latency_ms": None, "metadata": {}}

        res = diagnose_host("dead.example")
        assert res["success"] is False
        assert res["status"] == "FAILED"
        assert "unreachable" in res["error"].lower()


def test_diagnose_formatters_all_formats():
    res = {
        "type": "diagnose",
        "target": "example.com",
        "status": "SUCCESS",
        "latency_ms": 42.5,
        "success": True,
        "error": None,
        "ips": ["93.184.216.34"],
        "metadata": {
            "host": "example.com",
            "ips": ["93.184.216.34"],
            "summary": {
                "dns_ok": True,
                "ping_ok": True,
                "open_ports": [80, 443],
                "http_status": 200,
                "ssl_valid": True,
            },
            "checks": {},
        },
    }
    txt = format_text([res], use_color=False)
    assert "Host Diagnostics for: example.com" in txt
    assert "80, 443" in txt

    j = json.loads(format_json([res]))
    assert j["type"] == "diagnose"
    assert j["ips"] == ["93.184.216.34"]
    assert j["summary"]["http_status"] == 200

    rows = list(csv.reader(io.StringIO(format_csv([res]))))
    assert rows[0][0] == "Target"
    assert rows[1][4] == "80,443"

    root = ET.fromstring(format_xml([res]))
    assert root.tag == "host_diagnosis"
    assert root.find("summary/http_status").text == "200"
