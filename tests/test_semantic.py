import asyncio
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from ofa import graph
from ofa.engine import Engine
from ofa.semantic import DESCRIPTIONS, Router
from ofa.tools import REGISTRY


class RankingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(graph, "INDEX", Path(folder)/"index.json"))
        graph.build()

    async def test_deps(self):
        def score(text, descriptions):
            return [0.8 if d == DESCRIPTIONS["memory"] else 0.1 for d in descriptions]
        self.assertEqual(await Router(score).select("How many gigabytes remain?"),
                         (["calculator", "get_server_status"], "semantic"))

    async def test_fallback(self):
        for values in [[.1]*4, [.8, .79, .1, .1], [float("nan")]*4, [], [9]*4]:
            self.assertEqual(await Router(lambda *_: values).select("hello"),
                             (sorted(REGISTRY), "registry"))
        def denied(*args):
            raise RuntimeError("GPU unavailable")
        self.assertEqual((await Router(denied).select("hello"))[1], "registry")

    async def test_timeout(self):
        gate = threading.Event()
        router = Router(lambda *_: gate.wait(1), timeout=.01)
        try:
            self.assertEqual((await router.select("unknown"))[1], "registry")
            first = router.pending
            await router.select("other")
            self.assertIs(first, router.pending)
        finally:
            gate.set()

    async def test_shortcuts_and_invalid_graph(self):
        router = Router(lambda *_: [])
        for text in ["/demo", "weather", "погода", "свободная память"]:
            await router.select(text)
        data = json.loads(graph.INDEX.read_text())
        data["skills"]["notes"] = ["shell"]
        graph.INDEX.write_text(json.dumps(data))
        self.assertEqual((await router.select("please remember"))[1], "registry")
        self.assertIsNone(router.pending)

    async def test_no_permission_from_scores(self):
        model = AsyncMock(return_value={"tool": "save_note", "arguments": {"text": "abc"}})
        engine = Engine(model, router=Router(lambda *_: [.1, .1, .1, .9]))
        result = await engine.run("owner", "remember this")
        self.assertEqual(result["status"], "approval_required")
        self.assertFalse(engine.notes)
