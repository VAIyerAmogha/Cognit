"""Real HTTP + separate server processes: proves restart persistence."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
import httpx
import pytest
from bson import BSON
from pymongo import MongoClient
from core.config import get_settings
from core.checkpointer import DATABASE, COLLECTIONS

@contextmanager
def server(port):
    process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'api.main:app', '--port', str(port)],
        cwd=Path(__file__).resolve().parents[1], env={**os.environ, 'LANGSMITH_TRACING': 'true'},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError('Server exited during startup')
            try:
                if httpx.get(f'http://127.0.0.1:{port}/health').is_success:
                    break
            except httpx.TransportError:
                pass
            time.sleep(0.1)
        else:
            raise RuntimeError('Server did not start')
        yield f'http://127.0.0.1:{port}'
    finally:
        process.terminate()
        try:
            process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

@pytest.mark.integration
@pytest.mark.skipif(not (get_settings().mongodb_uri and get_settings().groq_api_key), reason='Service credentials required')
def test_restart_flow():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    with server(port) as url:
        response = httpx.post(url+'/spike/start', json={'idea': 'A shared notes app for small teams'}, timeout=90)
        assert response.status_code == 200, response.text
        started = response.json()
        assert len(started['draft']) == 3
        print('Started:', started)
    # First process has exited. The second process has no in-memory graph state.
    edited = ['Notion', 'Obsidian', 'Evernote']
    with server(port) as url:
        response = httpx.post(url+'/spike/resume', json={'thread_id': started['thread_id'], 'edited_list': edited}, timeout=90)
        assert response.status_code == 200, response.text
        assert response.json()['summary']
        print('Resumed:', response.json())
        duplicate = httpx.post(url+'/spike/resume', json={'thread_id': started['thread_id'], 'edited_list': edited})
        assert duplicate.status_code == 409
    with MongoClient(get_settings().mongodb_uri.get_secret_value()) as client:
        total = 0
        for name in COLLECTIONS:
            docs = list(client[DATABASE][name].find({'thread_id': started['thread_id']}))
            size = sum(len(BSON.encode(doc)) for doc in docs)
            print(name, len(docs), 'documents,', size, 'bytes')
            total += size
        assert 0 < total < 50_000
        print('TOTAL checkpoint BSON bytes:', total)
