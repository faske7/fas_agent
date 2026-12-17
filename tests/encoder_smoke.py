"""Real model and real Graphify index. No BitNet or Telegram requests."""
import asyncio
from ofa.gpu import score
from ofa.semantic import Router


async def main():
    def measured(query, groups):
        scores = score(query, groups)
        print("fixture scores", scores)
        return scores

    failures = []
    router = Router(measured, timeout=35)
    for text, tool in [("Is it raining outside?", "get_weather"),
                       ("На улице идёт дождь?", "get_weather"),
                       ("Сложи два числа", "calculator"),
                       ("Please write a reminder", "save_note")]:
        names, mode = await router.select(text)
        print(text, names, mode)
        if mode != "semantic" or tool not in names:
            failures.append(text)
    assert not failures, failures


if __name__ == "__main__":
    asyncio.run(main())
