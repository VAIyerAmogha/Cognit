"""draft -> review (durable interrupt) -> finish."""
import json
from pathlib import Path
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from core.llm import complete
from core.state import SpikeState, Competitors, EditedList, Summary

PROMPTS = Path(__file__).resolve().parents[1] / 'prompts'
BUDGET_USD = 0.01
# Conservative reservation for bounded inputs and 1024 output tokens.
CALL_RESERVE_USD = 0.002

async def call(state, prompt, data, output_type):
    if state['cost_so_far'] + CALL_RESERVE_USD > BUDGET_USD:
        raise ValueError('Spike budget exhausted')
    usage = {}
    answer = await complete([
        {'role': 'system', 'content': (PROMPTS / prompt).read_text()},
        {'role': 'user', 'content': json.dumps(data)},
    ], output_type=output_type, usage_callback=usage.update)
    return answer, state['cost_so_far'] + usage['estimated_cost_usd']

async def draft(state: SpikeState) -> dict:
    answer, cost = await call(state, 'spike_draft.md', state['idea'], Competitors)
    return {'draft': answer.competitors, 'cost_so_far': cost}

def review(state: SpikeState) -> dict:
    edited = EditedList(edited_list=interrupt({'draft': state['draft']}))
    return {'edited_list': edited.edited_list}

async def finish(state: SpikeState) -> dict:
    answer, cost = await call(state, 'spike_finish.md', state['edited_list'], Summary)
    return {'summary': answer.summary, 'cost_so_far': cost}

def build_graph(checkpointer):
    graph = StateGraph(SpikeState)
    graph.add_node('draft', draft)
    graph.add_node('review', review)
    graph.add_node('finish', finish)
    graph.add_edge(START, 'draft')
    graph.add_edge('draft', 'review')
    graph.add_edge('review', 'finish')
    graph.add_edge('finish', END)
    return graph.compile(checkpointer=checkpointer)
