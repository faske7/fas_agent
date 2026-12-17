import asyncio
import math
import secrets
import time
from collections import deque
from uuid import uuid4

from .graph import keyword_tools
from .semantic import Router
from .provider import ProviderError, chat, predict
from .tools import REGISTRY, execute


GREETINGS = {"привет", "скажи привет", "здравствуй", "здравствуйте",
             "hi", "hello", "say hi", "say hello"}


class Engine:
    def __init__(self, provider=predict, timeout=60, router=None, chat_provider=chat):
        self.router = router or Router()
        self.provider = provider
        self.chat_provider = chat_provider
        self.timeout = timeout
        self.pending = {}
        self.notes = {}
        self.slots = asyncio.Semaphore(3)

    async def run(self, user, text):
        request_id = uuid4().hex
        try:
            async with asyncio.timeout(self.timeout):
                async with self.slots:
                    result = await self._run(user, text.strip())
        except ProviderError as exc:
            result = {"status": exc.status}
        except TimeoutError:
            result = {"status": "limit_reached"}
        except Exception:
            result = {"status": "failed"}
        return {"request_id": request_id, **result}

    async def _run(self, user, text):
        if not text or len(text) > 500:
            return {"status": "denied"}
        if text.startswith("/approve "):
            key = (user, text.split(" ", 1)[1])
            item = self.pending.pop(key, None)
            if not item or item[0] <= time.monotonic():
                return {"status": "denied"}
            self.notes.setdefault(user, deque(maxlen=30)).append(item[1])
            return {"status": "completed", "answer": "Заметка сохранена до перезапуска."}
        if text == "/notes":
            return {"status": "completed", "answer": list(self.notes.get(user, []))}
        if text.startswith("/note "):
            return self.approval(user, text[6:])
        if text.casefold().strip(" .!?") in GREETINGS:
            return await self._chat(text)
        names, mode = await self.router.select(text)
        if mode == "registry" and text != "/demo":
            names = keyword_tools(text)
            if not names:
                return await self._chat(text)
            # A missing/invalid index cannot widen the allowed tool set.
            mode = "keywords"
        history = []
        for _ in range(4):
            if text == "/demo" and not history:
                proposal = {"tool": "get_server_status", "arguments": {"server": "demo-vps"}}
            elif history:
                status = history[-1]["result"]
                proposal = {"tool": "calculator", "arguments": {
                    "operation": "subtract", "a": status["ram_total"], "b": status["ram_used"]}}
            else:
                proposal = await self.provider(text, names, history)
            if not isinstance(proposal, dict):
                raise ValueError()
            if set(proposal) == {"answer"} and isinstance(proposal["answer"], str):
                return {"status": "completed", "answer": proposal["answer"][:2000],
                        "source": "model"}
            if set(proposal) != {"tool", "arguments"}:
                raise ValueError()
            name = proposal["tool"]
            if name not in names or name not in REGISTRY:
                return {"status": "denied"}
            args = REGISTRY[name].model_validate(proposal["arguments"]).model_dump()
            if name == "save_note":
                return self.approval(user, args["text"])
            if name not in ("get_weather", "calculator", "get_server_status"):
                return {"status": "denied"}
            async with asyncio.timeout(10):
                result = await execute(name, args)
            history.append({"tool": name, "result": result})
            if name == "get_server_status":
                total, used = result["ram_total"], result["ram_used"]
                if not result["demo"] or not 0 <= used <= total:
                    raise ValueError()
                continue
            if len(history) == 2:
                status = history[0]["result"]
                value = result["result"]
                if value != status["ram_total"] - status["ram_used"]:
                    raise ValueError()
                result = {"demo": True, "free_ram_gb": value}
                name = "get_server_status + calculator"
            elif name == "get_weather":
                if not math.isfinite(result["temperature_c"]):
                    raise ValueError()
            elif not math.isfinite(result["result"]):
                raise ValueError()
            return {"status": "completed", "answer": result, "source": name, "route": mode}
        return {"status": "limit_reached"}

    async def _chat(self, text):
        answer = await self.chat_provider(text)
        if not isinstance(answer, str) or not answer.strip():
            raise ProviderError("provider_invalid_response")
        return {"status": "completed", "answer": answer.strip()[:2000], "source": "model"}

    def approval(self, user, text):
        note = REGISTRY["save_note"](text=text)
        now = time.monotonic()
        self.pending = {k: v for k, v in self.pending.items() if v[0] > now}
        if len(self.pending) >= 64:
            return {"status": "limit_reached"}
        nonce = secrets.token_urlsafe(16)
        self.pending[user, nonce] = (now + 120, note.text)
        return {"status": "approval_required", "preview": note.text,
                "command": f"/approve {nonce}"}
