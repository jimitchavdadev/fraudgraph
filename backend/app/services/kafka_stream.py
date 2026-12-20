import json
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)


def publish_transaction_event(topic: str, payload: dict) -> bool:
    """Publish ingested transaction/alert event to Kafka when enabled, without blocking local dev."""
    if not settings.kafka_enabled:
        return False
    try:
        from kafka import KafkaProducer

        producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            request_timeout_ms=2000,
        )
        producer.send(topic, payload)
        producer.flush(timeout=2)
        producer.close()
        return True
    except Exception as exc:
        logger.warning("Kafka publish skipped (%s): %s", topic, exc)
        return False
