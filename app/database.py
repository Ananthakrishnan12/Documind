from datetime import datetime, timezone
import threading

from pymongo import MongoClient, DESCENDING
from pymongo.errors import PyMongoError

from app.config import settings


_client = None
_collection = None
_collection_lock = threading.Lock()


def get_collection():

    global _client, _collection

    if _collection is None:
        with _collection_lock:
            if _collection is None:
                client = MongoClient(
                    settings.mongodb_uri,
                    serverSelectionTimeoutMS=5000
                )

                database = client[settings.mongodb_database]

                collection = database["documents"]

                collection.create_index(
                    "document_id",
                    unique=True
                )

                collection.create_index("created_at")

                _client = client
                _collection = collection

    return _collection


def save_result(result: dict):

    document = dict(result)

    document["created_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    try:

        get_collection().update_one(
            {"document_id": document["document_id"]},
            {"$set": document},
            upsert=True
        )

    except PyMongoError as exc:

        raise RuntimeError(
            f"MongoDB save failed: {exc}"
        ) from exc


def get_result(document_id: str):

    try:

        return get_collection().find_one(
            {"document_id": document_id},
            {"_id": 0}
        )

    except PyMongoError as exc:

        raise RuntimeError(
            f"MongoDB read failed: {exc}"
        ) from exc


def list_results():

    try:

        cursor = get_collection().find(
            {},
            {
                "_id": 0,
                "raw_text": 0
            }
        ).sort(
            "created_at",
            DESCENDING
        ).limit(100)

        return list(cursor)

    except PyMongoError as exc:

        raise RuntimeError(
            f"MongoDB list failed: {exc}"
        ) from exc