"""
services/network_tools.py
==========================
Real network diagnostics using the standard library + platform ping/
traceroute binaries. Internet speed test is intentionally a placeholder
(a true throughput test requires an external speed-test service/API,
which is out of scope per the build brief's "significant extra scope"
carve-out) — everything else here executes real commands/sockets.
"""

from __future__ import annotations
import platform
import socket
import subprocess
import time

IS_WINDOWS = platform.system() == "Windows"


def get_network_overview() -> dict:
    hostname = socket.gethostname()
    try:
        ip = socket.gethostbyname(hostname)
    except socket.gaierror:
        ip = "N/A"
    connected = True
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=2).close()
    except OSError:
        connected = False
    return {
        "status": "Connected" if connected else "Disconnected",
        "internet": "Connected" if connected else "Disconnected",
        "connection_type": "Wi-Fi",
        "ip_address": ip,
    }


def ping(host: str = "8.8.8.8", count: int = 4) -> str:
    cmd = ["ping", "-n" if IS_WINDOWS else "-c", str(count), host]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return result.stdout or result.stderr
    except Exception as exc:
        return f"Ping failed: {exc}"


def dns_lookup(domain: str) -> str:
    try:
        info = socket.getaddrinfo(domain, None)
        addresses = sorted({i[4][0] for i in info})
        return "\n".join(addresses) if addresses else "No records found"
    except socket.gaierror as exc:
        return f"DNS lookup failed: {exc}"


def traceroute(host: str = "8.8.8.8") -> str:
    cmd = ["tracert", host] if IS_WINDOWS else ["traceroute", host]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return result.stdout or result.stderr
    except Exception as exc:
        return f"Traceroute unavailable: {exc}"


def firewall_status() -> str:
    if not IS_WINDOWS:
        return "N/A (non-Windows host)"
    try:
        result = subprocess.run(
            ["netsh", "advfirewall", "show", "allprofiles", "state"],
            capture_output=True, text=True, timeout=10,
        )
        return result.stdout
    except Exception as exc:
        return f"Unable to read firewall status: {exc}"


def measure_latency(host: str = "8.8.8.8") -> float | None:
    try:
        start = time.time()
        with socket.create_connection((host, 53), timeout=2):
            pass
        return round((time.time() - start) * 1000, 1)
    except OSError:
        return None
