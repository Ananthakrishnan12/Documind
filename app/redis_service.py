
import json
import redis

from app.config import settings

redis_client = redis.Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=3,
    socket_timeout=3
)


def check_redis_connection():
    try:
        return redis_client.ping()
    except redis.RedisError:
        return False


def set_document_status(document_id: str, status: str, message: str = ""):
    data = {
        "document_id": document_id,
        "status": status,
        "message": message
    }

    redis_client.setex(
        f"document:{document_id}:status",
        settings.redis_ttl,
        json.dumps(data)
    )


def get_document_status(document_id: str):
    data = redis_client.get(f"document:{document_id}:status")
    return json.loads(data) if data else None


def cache_document_result(document_id: str, result: dict):
    redis_client.setex(
        f"document:{document_id}:result",
        settings.redis_ttl,
        json.dumps(result, default=str)
    )


def get_cached_document_result(document_id: str):
    data = redis_client.get(f"document:{document_id}:result")
    return json.loads(data) if data else None


def delete_document_cache(document_id: str):
    redis_client.delete(
        f"document:{document_id}:status",
        f"document:{document_id}:result"
    )


def set_batch_metadata(batch_id: str, documents: list[dict]):
    """Store batch metadata and its document entries in Redis."""
    data = {
        "batch_id": batch_id,
        "total": len(documents),
        "documents": documents
    }

    redis_client.setex(
        f"batch:{batch_id}:meta",
        settings.redis_ttl,
        json.dumps(data)
    )


def get_batch_metadata(batch_id: str):
    """Retrieve batch metadata from Redis."""
    data = redis_client.get(f"batch:{batch_id}:meta")
    return json.loads(data) if data else None
