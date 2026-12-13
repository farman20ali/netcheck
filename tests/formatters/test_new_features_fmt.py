"""
Tests for new formatters: discover, DNS propagation, DNS PTR, HTTP waterfall, scan filtered/banner
"""
import csv
import io
import json
import xml.etree.ElementTree as ET

from netcheck.utils.formatters import format_csv, format_json, format_text, format_xml


def test_fmt_discover_output():
    res = {
        "type": "discover",
        "target": "192.168.1.0/24",
        "status": "SUCCESS",
        "success": True,
        "latency_ms": 120.5,
        "error": None,
        "metadata": {
            "total_hosts": 254,
            "live_hosts": 2,
            "scan_time_ms": 120.5,
            "hosts": [
                {"ip": "192.168.1.1", "status": "UP", "method": "icmp", "latency_ms": 1.2, "hostname": "gw.home"},
                {"ip": "192.168.1.50", "status": "UP", "method": "tcp:80", "latency_ms": 3.4, "hostname": None},
            ],
        },
    }
    out = format_text([res], use_color=False)
    assert "Host Discovery Sweep for: 192.168.1.0/24" in out
    assert "Found 2 live hosts" in out
    assert "192.168.1.1" in out
    assert "gw.home" in out
    assert "tcp:80" in out


def test_fmt_dns_propagation_output():
    res = {
        "type": "dns",
        "target": "example.com",
        "status": "SUCCESS",
        "success": True,
        "latency_ms": 45.2,
        "error": None,
        "metadata": {
            "query_type": "propagation",
            "domain": "example.com",
            "consistent": True,
            "resolvers": [
                {"resolver": "Google", "resolver_ip": "8.8.8.8", "success": True, "latency_ms": 15.0, "ips": ["93.184.216.34"], "error": None},
                {"resolver": "Cloudflare", "resolver_ip": "1.1.1.1", "success": True, "latency_ms": 10.0, "ips": ["93.184.216.34"], "error": None},
            ],
        },
    }
    out = format_text([res], use_color=False)
    assert "DNS Propagation Check for: example.com" in out
    assert "Google" in out
    assert "Cloudflare" in out
    assert "8.8.8.8" in out
    assert "All resolvers returned matching records" in out


def test_fmt_dns_ptr_output():
    res = {
        "type": "dns",
        "target": "8.8.8.8",
        "status": "SUCCESS",
        "success": True,
        "latency_ms": 14.2,
        "error": None,
        "metadata": {
            "query_type": "PTR",
            "ip": "8.8.8.8",
            "hostname": "dns.google",
        },
    }
    out = format_text([res], use_color=False)
    assert "Reverse DNS (PTR) Lookup for: 8.8.8.8" in out
    assert "dns.google" in out


def test_fmt_http_waterfall_output():
    res = {
        "type": "http",
        "target": "https://example.com",
        "status": "SUCCESS",
        "success": True,
        "latency_ms": 85.0,
        "error": None,
        "metadata": {
            "status_code": 200,
            "redirect_url": None,
            "size_bytes": 1256,
            "headers": {},
            "dns_ms": 12.5,
            "connect_ms": 22.0,
            "tls_ms": 31.2,
            "ttfb_ms": 19.3,
        },
    }
    out = format_text([res], use_color=False)
    assert "Timing Waterfall:" in out
    assert "DNS Lookup:" in out
    assert "12.5ms" in out
    assert "TCP Connect:" in out
    assert "22.0ms" in out
    assert "TLS Handshake:" in out
    assert "31.2ms" in out
    assert "TTFB:" in out
    assert "19.3ms" in out


def test_fmt_discover_json_csv_xml():
    res = {
        "type": "discover",
        "target": "192.0.2.0/24",
        "status": "SUCCESS",
        "success": True,
        "latency_ms": 80.0,
        "error": None,
        "metadata": {
            "total_hosts": 2,
            "live_hosts": 1,
            "scan_time_ms": 80.0,
            "hosts": [
                {"ip": "192.0.2.1", "status": "UP", "method": "icmp", "latency_ms": 1.5, "hostname": "gw.example"},
            ],
        },
    }
    j = json.loads(format_json([res]))
    assert j["type"] == "discover"
    assert j["live_hosts"] == 1
    assert j["hosts"][0]["ip"] == "192.0.2.1"

    rows = list(csv.reader(io.StringIO(format_csv([res]))))
    assert rows[0] == ["Target", "IP", "Status", "Method", "Latency_MS", "Hostname", "Error"]
    assert rows[1][1] == "192.0.2.1"

    root = ET.fromstring(format_xml([res]))
    assert root.tag == "host_discovery"
    assert root.attrib["live_hosts"] == "1"
    assert root.find("hosts/host").attrib["ip"] == "192.0.2.1"


def test_fmt_dns_propagation_and_ptr_csv_xml():
    prop = {
        "type": "dns",
        "target": "example.com",
        "status": "SUCCESS",
        "success": True,
        "latency_ms": 40.0,
        "error": None,
        "metadata": {
            "query_type": "propagation",
            "consistent": True,
            "resolvers": [
                {"resolver": "Google", "resolver_ip": "8.8.8.8", "success": True, "latency_ms": 12.0, "ips": ["93.184.216.34"], "error": None},
            ],
        },
    }
    rows = list(csv.reader(io.StringIO(format_csv([prop]))))
    assert rows[0][1] == "Resolver"
    assert rows[1][1] == "Google"

    root = ET.fromstring(format_xml([prop]))
    assert root.tag == "dns_propagation"
    assert root.attrib["consistent"] == "true"
    assert root.find("resolvers/resolver").attrib["name"] == "Google"

    ptr = {
        "type": "dns",
        "target": "8.8.8.8",
        "status": "SUCCESS",
        "success": True,
        "latency_ms": 10.0,
        "error": None,
        "metadata": {"query_type": "PTR", "ip": "8.8.8.8", "hostname": "dns.google"},
    }
    ptr_rows = list(csv.reader(io.StringIO(format_csv([ptr]))))
    assert ptr_rows[0] == ["Target", "IP", "Hostname", "Success", "Latency_MS", "Error"]
    assert ptr_rows[1][2] == "dns.google"

    ptr_root = ET.fromstring(format_xml([ptr]))
    assert ptr_root.tag == "reverse_dns"
    assert ptr_root.find("hostname").text == "dns.google"


def test_fmt_scan_filtered_and_banners_all_formats():
    res = {
        "type": "scan",
        "target": "example.com",
        "status": "SUCCESS",
        "success": True,
        "error": None,
        "latency_ms": 50.0,
        "metadata": {
            "ips": ["93.184.216.34"],
            "open_ports": [{"port": 80, "service": "http", "latency_ms": 5.0, "version": "nginx/1.24.0", "banner": "HTTP/1.1 200 OK"}],
            "closed_ports": [{"port": 21, "service": "ftp", "latency_ms": None}],
            "filtered_ports": [{"port": 22, "service": "ssh", "latency_ms": None}],
        },
    }
    txt = format_text([res], use_color=False)
    assert "[nginx/1.24.0]" in txt
    assert "Filtered Ports (1):" in txt

    j = json.loads(format_json([res]))
    assert j["filtered_ports"][0]["port"] == 22

    rows = list(csv.reader(io.StringIO(format_csv([res]))))
    assert any(r[1] == "22" and r[2] == "FILTERED" for r in rows[1:])

    root = ET.fromstring(format_xml([res]))
    assert root.find("open_ports/port").attrib["version"] == "nginx/1.24.0"
    assert root.find("filtered_ports/port").attrib["number"] == "22"
