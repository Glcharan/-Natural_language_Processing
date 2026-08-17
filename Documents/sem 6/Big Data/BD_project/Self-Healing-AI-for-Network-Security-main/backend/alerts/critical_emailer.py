"""
alerts/critical_emailer.py
==========================
Sends a rich HTML email whenever a CRITICAL severity alert is detected.

Features:
  - Only fires for CRITICAL severity
  - Per-attack-type cooldown (default 5 min) to prevent inbox flooding
  - Async-safe: runs SMTP in a thread executor
  - Beautiful dark-themed HTML email matching the dashboard style
"""
import asyncio
import logging
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any

from backend.core.config import settings

logger = logging.getLogger(__name__)

# Cooldown tracker: attack_type → last sent timestamp (epoch seconds)
_last_sent: Dict[str, float] = {}
COOLDOWN_SECONDS = 50  # 5 minutes per attack type


def _is_on_cooldown(attack_type: str) -> bool:
    import time
    last = _last_sent.get(attack_type, 0)
    return (time.time() - last) < COOLDOWN_SECONDS


def _mark_sent(attack_type: str):
    import time
    _last_sent[attack_type] = time.time()


def _build_html(alert: Dict[str, Any]) -> str:
    attack_type = alert.get("attack_type", "Unknown")
    source_ip   = alert.get("source_ip", "N/A")
    dest_ip     = alert.get("dest_ip", "N/A")
    confidence  = alert.get("confidence", 0)
    is_anomaly  = alert.get("is_anomaly", False)
    timestamp   = alert.get("timestamp", "")[:19].replace("T", " ")
    message     = alert.get("message", "")

    conf_pct = f"{confidence * 100:.1f}%" if isinstance(confidence, float) else str(confidence)
    anomaly_badge = (
        '<span style="background:#ffd70022;border:1px solid #ffd700;color:#ffd700;'
        'padding:2px 8px;border-radius:4px;font-size:12px">⚠ ZERO-DAY ANOMALY</span>'
        if is_anomaly else
        '<span style="color:#8b949e;font-size:12px">No</span>'
    )

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#0d1117;font-family:'Segoe UI',Arial,sans-serif">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#0d1117;padding:30px 0">
    <tr><td align="center">
      <table width="600" cellpadding="0" cellspacing="0"
             style="background:#161b22;border-radius:12px;overflow:hidden;
                    border:1px solid #30363d;box-shadow:0 0 40px rgba(255,51,102,0.15)">

        <!-- Header -->
        <tr>
          <td style="background:linear-gradient(135deg,#1a0a0a,#2d0f0f);
                     padding:28px 32px;border-bottom:2px solid #ff3366">
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td>
                  <div style="font-size:11px;color:#ff336688;letter-spacing:3px;
                               text-transform:uppercase;margin-bottom:6px">
                    ⚠ CRITICAL SECURITY ALERT
                  </div>
                  <div style="font-size:24px;font-weight:700;color:#ff3366;
                               letter-spacing:1px">
                    {attack_type}
                  </div>
                  <div style="font-size:12px;color:#8b949e;margin-top:4px;font-family:monospace">
                    Detected at {timestamp} UTC
                  </div>
                </td>
                <td align="right" valign="top">
                  <div style="background:#ff336622;border:2px solid #ff3366;
                               border-radius:50%;width:56px;height:56px;
                               display:inline-flex;align-items:center;justify-content:center;
                               font-size:28px;line-height:56px;text-align:center">
                    🔴
                  </div>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Alert details -->
        <tr>
          <td style="padding:28px 32px">
            <table width="100%" cellpadding="0" cellspacing="0"
                   style="border-collapse:collapse">

              <tr>
                <td colspan="2" style="padding-bottom:16px">
                  <div style="background:#ff336611;border:1px solid #ff336633;
                               border-radius:8px;padding:12px 16px;
                               color:#ff8888;font-size:13px;line-height:1.5">
                    {message or f"CRITICAL threat detected: {attack_type} from {source_ip}"}
                  </div>
                </td>
              </tr>

              <!-- Row helper macro via repeated HTML -->
              <tr style="border-bottom:1px solid #21262d">
                <td style="padding:12px 0;color:#8b949e;font-size:13px;width:160px">
                  🎯 Attack Type
                </td>
                <td style="padding:12px 0;color:#ff6b6b;font-weight:600;font-size:14px">
                  {attack_type}
                </td>
              </tr>
              <tr style="border-bottom:1px solid #21262d">
                <td style="padding:12px 0;color:#8b949e;font-size:13px">
                  📍 Source IP
                </td>
                <td style="padding:12px 0;color:#58a6ff;font-family:monospace;font-size:14px">
                  {source_ip}
                </td>
              </tr>
              <tr style="border-bottom:1px solid #21262d">
                <td style="padding:12px 0;color:#8b949e;font-size:13px">
                  🎯 Target IP
                </td>
                <td style="padding:12px 0;color:#c9d1d9;font-family:monospace;font-size:14px">
                  {dest_ip}
                </td>
              </tr>
              <tr style="border-bottom:1px solid #21262d">
                <td style="padding:12px 0;color:#8b949e;font-size:13px">
                  📊 Confidence
                </td>
                <td style="padding:12px 0">
                  <span style="background:#238636;color:#3fb950;padding:3px 10px;
                                border-radius:20px;font-size:13px;font-weight:600">
                    {conf_pct}
                  </span>
                </td>
              </tr>
              <tr style="border-bottom:1px solid #21262d">
                <td style="padding:12px 0;color:#8b949e;font-size:13px">
                  ⚠ Zero-Day
                </td>
                <td style="padding:12px 0">{anomaly_badge}</td>
              </tr>
              <tr>
                <td style="padding:12px 0;color:#8b949e;font-size:13px">
                  🕐 Timestamp
                </td>
                <td style="padding:12px 0;color:#c9d1d9;font-family:monospace;font-size:13px">
                  {timestamp} UTC
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Action banner -->
        <tr>
          <td style="padding:0 32px 28px">
            <div style="background:#0d419d22;border:1px solid #1f6feb;border-radius:8px;
                         padding:14px 18px;color:#79c0ff;font-size:13px;line-height:1.6">
              <strong style="color:#58a6ff">Recommended Actions:</strong><br>
              • Immediately investigate traffic from <code style="background:#161b22;
                padding:1px 5px;border-radius:3px">{source_ip}</code><br>
              • Check firewall rules and consider blocking this IP<br>
              • Review related logs in the CyberDefense SOC dashboard<br>
              • Escalate to security team if attack persists
            </div>
          </td>
        </tr>

        <!-- Footer -->
        <tr>
          <td style="background:#0d1117;padding:18px 32px;
                     border-top:1px solid #21262d;text-align:center">
            <div style="color:#484f58;font-size:11px;letter-spacing:1px">
              AUTONOMOUS SELF-HEALING AI CYBER DEFENSE SYSTEM v2.0
            </div>
            <div style="color:#30363d;font-size:10px;margin-top:4px">
              This is an automated security alert. Do not reply to this email.
            </div>
          </td>
        </tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""


