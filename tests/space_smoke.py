"""Run app.py without external services or credentials."""
import os
import secrets
import subprocess
import sys
import time

import httpx


def main():
    key = secrets.token_urlsafe(40)
    env = dict(os.environ, OFA_GPU="0", OFA_API_KEY=key, SPACE_ID="test/ofa", PORT="17860",
               GRADIO_SERVER_PORT="17860", GRADIO_SSR_MODE="true",
               GRADIO_ANALYTICS_ENABLED="False")
    for name in ("TG_BOT_TOKEN", "BITNET_URL", "BITNET_TOKEN"):
        env.pop(name, None)
    with subprocess.Popen([sys.executable, "app.py"], env=env) as proc:
        try:
            with httpx.Client(base_url="http://127.0.0.1:17860", trust_env=False) as client:
                for _ in range(120):
                    if proc.poll() is not None:
                        raise RuntimeError("Space process exited during startup")
                    try:
                        health = client.get("/health").raise_for_status().json()
                        break
                    except httpx.ConnectError:
                        time.sleep(.5)
                else:
                    raise TimeoutError("Space startup exceeded one minute")
                assert health["ok"] and not health["telegram_ready"]
                client.get("/").raise_for_status()
                body = {"text": "/demo"}
                assert client.post("/ask", json=body).status_code == 401
                result = client.post("/ask", json=body, headers={
                    "Authorization": "Bearer " + key}).raise_for_status().json()
                assert result["answer"]["free_ram_gb"] == 6
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
