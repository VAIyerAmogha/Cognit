import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
import httpx
import pytest
from groq import APIStatusError
from pydantic import BaseModel
from core import llm
from core.groq_limits import GroqLimiter
from core.models import select_model
from core.config import get_settings
from db.cache import LocalLLMCache

class Answer(BaseModel):
    answer: int

@pytest.mark.parametrize('status, calls', [(429, 2), (503, 2), (400, 1), (401, 1)])
def test_retry(monkeypatch, status, calls, tmp_path):
    monkeypatch.setattr(llm, 'configure_tracing', lambda: None)
    gate = GroqLimiter({}, 3)
    monkeypatch.setattr(llm, 'get_limiter', lambda: gate)
    monkeypatch.setattr(llm, 'default_cache', lambda: LocalLLMCache(tmp_path))
    monkeypatch.setenv('LANGSMITH_TRACING', 'false')
    monkeypatch.setattr(llm, 'retry_wait', lambda state: 0)
    error = APIStatusError('fake', response=httpx.Response(status, request=httpx.Request('POST', 'https://test')), body=None)
    raw = SimpleNamespace(headers={}, parse=AsyncMock(return_value=SimpleNamespace(model_dump=lambda: {'choices': [{'finish_reason': 'stop', 'message': {'content': '{"answer":42}'}}]})))
    create = AsyncMock(side_effect=[error, raw])
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(with_raw_response=SimpleNamespace(create=create))))
    if calls == 2:
        assert asyncio.run(llm.complete([], output_type=Answer, client=client)).answer == 42
    else:
        with pytest.raises(APIStatusError):
            asyncio.run(llm.complete([], client=client))
    assert create.await_count == calls

def test_retry_after():
    exc = APIStatusError('fake', response=httpx.Response(429, headers={'retry-after': '60'}, request=httpx.Request('POST', 'https://test')), body=None)
    state = SimpleNamespace(attempt_number=1, outcome=SimpleNamespace(exception=lambda: exc))
    assert llm.retry_wait(state) >= 60

def test_cutoff():
    with pytest.raises(ValueError):
        select_model('small', date(2024, 6, 29))
    assert select_model('large', date(2024, 6, 30))

@pytest.mark.integration
@pytest.mark.skipif(get_settings().groq_api_key is None, reason='GROQ_API_KEY not set')
def test_live_groq(tmp_path):
    result = asyncio.run(llm.complete(
        [{'role': 'user', 'content': 'What is 6 times 7?'}],
        output_type=Answer, cache=LocalLLMCache(tmp_path),
    ))
    assert result.answer == 42
