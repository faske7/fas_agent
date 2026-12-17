"""Semantic ranking only resolves ambiguous graph lookups. It never calls tools."""
import asyncio
import math
from contextvars import copy_context
from concurrent.futures import ThreadPoolExecutor

from .graph import expand, lookup

DESCRIPTIONS = {
    "memory": ("How much RAM is available?", "Свободная оперативная память на сервере",
               "Check server status"),
    "math": ("Compute the result of an arithmetic expression", "Сложение и вычитание чисел",
             "Multiply or divide numbers"),
    "weather": ("Current outdoor temperature", "Узнать погоду в городе",
                "Check whether it is raining right now"),
    "notes": ("Save a personal note", "Запиши важную мысль", "Create a reminder"),
}


class Router:
    def __init__(self, score=None, timeout=12):
        self.score = score
        self.timeout = timeout
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.pending = None

    async def select(self, text):
        names, mode, graph = lookup(text)
        if (not self.score or graph is None or text.startswith("/")
                or (mode == "graph" and any(expand(graph, [key]) == names for key in graph["skills"]))
                or (self.pending and not self.pending.done())):
            return names, mode
        skills = list(graph["skills"])
        try:
            # A timed-out GPU allocation can still be running. Keep one slot
            # until it actually completes, with no queue of private prompts.
            self.pending = self.pool.submit(
                copy_context().run, self.score, text, [DESCRIPTIONS[k] for k in skills]
            )
            scores = await asyncio.wait_for(asyncio.wrap_future(self.pending), self.timeout)
            if len(scores) != len(skills) or not all(math.isfinite(s) and -1.001 <= s <= 1.001
                                                     for s in scores):
                return names, mode
            ranked = sorted(zip(scores, skills), reverse=True)
            best, key = ranked[0]
            if best < 0.38 or best - ranked[1][0] < 0.05:
                return names, mode
            chosen = expand(graph, [key])
            if mode == "graph" and not set(chosen).issubset(names):
                return names, mode
            return chosen, "semantic"
        except Exception:
            return names, mode
