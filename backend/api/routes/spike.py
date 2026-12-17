from datetime import datetime, timezone
from uuid import UUID, uuid4
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from langgraph.types import Command
from core.state import EditedList

router = APIRouter(prefix='/spike', tags=['spike'])
class Start(BaseModel):
    idea: str = Field(min_length=1, max_length=1000)
class Started(BaseModel):
    thread_id: UUID
    draft: list[str]
class Resume(EditedList):
    thread_id: UUID
class Finished(BaseModel):
    summary: str

def config(thread_id):
    return {'configurable': {'thread_id': str(thread_id)},
            'metadata': {'thread_id': str(thread_id)}, 'run_name': 'spike'}

async def graph_for(request):
    async with request.app.state.spike_lock:
        if request.app.state.spike_graph is None:
            from core.config import get_settings
            from core.checkpointer import open_checkpointer
            from core.graphs.spike import build_graph
            if get_settings().mongodb_uri is None:
                raise HTTPException(503, 'Spike database is not configured')
            saver = await request.app.state.spike_stack.enter_async_context(open_checkpointer())
            request.app.state.spike_graph = build_graph(saver)
        return request.app.state.spike_graph

@router.post('/start', response_model=Started)
async def start(body: Start, request: Request):
    thread_id = uuid4()
    result = await (await graph_for(request)).ainvoke({
        'idea': body.idea, 'draft': [], 'edited_list': [], 'summary': '',
        'as_of': datetime.now(timezone.utc).isoformat(), 'cost_so_far': 0.0,
    }, config(thread_id), durability='sync')
    return Started(thread_id=thread_id, draft=result['draft'])

@router.post('/resume', response_model=Finished)
async def resume(body: Resume, request: Request):
    graph = await graph_for(request)
    cfg = config(body.thread_id)
    snapshot = await graph.aget_state(cfg)
    if not snapshot.values:
        raise HTTPException(404, 'Unknown thread_id')
    if snapshot.next != ('review',):
        raise HTTPException(409, 'Thread is not awaiting review')
    result = await graph.ainvoke(Command(resume=body.edited_list), cfg, durability='sync')
    return Finished(summary=result['summary'])
