"""
services/packet_sniffer.py
==========================
Real-time packet sniffer using Scapy.
Captures live TCP/IP packets, extracts metadata, and publishes
to Kafka for downstream AI processing.
"""
import json
import logging
import time
import threading
from datetime import datetime, timezone
from typing import Callable, Optional

from backend.core.config import settings

logger = logging.getLogger(__name__)

_sniffer_thread: Optional[threading.Thread] = None
_running = False


def _packet_to_dict(packet) -> Optional[dict]:
    """Extract metadata from a Scapy packet."""
    try:
        from scapy.layers.inet import IP, TCP, UDP
        if not packet.haslayer(IP):
            return None

        ip_layer = packet[IP]
        record = {
            "timestamp":      datetime.now(timezone.utc).isoformat(),
            "source_ip":      ip_layer.src,
            "destination_ip": ip_layer.dst,
            "protocol":       ip_layer.proto,
            "ttl":            ip_layer.ttl,
            "length":         len(packet),
        }

        if packet.haslayer(TCP):
            tcp = packet[TCP]
            record.update({
                "src_port":    tcp.sport,
                "dst_port":    tcp.dport,
                "tcp_flags":   str(tcp.flags),
                "seq":         tcp.seq,
                "ack":         tcp.ack,
                "Destination Port": tcp.dport,
            })
        elif packet.haslayer(UDP):
            udp = packet[UDP]
            record.update({
                "src_port":         udp.sport,
                "dst_port":         udp.dport,
                "Destination Port": udp.dport,
            })

        return record
    except Exception as exc:
        logger.debug("Packet parse error: %s", exc)
        return None


def _publish_to_kafka(record: dict):
    try:
        from kafka import KafkaProducer
        producer = KafkaProducer(
            bootstrap_servers=[settings.KAFKA_BOOTSTRAP_SERVERS],
            value_serializer=lambda d: json.dumps(d, default=str).encode(),
        )
        producer.send(settings.KAFKA_TOPIC_PACKETS, record)
        producer.flush()
        producer.close()
    except Exception as exc:
        logger.warning("Kafka publish failed (sniffer): %s", exc)


def start_sniffer(
    interface: Optional[str] = None,
    packet_count: int = 0,
    callback: Optional[Callable] = None,
):
    """
    Start packet sniffing in a background thread.

    Parameters
    ----------
    interface   : Network interface (None = default)
    packet_count: 0 = infinite
    callback    : Optional callback(record: dict) for each captured packet
    """
    global _sniffer_thread, _running

    if _running:
        logger.warning("Sniffer already running.")
        return

    def _sniff():
        global _running
        _running = True
        try:
            from scapy.all import sniff

            def _handle(pkt):
                record = _packet_to_dict(pkt)
                if record:
                    _publish_to_kafka(record)
                    if callback:
                        callback(record)

            logger.info("Starting packet sniffer on interface: %s", interface or "default")
            sniff(
                iface=interface,
                prn=_handle,
                count=packet_count,
                store=False,
                stop_filter=lambda _: not _running,
            )
        except Exception as exc:
            logger.error("Sniffer error: %s", exc)
        finally:
            _running = False

    _sniffer_thread = threading.Thread(target=_sniff, daemon=True)
    _sniffer_thread.start()
    logger.info("Packet sniffer thread started.")


def stop_sniffer():
    global _running
    _running = False
    logger.info("Packet sniffer stopped.")


def is_running() -> bool:
    return _running
