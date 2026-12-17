"""MongoDB collection setup and typed record access."""

from collections.abc import Mapping
from datetime import datetime
from typing import Any, TypeVar

from pymongo import ASCENDING, DESCENDING, IndexModel
from pymongo.asynchronous.database import AsyncDatabase

from db.client import close_client, get_database
from db.records import ArchiveIndex, PageText, Record, SearchResult

T = TypeVar("T", bound=Record)

INDEXES = {
    "competitors": [
        IndexModel("canonical_key", unique=True),
        IndexModel("domain"),
        IndexModel("former_domains"),
    ],
    "project_competitors": [
        IndexModel([("project_id", ASCENDING), ("competitor_id", ASCENDING)], unique=True),
        IndexModel("competitor_id"),
    ],
    "pricing_observations": [
        IndexModel([("competitor_id", ASCENDING), ("captured_at", DESCENDING)]),
        IndexModel("snapshot_id"),
        IndexModel("tier_set_id"),
    ],
    "pricing_tier_sets": [IndexModel([("competitor_id", ASCENDING), ("fingerprint", ASCENDING)], unique=True)],
    "pricing_tiers": [IndexModel("tier_set_id")],
    "snapshots": [
        IndexModel([("url", ASCENDING), ("source", ASCENDING), ("captured_at", DESCENDING)]),
        IndexModel([("competitor_id", ASCENDING), ("page_type", ASCENDING), ("captured_at", DESCENDING)]),
    ],
    "runs": [
        IndexModel([("project_id", ASCENDING), ("started_at", DESCENDING)]),
        IndexModel("corpus_version_id"),
    ],
    "pages": [
        IndexModel([("url", ASCENDING), ("captured_at", DESCENDING), ("content_hash", ASCENDING)], unique=True),
    ],
    "search_results": [IndexModel([("request_hash", ASCENDING), ("captured_at", DESCENDING)])],
    "wayback_index": [IndexModel([("request_hash", ASCENDING), ("captured_at", DESCENDING)])],
    "corpus_versions": [IndexModel([("market", ASCENDING), ("version", ASCENDING)], unique=True)],
    "corpus_pages": [
        IndexModel([("corpus_version_id", ASCENDING), ("snapshot_id", ASCENDING)], unique=True),
        IndexModel([("corpus_version_id", ASCENDING), ("url", ASCENDING), ("captured_at", DESCENDING)]),
    ],
}


async def ensure_indexes(database: AsyncDatabase) -> None:
    """Idempotent setup. Projects and LLM entries use MongoDB's default _id index."""
    for name, indexes in INDEXES.items():
        await database[name].create_indexes(indexes)


async def insert_record(database: AsyncDatabase, record: Record) -> None:
    await database[record.collection].insert_one(record.model_dump(by_alias=True))


async def get_record(database: AsyncDatabase, record_type: type[T], record_id: str) -> T | None:
    return await find_record(database, record_type, {"_id": record_id})


async def find_record(
    database: AsyncDatabase,
    record_type: type[T],
    query: Mapping[str, Any],
    *,
    sort: list[tuple[str, int]] | None = None,
) -> T | None:
    # BSON datetimes do not store a timezone. Restore their UTC offset on decoding.
    collection = database[record_type.collection].with_options(
        codec_options=database.codec_options.with_options(tz_aware=True)
    )
    document = await collection.find_one(query, sort=sort)
    return record_type.model_validate(document) if document is not None else None


async def get_cached_search(database: AsyncDatabase, request_hash: str) -> SearchResult | None:
    return await find_record(database, SearchResult, {"request_hash": request_hash},
                             sort=[("captured_at", DESCENDING)])


async def get_cached_page(
    database: AsyncDatabase, url: str, captured_at: datetime, content_hash: str,
) -> PageText | None:
    return await find_record(database, PageText, {
        "url": url, "captured_at": captured_at, "content_hash": content_hash,
    })


async def get_cached_archive_index(database: AsyncDatabase, request_hash: str) -> ArchiveIndex | None:
    return await find_record(database, ArchiveIndex, {"request_hash": request_hash},
                             sort=[("captured_at", DESCENDING)])


async def main() -> None:
    try:
        await ensure_indexes(get_database())
        print("Cognit MongoDB indexes ready")
    finally:
        await close_client()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
