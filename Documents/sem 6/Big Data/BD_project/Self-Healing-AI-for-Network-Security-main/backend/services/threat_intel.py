"""
services/threat_intel.py
========================
Threat Intelligence service integrating VirusTotal and AbuseIPDB.
"""
import logging
from typing import Dict, Any, Optional
import httpx
from backend.core.config import settings

logger = logging.getLogger(__name__)


async def check_virustotal(ip: str) -> Dict[str, Any]:
    """Query VirusTotal for IP reputation."""
    if not settings.VIRUSTOTAL_API_KEY or settings.VIRUSTOTAL_API_KEY.startswith("your_"):
        return {"source": "virustotal", "available": False, "message": "API key not configured"}

    url = f"https://www.virustotal.com/api/v3/ip_addresses/{ip}"
    headers = {"x-apikey": settings.VIRUSTOTAL_API_KEY}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            data  = resp.json()
            attrs = data.get("data", {}).get("attributes", {})
            stats = attrs.get("last_analysis_stats", {})
            return {
                "source":     "virustotal",
                "available":  True,
                "ip":         ip,
                "malicious":  stats.get("malicious", 0),
                "suspicious": stats.get("suspicious", 0),
                "harmless":   stats.get("harmless", 0),
                "undetected": stats.get("undetected", 0),
                "reputation": attrs.get("reputation", 0),
                "country":    attrs.get("country", ""),
                "asn":        attrs.get("asn", ""),
                "as_owner":   attrs.get("as_owner", ""),
            }
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            return {"source": "virustotal", "available": True, "ip": ip,
                    "malicious": 0, "suspicious": 0, "harmless": 0, "undetected": 0,
                    "reputation": 0, "note": "IP not found in VirusTotal database"}
        logger.error("VirusTotal query failed for %s: %s", ip, exc)
        return {"source": "virustotal", "available": False, "error": str(exc)}
    except Exception as exc:
        logger.error("VirusTotal query failed for %s: %s", ip, exc)
        return {"source": "virustotal", "available": False, "error": str(exc)}


async def check_abuseipdb(ip: str) -> Dict[str, Any]:
    """Query AbuseIPDB for IP abuse reports."""
    if not settings.ABUSEIPDB_API_KEY or settings.ABUSEIPDB_API_KEY.startswith("your_"):
        return {"source": "abuseipdb", "available": False, "message": "API key not configured"}

    url = "https://api.abuseipdb.com/api/v2/check"
    headers = {"Key": settings.ABUSEIPDB_API_KEY, "Accept": "application/json"}
    params  = {"ipAddress": ip, "maxAgeInDays": 90, "verbose": True}

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url, headers=headers, params=params)
            resp.raise_for_status()
            data = resp.json().get("data", {})
            return {
                "source":                  "abuseipdb",
                "available":               True,
                "ip":                      ip,
                # Use the field name the frontend expects
                "abuse_confidence_score":  data.get("abuseConfidenceScore", 0),
                "abuse_score":             data.get("abuseConfidenceScore", 0),
                "total_reports":           data.get("totalReports", 0),
                "country_code":            data.get("countryCode", ""),
                "isp":                     data.get("isp", ""),
                "domain":                  data.get("domain", ""),
                "usage_type":              data.get("usageType", ""),
                "is_public":               data.get("isPublic", True),
                "is_whitelisted":          data.get("isWhitelisted", False),
                "last_reported":           data.get("lastReportedAt", ""),
            }
    except Exception as exc:
        logger.error("AbuseIPDB query failed for %s: %s", ip, exc)
        return {"source": "abuseipdb", "available": False, "error": str(exc)}


async def full_threat_check(ip: str) -> Dict[str, Any]:
    """Run both VirusTotal and AbuseIPDB checks and compute a combined threat score."""
    vt = await check_virustotal(ip)
    ab = await check_abuseipdb(ip)

    # Compute combined threat score 0–100
    score = 0
    if vt.get("available"):
        score += min(vt.get("malicious", 0) * 5, 50)
        if vt.get("reputation", 0) < -10:
            score += min(abs(vt.get("reputation", 0)) // 5, 20)
    if ab.get("available"):
        abuse = ab.get("abuse_confidence_score", ab.get("abuse_score", 0))
        score += min(abuse * 0.5, 50)

    score = min(int(score), 100)
    is_malicious = (
        score >= 30
        or vt.get("malicious", 0) > 2
        or ab.get("abuse_confidence_score", ab.get("abuse_score", 0)) > 25
    )

    return {
        "ip":           ip,
        "threat_score": score,
        "is_malicious": is_malicious,
        "virustotal":   vt,
        "abuseipdb":    ab,
    }
