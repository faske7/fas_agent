import asyncio
import json
import logging
import os

import httpx


STATUS_MESSAGES = {
    "denied": "Запрос не поддерживается или не разрешён.",
    "failed": "Не удалось обработать запрос.",
    "limit_reached": "Не успел обработать запрос. Попробуй ещё раз.",
    "provider_busy": "BitNet ограничил число запросов. Попробуй позже.",
    "provider_config": "Нет доступа к BitNet. Проверь настройки подключения.",
    "provider_invalid_response": "BitNet вернул ответ в неверном формате. Попробуй переформулировать вопрос.",
    "provider_timeout": "BitNet не ответил вовремя. Попробуй позже.",
    "provider_unavailable": "BitNet сейчас недоступен. Попробуй позже.",
}


def incoming(update, owner):
    msg = update.get("message", {})
    chat = msg.get("chat", {})
    if (chat.get("type") == "private" and chat.get("id") == owner
            and msg.get("from", {}).get("id") == owner and "forward_origin" not in msg
            and isinstance(msg.get("text"), str)):
        return msg["text"]


async def reply(engine, owner, text):
    if text in {"/start", "/help"}:
        return ("OpenFasAgent · /demo — пример ОЗУ · /note текст · /notes. "
                "Обычные запросы передаются BitNet. Не отправляй секреты.")
    result = await engine.run(f"tg:{owner}", text)
    if "command" in result:
        return f"Сохранить заметку? {json.dumps(result['preview'], ensure_ascii=False)}\n" + result["command"]
    answer = result.get("answer", STATUS_MESSAGES.get(result["status"], result["status"]))
    if isinstance(answer, dict) and answer.get("demo"):
        return f"Демо · свободно {answer['free_ram_gb']:g} ГБ"
    if isinstance(answer, str):
        return ("Модель · " if result.get("source") == "model" else "") + answer
    return json.dumps(answer, ensure_ascii=False)[:3500]


async def poll(engine, ready):
    owner = int(os.environ["TG_OWNER_ID"])
    base = "https://api.telegram.org/bot" + os.environ["TG_BOT_TOKEN"] + "/"
    logging.getLogger("httpx").setLevel(logging.WARNING)
    offset = None
    async with httpx.AsyncClient(timeout=40) as client:
        async def request(method, **params):
            res = (await client.post(base + method, json=params)).raise_for_status().json()
            if not res["ok"]:
                raise ValueError()
            return res["result"]

        while True:
            try:
                if not ready.is_set():
                    bot = await request("getMe")
                    if bot["username"].lower() != os.environ["TG_USERNAME"].lstrip("@").lower():
                        raise ValueError()
                    if (await request("getWebhookInfo"))["url"]:
                        raise ValueError()
                    ready.set()
                updates = await request("getUpdates", offset=offset, timeout=25,
                                        allowed_updates=["message"], limit=5)
                for update in updates:
                    if text := incoming(update, owner):
                        response = await reply(engine, owner, text)
                        await request("sendMessage", chat_id=owner, text=response,
                                      link_preview_options={"is_disabled": True})
                    offset = update["update_id"] + 1
            except Exception:
                ready.clear()
                logging.warning("Telegram polling unavailable. Check bot, webhook and network.")
                await asyncio.sleep(10)
