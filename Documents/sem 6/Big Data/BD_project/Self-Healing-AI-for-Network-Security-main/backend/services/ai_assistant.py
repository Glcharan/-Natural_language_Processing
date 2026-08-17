"""
services/ai_assistant.py
========================
AI Security Assistant using OpenAI-compatible API.
Explains attacks, generates incident reports, and suggests remediation.
"""
import logging
from typing import AsyncGenerator, Optional
import httpx
from backend.core.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert cybersecurity AI assistant integrated into an 
enterprise SOC (Security Operations Centre) dashboard. You help security analysts by:
- Explaining detected network attacks in clear, technical language
- Providing remediation steps and mitigation strategies
- Generating structured incident reports
- Analysing threat patterns and suggesting defensive measures
- Explaining why the AI model flagged specific traffic as malicious

Always be precise, professional, and actionable. Format responses with clear sections."""


async def chat(
    user_message: str,
    context: Optional[dict] = None,
) -> str:
    """Send a message to the AI assistant and return the response."""
    if not settings.OPENAI_API_KEY:
        return _fallback_response(user_message, context)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if context:
        ctx_str = "\n".join(f"{k}: {v}" for k, v in context.items())
        messages.append({
            "role": "user",
            "content": f"Context from the SOC dashboard:\n{ctx_str}\n\nQuestion: {user_message}"
        })
    else:
        messages.append({"role": "user", "content": user_message})

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{settings.OPENAI_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model":       settings.OPENAI_MODEL,
                    "messages":    messages,
                    "max_tokens":  800,
                    "temperature": 0.3,
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        logger.error("AI assistant error: %s", exc)
        return _fallback_response(user_message, context)


def _fallback_response(message: str, context: Optional[dict]) -> str:
    """Rule-based fallback when OpenAI API is unavailable."""
    msg_lower = message.lower()

    if "ddos" in msg_lower:
        return (
            "**DDoS Attack Detected**\n\n"
            "A Distributed Denial of Service attack floods your network with traffic "
            "from multiple sources to exhaust resources.\n\n"
            "**Immediate Actions:**\n"
            "1. Block source IPs at the firewall\n"
            "2. Enable rate limiting on affected services\n"
            "3. Contact your ISP for upstream filtering\n"
            "4. Activate DDoS mitigation service (Cloudflare, AWS Shield)\n\n"
            "**Long-term Mitigation:**\n"
            "- Implement traffic scrubbing\n"
            "- Configure BGP blackholing\n"
            "- Deploy anycast network diffusion"
        )
    elif "portscan" in msg_lower or "port scan" in msg_lower:
        return (
            "**Port Scan Detected**\n\n"
            "An attacker is probing your network to discover open ports and services.\n\n"
            "**Immediate Actions:**\n"
            "1. Block the scanning IP immediately\n"
            "2. Review firewall rules for unnecessary open ports\n"
            "3. Enable port scan detection in IDS/IPS\n\n"
            "**Mitigation:**\n"
            "- Implement port knocking\n"
            "- Use a honeypot to detect and track scanners\n"
            "- Enable stealth mode on firewall"
        )
    elif "brute" in msg_lower or "patator" in msg_lower:
        return (
            "**Brute Force Attack Detected**\n\n"
            "Repeated login attempts detected from a single source.\n\n"
            "**Immediate Actions:**\n"
            "1. Block the attacking IP\n"
            "2. Lock affected accounts temporarily\n"
            "3. Enable multi-factor authentication\n\n"
            "**Mitigation:**\n"
            "- Implement account lockout policies\n"
            "- Use CAPTCHA on login forms\n"
            "- Deploy fail2ban or equivalent"
        )
    elif "web attack" in msg_lower or "sql" in msg_lower or "xss" in msg_lower:
        return (
            "**Web Attack Detected**\n\n"
            "Malicious web requests detected (SQL Injection / XSS / Brute Force).\n\n"
            "**Immediate Actions:**\n"
            "1. Block the attacking IP at WAF\n"
            "2. Review web application logs\n"
            "3. Check for successful exploitation\n\n"
            "**Mitigation:**\n"
            "- Deploy Web Application Firewall (WAF)\n"
            "- Implement input validation and parameterised queries\n"
            "- Enable Content Security Policy (CSP)"
        )
    elif "infiltration" in msg_lower:
        return (
            "**Network Infiltration Detected**\n\n"
            "An attacker has potentially gained access to your internal network.\n\n"
            "**CRITICAL - Immediate Actions:**\n"
            "1. Isolate affected systems immediately\n"
            "2. Block all traffic from/to suspicious IPs\n"
            "3. Initiate incident response procedure\n"
            "4. Preserve forensic evidence\n\n"
            "**Investigation Steps:**\n"
            "- Review all authentication logs\n"
            "- Check for lateral movement\n"
            "- Scan for malware and backdoors"
        )
    else:
        return (
            "**Security Analysis**\n\n"
            f"I've analysed your query: '{message}'\n\n"
            "The AI system is monitoring your network in real-time. "
            "All detected threats are automatically logged and self-healing actions "
            "are triggered based on threat severity.\n\n"
            "**Configure OpenAI API key** in your .env file for advanced AI-powered "
            "analysis and incident report generation."
        )


async def generate_incident_report(alert: dict) -> str:
    """Generate a structured incident report for a detected attack."""
    prompt = f"""Generate a professional cybersecurity incident report for the following alert:

Attack Type: {alert.get('attack_type', 'Unknown')}
Source IP: {alert.get('source_ip', 'Unknown')}
Destination IP: {alert.get('dest_ip', 'Unknown')}
Severity: {alert.get('severity', 'Unknown')}
Confidence: {alert.get('confidence', 0):.1%}
Timestamp: {alert.get('timestamp', 'Unknown')}
Is Zero-Day Anomaly: {alert.get('is_anomaly', False)}

Include: Executive Summary, Technical Details, Impact Assessment, 
Immediate Response Actions, Long-term Recommendations."""

    return await chat(prompt)