def send_critical_email_sync(alert: Dict[str, Any]):
    """Send a CRITICAL alert email synchronously (run in executor)."""
    if not all([settings.SMTP_USER, settings.SMTP_PASSWORD, settings.ALERT_EMAIL_TO]):
        logger.debug("Email not configured — skipping critical alert email.")
        return

    attack_type = alert.get("attack_type", "Unknown")

    if _is_on_cooldown(attack_type):
        logger.debug("Critical email for %s suppressed (cooldown active)", attack_type)
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"🔴 [CRITICAL] {attack_type} Detected — {alert.get('source_ip', 'N/A')}"
        msg["From"]    = f"CyberDefense SOC <{settings.SMTP_USER}>"
        msg["To"]      = settings.ALERT_EMAIL_TO
        msg["X-Priority"] = "1"  # mark as high priority

        # Plain-text fallback
        plain = (
            f"CRITICAL SECURITY ALERT\n\n"
            f"Attack Type : {attack_type}\n"
            f"Source IP   : {alert.get('source_ip', 'N/A')}\n"
            f"Target IP   : {alert.get('dest_ip', 'N/A')}\n"
            f"Confidence  : {alert.get('confidence', 0):.1%}\n"
            f"Zero-Day    : {alert.get('is_anomaly', False)}\n"
            f"Timestamp   : {alert.get('timestamp', '')[:19]} UTC\n\n"
            f"Autonomous Self-Healing AI Cyber Defense System"
        )
        msg.attach(MIMEText(plain, "plain"))
        msg.attach(MIMEText(_build_html(alert), "html"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USER, settings.ALERT_EMAIL_TO, msg.as_string())

        _mark_sent(attack_type)
        logger.info("✅ Critical email sent → %s  [%s from %s]",
                    settings.ALERT_EMAIL_TO, attack_type, alert.get("source_ip"))

    except smtplib.SMTPAuthenticationError:
        logger.error("Email auth failed — check SMTP_USER / SMTP_PASSWORD in .env")
    except smtplib.SMTPException as exc:
        logger.error("SMTP error sending critical alert: %s", exc)
    except Exception as exc:
        logger.error("Unexpected error sending critical email: %s", exc)


async def send_critical_email(alert: Dict[str, Any]):
    """Async wrapper — runs SMTP in a thread so it never blocks the event loop."""
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, send_critical_email_sync, alert)
