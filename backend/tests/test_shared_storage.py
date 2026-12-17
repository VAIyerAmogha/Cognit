import asyncio
from datetime import datetime, timezone
from hashlib import sha256
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from bson import BSON
from langgraph.graph import END, START, StateGraph
from pymongo import AsyncMongoClient

from core import llm
from core.checkpointer import COLLECTIONS, DATABASE, open_checkpointer
from core.config import get_settings
from core.state import ResearchState
from db.cache import MongoLLMCache, RawHTMLStore
from db.records import (
    ArchiveCapture, ArchiveIndex, Competitor, CorpusPage, CorpusVersion, LLMCacheEntry, PageText,
    PricingObservation, PricingTier, PricingTierSet, Project, ProjectCompetitor, Run, SearchResult,
    Snapshot,
)
from db.storage import (
    ensure_indexes, get_cached_archive_index, get_cached_page, get_cached_search, get_record,
    insert_record,
)
from tests.test_shared_llm import Answer, fake_client, reply

settings = get_settings()
needs_atlas = pytest.mark.skipif(settings.mongodb_uri is None, reason="MONGODB_URI not set")


def test_raw_html_store(tmp_path):
    store = RawHTMLStore(tmp_path)
    content = b"<html><h1>Original capture</h1></html>"
    digest = store.put(content)
    assert store.put(content) == digest == sha256(content).hexdigest()
    assert store.get(digest) == content
    path, = tmp_path.iterdir()
    assert path.read_bytes()[:2] == b"\x1f\x8b"
    with pytest.raises(ValueError):
        store.get("../outside")


@pytest.mark.integration
@needs_atlas
def test_atlas_cache_after_client_restart(monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setattr(llm, "configure_tracing", lambda: None)
    prompt_version = f"atlas-cache-test-{uuid4().hex}"
    messages = [{"role": "user", "content": "Return the number forty-two."}]
    options = dict(output_type=Answer, prompt_version=prompt_version, max_completion_tokens=128)
    original = {}
    replayed = {}

    async def populate():
        create = AsyncMock(return_value=reply())
        async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=5000) as mongo:
            database = mongo[settings.mongodb_database]
            result = await llm.complete(messages, **options, client=fake_client(create),
                                        cache=MongoLLMCache(database), usage_callback=original.update)
            assert result.answer == 42
            assert create.await_count == 1
            assert original["estimated_cost_usd"] > 0

    async def restart():
        denied = AsyncMock(side_effect=AssertionError("Groq should not be called"))
        async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=5000) as mongo:
            database = mongo[settings.mongodb_database]
            try:
                result = await llm.complete(messages, **options, client=fake_client(denied),
                                            cache=MongoLLMCache(database), usage_callback=replayed.update)
                assert result.answer == 42
                assert denied.await_count == 0
                assert replayed["cache_hit"]
                assert replayed["estimated_cost_usd"] == 0
                assert replayed["original_usage"] == original["original_usage"]
            finally:
                await database[LLMCacheEntry.collection].delete_one({"prompt_version": prompt_version})

    asyncio.run(populate())
    asyncio.run(restart())
    print("Atlas replay after closing the first client: 0 Groq attempts, $0 additional estimated cost")


