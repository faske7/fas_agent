import json
import os
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from ofa.engine import Engine
from ofa.provider import _parse_completion
from ofa.telegram import reply


class BitNetTests(unittest.IsolatedAsyncioTestCase):
    def test_strict_completion(self):
        fence = chr(96) * 3
        for content in ('{"answer": "ok"}', fence + 'JSON\r\n{"answer":"ok"}\r\n' + fence,
                        fence + '\n{"answer":"ok"}\n' + fence):
            with self.subTest(content=content):
                self.assertEqual(_parse_completion(json.dumps([content])), {"answer": "ok"})
        for envelope in ([], [42], ['[]'], ['{"answer":"one","answer":"two"}'],
                         ['prefix {"answer":"ok"}'], ['{"answer":"ok"} suffix'],
                         [fence + 'json\n{"answer":"ok"}\n' + fence + '\nextra']):
            with self.subTest(envelope=envelope), self.assertRaises(ValueError):
                _parse_completion(json.dumps(envelope))

    async def ask(self, *, content=None, status=200, stream_error=False, timeout=False):
        def handle(request):
            if timeout:
                raise httpx.ReadTimeout("sensitive upstream detail", request=request)
            if status != 200:
                return httpx.Response(status, text="sensitive upstream detail")
            if request.method == "POST":
                self.assertEqual(request.url.path, "/gradio_api/call/predict")
                return httpx.Response(200, json={"event_id": "abc"})
            self.assertEqual(request.url.path, "/gradio_api/call/predict/abc")
            if stream_error:
                return httpx.Response(200, text="event: error\ndata: sensitive upstream detail\n\n")
            return httpx.Response(200, text="event: complete\ndata: " + json.dumps([content]) + "\n\n")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
        with patch.dict(os.environ, {"BITNET_URL": "https://demo.hf.space"}, clear=True), patch(
                "ofa.provider.httpx.AsyncClient", return_value=client):
            return await reply(Engine(), 7, "Скажи привет")

    async def test_fenced_response_to_telegram(self):
        fence = chr(96) * 3
        self.assertEqual(await self.ask(content=fence + 'json\n{"answer":"Привет!"}\n' + fence),
                         "Модель · Привет!")

    async def test_explanations_instead_of_failed(self):
        for kwargs, expected in [({"content": "not JSON"}, "неверном формате"),
                                 ({"status": 401}, "Нет доступа"),
                                 ({"status": 429}, "ограничил число запросов"),
                                 ({"status": 503}, "недоступен"),
                                 ({"stream_error": True}, "недоступен"),
                                 ({"timeout": True}, "не ответил вовремя")]:
            with self.subTest(kwargs=kwargs):
                message = await self.ask(**kwargs)
                self.assertIn(expected, message)
                self.assertNotIn("sensitive", message)

    async def test_config_and_demo_without_provider(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIn("Нет доступа", await reply(Engine(), 7, "hi"))
        provider = AsyncMock()
        self.assertIn("6 ГБ", await reply(Engine(provider), 7, "/demo"))
        provider.assert_not_awaited()
