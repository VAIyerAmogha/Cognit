"""Durable LLM cache implementations and content-addressed raw HTML storage."""

import asyncio
import gzip
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Hashable, Protocol

from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from db.records import LLMCacheEntry
from db.storage import get_record


class LLMCache(Protocol):
    @property
    def scope(self) -> Hashable: ...

    async def get(self, key: str) -> LLMCacheEntry | None: ...

    async def put(self, entry: LLMCacheEntry) -> None: ...


class MongoLLMCache:
    def __init__(self, database: AsyncDatabase) -> None:
        self.database = database

    @property
    def scope(self) -> Hashable:
        return type(self), id(self.database.client), self.database.name

    async def get(self, key: str) -> LLMCacheEntry | None:
        return await get_record(self.database, LLMCacheEntry, key)

    async def put(self, entry: LLMCacheEntry) -> None:
        try:
            await self.database[entry.collection].update_one(
                {"_id": entry.id}, {"$setOnInsert": entry.model_dump(by_alias=True)}, upsert=True,
            )
        except DuplicateKeyError:
            # _id is the only unique index. A concurrent process filled the same entry.
            pass


def digest_path(root: Path, digest: str, suffix: str) -> Path:
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("Expected a SHA-256 hex digest")
    return root / f"{digest}{suffix}"


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(data)
            handle.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


class LocalLLMCache:
    def __init__(self, directory: Path) -> None:
        self.directory = directory.resolve()

    @property
    def scope(self) -> Hashable:
        return type(self), self.directory

    async def get(self, key: str) -> LLMCacheEntry | None:
        path = digest_path(self.directory, key, ".json")
        try:
            payload = await asyncio.to_thread(path.read_bytes)
        except FileNotFoundError:
            return None
        return LLMCacheEntry.model_validate_json(payload)

    async def put(self, entry: LLMCacheEntry) -> None:
        path = digest_path(self.directory, entry.id, ".json")
        await asyncio.to_thread(atomic_write, path, entry.model_dump_json().encode())


class RawHTMLStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def put(self, html: bytes) -> str:
        digest = hashlib.sha256(html).hexdigest()
        path = digest_path(self.directory, digest, ".html.gz")
        if not path.is_file():
            atomic_write(path, gzip.compress(html, mtime=0))
        return digest

    def get(self, digest: str) -> bytes:
        return gzip.decompress(digest_path(self.directory, digest, ".html.gz").read_bytes())
