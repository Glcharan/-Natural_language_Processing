"""
alerts/alert_manager.py
=======================
Dispatches security alerts via Email only.
"""
import asyncio
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any

from backend.core.config import settings

logger = logging.getLogger(__name__)


class AlertManager:
    """Synchronous alert dispatcher."""

    def dispatch_sync(self, alert: Dict[str, Any]):
        """Fire-and-forget alert dispatch."""
        try:
            self._send_email_sync(alert)
        except Exception as exc:
            logger.error("Email alert failed: %s", exc)
        try:
            self._store_alert_sync(alert)
        except Exception as exc:
            logger.error("Alert store failed: %s", exc)

    def _send_email_sync(self, alert: Dict[str, Any]):
        if not all([settings.SMTP_USER, settings.SMTP_PASSWORD, settings.ALERT_EMAIL_TO]):
            return

        severity = alert.get("severity", "MEDIUM")
        if severity not in ["CRITICAL", "HIGH"]:
            return  # Only email for high-severity alerts

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"[{severity}] Cyber Alert: {alert.get('attack_type', 'Unknown')} Detected"
        msg["From"]    = f"CyberDefense SOC <{settings.SMTP_USER}>"
        msg["To"]      = settings.ALERT_EMAIL_TO

        html = f"""
        <html><body style="font-family:Arial;background:#0d1117;color:#c9d1d9;padding:20px">
        <div style="max-width:600px;margin:auto;background:#161b22;border-radius:10px;padding:20px;
                    border-left:5px solid {'#ff4b4b' if severity=='CRITICAL' else '#ff8c00'}">
          <h2 style="color:{'#ff4b4b' if severity=='CRITICAL' else '#ff8c00'}">
            {severity} Security Alert
          </h2>
          <table style="width:100%;border-collapse:collapse">
            <tr><td style="padding:8px;color:#8b949e">Attack Type</td>
                <td style="padding:8px;color:#58a6ff">{alert.get('attack_type','Unknown')}</td></tr>
            <tr><td style="padding:8px;color:#8b949e">Source IP</td>
                <td style="padding:8px">{alert.get('source_ip','N/A')}</td></tr>
            <tr><td style="padding:8px;color:#8b949e">Target IP</td>
                <td style="padding:8px">{alert.get('dest_ip','N/A')}</td></tr>
            <tr><td style="padding:8px;color:#8b949e">Confidence</td>
                <td style="padding:8px">{alert.get('confidence',0):.1%}</td></tr>
            <tr><td style="padding:8px;color:#8b949e">Zero-Day</td>
                <td style="padding:8px">{alert.get('is_anomaly',False)}</td></tr>
            <tr><td style="padding:8px;color:#8b949e">Timestamp</td>
                <td style="padding:8px">{alert.get('timestamp','')[:19]}</td></tr>
          </table>
          <p style="color:#8b949e;font-size:12px;margin-top:20px">
            Autonomous Self-Healing AI Cyber Defense System
          </p>
        </div></body></html>
        """
        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USER, settings.ALERT_EMAIL_TO, msg.as_string())
        logger.info("Email alert sent for %s", alert.get("attack_type"))

    def _store_alert_sync(self, alert: Dict[str, Any]):
        try:
            from pymongo import MongoClient
            client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=2000)
            db = client[settings.MONGO_DB]
            db["alerts"].insert_one(alert)
            client.close()
        except Exception as exc:
            logger.error("Alert store failed: %s", exc)


class AsyncAlertManager:
    """Async alert dispatcher (used from FastAPI)."""

    async def dispatch(self, alert: Dict[str, Any]):
        loop = asyncio.get_event_loop()
        mgr = AlertManager()
        await loop.run_in_executor(None, mgr.dispatch_sync, alert)
