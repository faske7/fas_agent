import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from ofa import graph
from ofa.api import app
from ofa.engine import Engine
from ofa.provider import predict
from ofa.telegram import incoming, reply


class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_grounding(self):
        model = AsyncMock(side_effect=[
            {"tool": "get_server_status", "arguments": {"server": "demo-vps"}},
            {"free_ram_gb": 0}])
        result = await Engine(model).run("a", "free ram")
        self.assertEqual(result["answer"], {"free_ram_gb": 6, "demo": True})
        self.assertEqual(model.await_count, 1)

    async def test_approval(self):
        agent = Engine()
        cmd = (await agent.run("a", "/note test"))["command"]
        self.assertEqual((await agent.run("b", cmd))["status"], "denied")
        self.assertEqual((await agent.run("a", cmd))["status"], "completed")
        self.assertEqual((await agent.run("a", cmd))["status"], "denied")
        self.assertEqual((await agent.run("a", "/notes"))["answer"], ["test"])
        self.assertEqual((await agent.run("b", "/notes"))["answer"], [])

    async def test_malformed(self):
        for obj in [{"tool": "shell", "arguments": {}}, {"free_ram_gb": 0},
                    {"tool": "get_weather", "arguments": {"city": "B", "path": "/"}}]:
            result = await Engine(AsyncMock(return_value=obj)).run("a", "weather")
            self.assertIn(result["status"], {"denied", "failed"})

    async def test_limit(self):
        async def slow(*args):
            await asyncio.sleep(1)
        engine = Engine(slow, .01, chat_provider=slow)
        for question in ("q", "weather"):
            self.assertEqual((await engine.run("a", question))["status"], "limit_reached")

    async def test_telegram(self):
        msg = {"message": {"from": {"id": 7}, "chat": {"type": "private", "id": 7},
                           "text": "/demo"}}
        self.assertEqual(incoming(msg, 7), "/demo")
        self.assertIsNone(incoming(msg, 8))
        msg["message"]["chat"]["type"] = "group"
        self.assertIsNone(incoming(msg, 7))
        self.assertIn("6 ГБ", await reply(Engine(), 7, "/demo"))

    async def test_bitnet_sse(self):
        def handle(req):
            if req.method == "POST":
                return httpx.Response(200, json={"event_id": "abc"})
            self.assertTrue(req.url.path.endswith("/predict/abc"))
            data = json.dumps([json.dumps({"answer": "ok"})])
            return httpx.Response(200, text=f"event: heartbeat\n\nevent: complete\ndata: {data}\n\n")
        client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
        with patch.dict(os.environ, BITNET_URL="https://demo.hf.space"), patch(
                "ofa.provider.httpx.AsyncClient", return_value=client):
            self.assertEqual(await predict("q", [], []), {"answer": "ok"})

    def test_api(self):
        with patch.dict(os.environ, {"OFA_API_KEY": "A"*32}, clear=True), TestClient(app) as c:
            self.assertEqual(c.post("/ask", json={"text": "/demo"}).status_code, 401)
            res = c.post("/ask", json={"text": "/demo"}, headers={"Authorization": "Bearer "+"A"*32})
            self.assertEqual(res.json()["answer"]["free_ram_gb"], 6)

    def test_graph(self):
        data = {"nodes": [{"id": k, "label": k, "source_file": "ofa/tools.py"}
                          for k in graph.REGISTRY]}
        with tempfile.TemporaryDirectory() as d, patch.object(graph, "INDEX", Path(d)/"g"):
            self.assertEqual(graph.route("ram")[1], "registry")
            index = graph.compile_graph(data)
            graph.INDEX.write_text(json.dumps(index))
            for q in ["погода", "weather"]:
                self.assertEqual(graph.route(q), (["get_weather"], "graph"))
            self.assertEqual(graph.route("озу")[0], ["calculator", "get_server_status"])
            for edges in [[["calculator", "calculator"]], [["x", "shell"]]]:
                graph.INDEX.write_text(json.dumps(dict(index, edges=edges)))
                self.assertEqual(graph.route("ram")[1], "registry")
            graph.INDEX.write_text(json.dumps(dict(index, version="bad")))
            self.assertEqual(graph.route("ram")[1], "registry")
