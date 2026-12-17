"""Run from backend: LANGSMITH_TRACING=true python -m jobs.service_smoke."""
import asyncio
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from pydantic import BaseModel
from langsmith import traceable
from core.config import configure_tracing, get_settings
from core.llm import complete
from db.cache import LocalLLMCache

class Answer(BaseModel):
    answer: int

@traceable(name='service-smoke')
async def traced_call() -> Answer:
    # A smoke run exercises Groq and LangSmith even when the same prompt ran before.
    with TemporaryDirectory(prefix='cognit-smoke-') as directory:
        return await complete(
            [{'role': 'user', 'content': 'What is six times seven?'}],
            output_type=Answer,
            cache=LocalLLMCache(Path(directory)),
        )

async def main() -> None:
    configure_tracing()
    run_id = uuid4()
    result = await traced_call(langsmith_extra={'run_id': run_id})
    print(result.model_dump_json())
    if get_settings().langsmith_tracing:
        from langsmith.run_trees import get_cached_client
        client = get_cached_client()
        client.flush()
        project = await asyncio.to_thread(
            client.read_project, project_name=get_settings().langsmith_project
        )
        project_id = str(project.id)
        fields = ['ID', 'RUN_TYPE', 'INPUTS', 'OUTPUTS', 'TOTAL_TOKENS',
                  'PROMPT_TOKENS', 'COMPLETION_TOKENS', 'START_TIME', 'END_TIME']
        for attempt in range(10):
            runs = [run async for run in client.traces.list_runs(
                str(run_id), project_id=project_id, selects=fields
            )]
            llm_runs = [run for run in runs if (run.run_type or '').lower() == 'llm']
            if llm_runs and all(run.end_time and run.total_tokens for run in llm_runs):
                break
            await asyncio.sleep(2)
        else:
            raise RuntimeError('Complete LLM trace not available after 20 seconds')
        for run in llm_runs:
            if not run.inputs or not run.outputs:
                raise RuntimeError('Trace is missing inputs or outputs')
            print('Trace inputs:', run.inputs)
            # Print only the final message, not model reasoning fields.
            print('Trace answer:', run.outputs['choices'][0]['message']['content'])
            print('Tokens:', run.prompt_tokens, 'input,', run.completion_tokens,
                  'output,', run.total_tokens, 'total')
            print('Latency seconds:', (run.end_time - run.start_time).total_seconds())
        link = await client.runs.get_url(
            str(run_id), project_id=project_id, trace_id=str(run_id)
        )
        print('Trace:', link.url)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
