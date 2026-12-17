"""The one shared MongoDB client, and a ping to check the connection."""

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from core.config import get_settings

_client: AsyncMongoClient | None = None


def get_client() -> AsyncMongoClient:
    """Return the shared client, creating it on first use.

    Creating the client does not connect yet. The driver connects when the
    first command runs, and keeps a pool of connections for reuse after that.
    """
    global _client
    if _client is None:
        uri = get_settings().mongodb_uri
        if uri is None:
            raise RuntimeError(
                "MONGODB_URI is not set. Copy .env.example to .env in the repo root "
                "and add your Atlas connection string."
            )
        _client = AsyncMongoClient(
            uri.get_secret_value(),
            appname="cognit",  # shows up in Atlas logs, so we can tell our connections apart
            serverSelectionTimeoutMS=5000,  # give up after 5 s instead of the default 30 s
        )
    return _client


def get_database() -> AsyncDatabase:
    return get_client()[get_settings().mongodb_database]


async def ping() -> None:
    """Ask the server to answer. Raises if it cannot be reached."""
    await get_client().admin.command("ping")


async def close_client() -> None:
    """Close the pool (on app shutdown). The next get_client() makes a new one."""
    global _client
    if _client is not None:
        await _client.close()
        _client = None
