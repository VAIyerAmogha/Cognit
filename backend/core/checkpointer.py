"""MongoDBSaver owns a synchronous pool; async methods use its executor."""
import asyncio
from contextlib import asynccontextmanager
from pymongo import MongoClient
from langgraph.checkpoint.mongodb import MongoDBSaver
from core.config import get_settings

DATABASE = 'cognit_spike'
COLLECTIONS = ('checkpoints', 'checkpoint_writes')

@asynccontextmanager
async def open_checkpointer():
    uri = get_settings().mongodb_uri
    if uri is None:
        raise RuntimeError('MONGODB_URI is not set')
    client = MongoClient(uri.get_secret_value(), serverSelectionTimeoutMS=5000)
    try:
        saver = await asyncio.to_thread(MongoDBSaver, client, db_name=DATABASE)
        yield saver
    finally:
        await asyncio.to_thread(client.close)
