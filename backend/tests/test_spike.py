import asyncio
import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from core.graphs import spike
from core.state import Competitors, Summary

def test_pause_and_edit(monkeypatch):
    calls = []
    async def fake(messages, *, output_type, usage_callback):
        calls.append(messages)
        usage_callback({'input_tokens': 100, 'output_tokens': 50, 'estimated_cost_usd': 0.000035})
        return Competitors(competitors=['A','B','C']) if output_type is Competitors else Summary(summary='Edited competitor')
    monkeypatch.setattr(spike, 'complete', fake)
    async def run():
        saver = InMemorySaver()
        cfg = {'configurable': {'thread_id': 'test'}}
        graph = spike.build_graph(saver)
        result = await graph.ainvoke({'idea':'notes','as_of':'now','cost_so_far':0.0},cfg)
        assert result['__interrupt__'] and len(calls) == 1
        graph = spike.build_graph(saver)
        result = await graph.ainvoke(Command(resume=['Edited competitor']),cfg)
        assert result['edited_list'] == ['Edited competitor']
        assert 'Edited competitor' in calls[1][-1]['content']
        assert result['cost_so_far'] > 0
        assert not (await graph.aget_state(cfg)).next
        with pytest.raises(ValueError, match='budget'):
            await spike.draft({'idea':'notes','cost_so_far':1})
        assert len(calls) == 2
    asyncio.run(run())
