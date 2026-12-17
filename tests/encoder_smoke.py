"""Real model and real Graphify index. No BitNet or Telegram requests."""
import asyncio
from ofa.gpu import score
from ofa.semantic import Router


async def main():
    router = Router(score, timeout=35)
    for text, tool in [("Is it raining outside?", "get_weather"),
                       ("На улице идёт дождь?", "get_weather"),
                       ("Сложи два числа", "calculator"),
                       ("Please write a reminder", "save_note")]:
        names, mode = await router.select(text)
        print(text, names, mode)
        assert mode == "semantic" and tool in names


if __name__ == "__main__":
    asyncio.run(main())
