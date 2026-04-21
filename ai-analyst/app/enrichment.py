"""IP + hash enrichment via VirusTotal / AbuseIPDB (optional)."""
import ipaddress
import logging
import os

import requests

log = logging.getLogger(__name__)

VT_KEY = os.environ.get("VIRUSTOTAL_API_KEY", "")
ABUSE_KEY = os.environ.get("ABUSEIPDB_API_KEY", "")


def _is_private(ip):
    try:
        return ipaddress.ip_address(ip).is_private
    except ValueError:
        return True


def enrich_ip(ip):
    out = {"ip": ip, "private": _is_private(ip)}
    if out["private"]:
        return out

    if ABUSE_KEY:
        try:
            r = requests.get(
                "https://api.abuseipdb.com/api/v2/check",
                params={"ipAddress": ip, "maxAgeInDays": 90},
                headers={"Key": ABUSE_KEY, "Accept": "application/json"},
                timeout=10,
            )
            if r.ok:
                d = r.json().get("data", {})
                out["abuseipdb"] = {
                    "score": d.get("abuseConfidenceScore"),
                    "country": d.get("countryCode"),
                    "isp": d.get("isp"),
                    "total_reports": d.get("totalReports"),
                }
        except requests.RequestException as e:
            log.warning("abuseipdb lookup failed: %s", e)

    if VT_KEY:
        try:
            r = requests.get(
                f"https://www.virustotal.com/api/v3/ip_addresses/{ip}",
                headers={"x-apikey": VT_KEY},
                timeout=10,
            )
            if r.ok:
                stats = r.json().get("data", {}).get("attributes", {}).get(
                    "last_analysis_stats", {}
                )
                out["virustotal"] = stats
        except requests.RequestException as e:
            log.warning("virustotal IP lookup failed: %s", e)

    return out


def enrich_hash(file_hash):
    out = {"hash": file_hash}
    if not VT_KEY:
        return out
    try:
        r = requests.get(
            f"https://www.virustotal.com/api/v3/files/{file_hash}",
            headers={"x-apikey": VT_KEY},
            timeout=10,
        )
        if r.ok:
            stats = r.json().get("data", {}).get("attributes", {}).get(
                "last_analysis_stats", {}
            )
            out["virustotal"] = stats
        elif r.status_code == 404:
            out["virustotal"] = "unknown_hash"
    except requests.RequestException as e:
        log.warning("virustotal hash lookup failed: %s", e)
    return out