@pytest.mark.integration
@needs_atlas
def test_shared_records_and_checkpoint_round_trip():
    captured = datetime(2024, 8, 1, tzinfo=timezone.utc)
    thread_id = uuid4().hex
    url = f"https://{thread_id}.example/pricing"
    page = PageText(url=url, source="wayback", reader="wayback-raw", captured_at=captured,
                    content_hash=sha256(b"Starter USD 12").hexdigest(), text="Starter USD 12")
    project = Project(idea="Small business bookkeeping")
    competitor = Competitor(name="Fixture Ledger", canonical_key=thread_id)
    link = ProjectCompetitor(project_id=project.id, competitor_id=competitor.id, added_by="agent")
    snapshot = Snapshot(
        competitor_id=competitor.id, url=url, source=page.source, reader=page.reader,
        captured_at=captured, page_type="pricing", content_hash=page.content_hash, text_ref=page.id,
    )
    fingerprint = sha256(b"Starter:USD:12").hexdigest()
    tier_set = PricingTierSet(competitor_id=competitor.id, fingerprint=fingerprint,
                              captured_at=captured, source="wayback", snapshot_id=snapshot.id)
    tier = PricingTier(competitor_id=competitor.id, tier_set_id=tier_set.id,
                       tier_name="Starter", price_monthly=12, currency="USD", grounded=True)
    observation = PricingObservation(
        competitor_id=competitor.id, snapshot_id=snapshot.id, url=url, source="wayback",
        captured_at=captured, fingerprint=fingerprint, tier_set_id=tier_set.id,
        quality="high", fetch_region="archive", reader="wayback-raw",
    )
    corpus = CorpusVersion(market=thread_id, as_of=captured, version="1", seed_rule="category archive")
    member = CorpusPage(corpus_version_id=corpus.id, snapshot_id=snapshot.id, url=url, captured_at=captured)
    search_hash = sha256(("search" + url).encode()).hexdigest()
    index_hash = sha256(("archive" + url).encode()).hexdigest()
    search = SearchResult(
        query="bookkeeping", request_hash=search_hash, mode="as_of", as_of=captured,
        corpus_version_id=corpus.id, source="corpus", captured_at=captured,
    )
    archive = ArchiveIndex(url=url, request_hash=index_hash, captured_at=captured,
                           captures=[ArchiveCapture(original_url=url, captured_at=captured)])
    record = Run(
        project_id=project.id, mode="as_of", as_of=captured, stage="complete", corpus_version_id=corpus.id,
        result_ids={"snapshots": [snapshot.id], "observations": [observation.id], "tier_sets": [tier_set.id]},
        cost_usd=0.001, input_tokens=100, output_tokens=50,
    )
    records = (page, project, competitor, link, snapshot, tier_set, tier, observation,
               corpus, member, search, archive, record)

    async def run():
        async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=5000) as mongo:
            database = mongo[settings.mongodb_database]
            await ensure_indexes(database)
            try:
                for item in records:
                    await insert_record(database, item)
                stored_run = await get_record(database, Run, record.id)
                assert stored_run.result_ids == record.result_ids
                stored_snapshot = await get_record(database, Snapshot, stored_run.result_ids["snapshots"][0])
                assert stored_snapshot.text_ref == page.id
                assert stored_snapshot.captured_at == captured
                assert (await get_cached_page(database, url, captured, page.content_hash)).text == page.text
                stored_observation = await get_record(database, PricingObservation, observation.id)
                stored_set = await get_record(database, PricingTierSet, stored_observation.tier_set_id)
                assert stored_set.fingerprint == fingerprint
                assert (await get_record(database, PricingTier, tier.id)).tier_set_id == stored_set.id
                assert (await get_record(database, CorpusPage, member.id)).corpus_version_id == corpus.id
                assert (await get_cached_search(database, search_hash)).id == search.id
                assert (await get_cached_archive_index(database, index_hash)).captures[0].captured_at == captured

                state: ResearchState = {
                    "run_id": record.id, "project_id": project.id, "as_of": captured, "mode": "as_of",
                    "snapshot_ids": [snapshot.id], "tier_set_ids": {competitor.id: tier_set.id},
                    "pricing_page_ids": {competitor.id: page.id}, "input_tokens": 100, "output_tokens": 50,
                    "tokens_so_far": 150, "cost_so_far": record.cost_usd,
                }
                config = {"configurable": {"thread_id": thread_id}}
                graph = StateGraph(ResearchState)
                graph.add_node("persist_ids", lambda _: {"stop_reason": "complete"})
                graph.add_edge(START, "persist_ids")
                graph.add_edge("persist_ids", END)
                async with open_checkpointer() as saver:
                    compiled = graph.compile(saver)
                    await compiled.ainvoke(state, config, durability="sync")
                    persisted = (await compiled.aget_state(config)).values
                    assert persisted == {**state, "stop_reason": "complete"}
                size = 0
                for name in COLLECTIONS:
                    async for document in mongo[DATABASE][name].find({"thread_id": thread_id}):
                        payload = BSON.encode(document)
                        assert page.text.encode() not in payload
                        assert b"choices" not in payload
                        size += len(payload)
                assert 0 < size < 50_000
                print(f"Shared record links and MongoDB graph checkpoint round trip: {size} BSON bytes")
            finally:
                for item in reversed(records):
                    await database[item.collection].delete_one({"_id": item.id})
                for name in COLLECTIONS:
                    await mongo[DATABASE][name].delete_many({"thread_id": thread_id})

    asyncio.run(run())
