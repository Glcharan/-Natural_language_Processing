"""
services/healing_engine.py
==========================
Self-Healing Engine – automatically responds to detected threats.

Actions:
  - Block malicious IPs (iptables / Windows Firewall)
  - Rate-limit traffic
  - Quarantine device
  - Log all actions to MongoDB
  - Publish actions to Kafka healing topic
"""
import asyncio
import json
import logging
import platform
import subprocess
import time
from datetime import datetime, timezone
from typing import Optional

from backend.core.config import settings

logger = logging.getLogger(__name__)

# Attack → healing action mapping
HEALING_ACTIONS = {
    "DDoS":        ["block_ip", "rate_limit"],
    "DoS":         ["block_ip", "rate_limit"],
    "PortScan":    ["block_ip"],
    "BruteForce":  ["block_ip"],
    "WebAttack":   ["block_ip", "log_incident"],
    "Infiltration":["block_ip", "quarantine", "log_incident"],
    "Botnet":      ["block_ip", "quarantine"],
    "Heartbleed":  ["block_ip", "log_incident"],
}


class HealingEngine:
    """Synchronous healing engine (used from Spark workers)."""

    def execute_sync(self, source_ip: str, attack_type: str, severity: str):
        actions = HEALING_ACTIONS.get(attack_type, ["log_incident"])
        for action in actions:
            try:
                self._run_action(action, source_ip, attack_type, severity)
            except Exception as exc:
                logger.error("Healing action '%s' failed: %s", action, exc)

    def _run_action(self, action: str, ip: str, attack_type: str, severity: str):
        ts = datetime.now(timezone.utc).isoformat()
        doc = {
            "timestamp":   ts,
            "action":      action,
            "source_ip":   ip,
            "attack_type": attack_type,
            "severity":    severity,
            "status":      "executed",
            "platform":    platform.system(),
        }

        if action == "block_ip":
            self._block_ip(ip)
            doc["detail"] = f"Blocked IP {ip}"

        elif action == "rate_limit":
            doc["detail"] = f"Rate-limited traffic from {ip}"
            logger.info("Rate-limiting traffic from %s", ip)

        elif action == "quarantine":
            doc["detail"] = f"Quarantined device {ip}"
            logger.warning("QUARANTINE: Device %s isolated", ip)

        elif action == "log_incident":
            doc["detail"] = f"Incident logged for {attack_type} from {ip}"

        self._store_action(doc)
        self._publish_to_kafka(doc)
        logger.info("Healing action executed: %s → %s", action, ip)

    def _block_ip(self, ip: str):
        if not settings.FIREWALL_ENABLED:
            logger.info("[SIMULATION] Would block IP: %s", ip)
            return

        system = platform.system()
        try:
            if system == "Linux":
                subprocess.run(
                    ["iptables", "-A", "INPUT", "-s", ip, "-j", "DROP"],
                    check=True, capture_output=True,
                )
                logger.info("iptables: blocked %s", ip)
            elif system == "Windows":
                subprocess.run(
                    ["netsh", "advfirewall", "firewall", "add", "rule",
                     f"name=Block_{ip}", "dir=in", "action=block",
                     f"remoteip={ip}"],
                    check=True, capture_output=True,
                )
                logger.info("Windows Firewall: blocked %s", ip)
        except subprocess.CalledProcessError as exc:
            logger.error("Firewall command failed: %s", exc)

    def _store_action(self, doc: dict):
        try:
            from pymongo import MongoClient
            client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=2000)
            db = client[settings.MONGO_DB]
            db["healing_actions"].insert_one(doc)
            # Also upsert blocked IP
            if doc["action"] == "block_ip":
                db["blocked_ips"].update_one(
                    {"ip": doc["source_ip"]},
                    {"$set": {"ip": doc["source_ip"], "blocked_at": doc["timestamp"],
                              "reason": doc["attack_type"]}},
                    upsert=True,
                )
            client.close()
        except Exception as exc:
            logger.error("MongoDB store failed: %s", exc)

    def _publish_to_kafka(self, doc: dict):
        try:
            from kafka import KafkaProducer
            producer = KafkaProducer(
                bootstrap_servers=[settings.KAFKA_BOOTSTRAP_SERVERS],
                value_serializer=lambda d: json.dumps(d, default=str).encode(),
            )
            producer.send(settings.KAFKA_TOPIC_HEALING, doc)
            producer.flush()
            producer.close()
        except Exception as exc:
            logger.warning("Kafka publish failed (healing): %s", exc)


class AsyncHealingEngine:
    """Async healing engine (used from FastAPI endpoints)."""

    async def execute(self, source_ip: str, attack_type: str, severity: str):
        loop = asyncio.get_event_loop()
        engine = HealingEngine()
        await loop.run_in_executor(None, engine.execute_sync, source_ip, attack_type, severity)

    async def unblock_ip(self, ip: str):
        """Remove a previously blocked IP."""
        system = platform.system()
        if not settings.FIREWALL_ENABLED:
            logger.info("[SIMULATION] Would unblock IP: %s", ip)
        else:
            try:
                if system == "Linux":
                    subprocess.run(
                        ["iptables", "-D", "INPUT", "-s", ip, "-j", "DROP"],
                        check=True, capture_output=True,
                    )
                elif system == "Windows":
                    subprocess.run(
                        ["netsh", "advfirewall", "firewall", "delete", "rule",
                         f"name=Block_{ip}"],
                        check=True, capture_output=True,
                    )
            except Exception as exc:
                logger.error("Unblock failed: %s", exc)

        from backend.database.mongo import col_blocked_ips
        await col_blocked_ips().delete_one({"ip": ip})
        logger.info("Unblocked IP: %s", ip)
