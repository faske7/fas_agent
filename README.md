---
title: OpenFasAgent
sdk: gradio
sdk_version: 6.33.1
app_file: app.py
python_version: "3.12"
---

# OpenFasAgent

Single-owner Python MVP. Run one process per bot. No container, database, GPU or local weights required. The status tool uses synthetic data.

## Shell

Use Python 3.12 from the repository root. Keep the generated key only in a trusted shell or secret manager.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover
export OFA_API_KEY="$(openssl rand -hex 32)"
export BITNET_URL="https://YOUR-SPACE.hf.space"
python -m ofa
```

The model endpoint must accept a single prompt at Gradio /gradio_api/call/predict and return a JSON string through the completion event. Set BITNET_TOKEN for private access. Without BITNET_URL the local commands still work. API callers share a single principal. In another shell with the same key, run

```bash
curl -fsS http://127.0.0.1:7860/health
curl -fsS http://127.0.0.1:7860/ask -H "Authorization: Bearer $OFA_API_KEY" \
  -H "Content-Type: application/json" -d '{"text":"/demo"}'
```

Expect completed and free_ram_gb 6. Try /note hello, then submit the returned /approve command within 120 seconds and read /notes. The last 30 notes per channel live in memory until shutdown. Natural language goes to the configured model. Weather sends a city to Open-Meteo. Never include secrets in prompts. Replies marked model are unverified.

## Routing and local MCP

GitHub Actions installs `graphifyy==0.9.129` and runs `bash scripts/index.sh` in a fresh directory containing only the reviewed tools module. The code-only AST pass uses no semantic API. Reproduce it from the repository root after installing the same package. For an existing export use `python -m ofa.graph graphify-out/graph.json`.

The importer verifies the MCP symbols, adds the approval-only note handler and joins the reviewed skill and dependency manifest. CI publishes the resulting `routing.json` with the tested Python files. The full source graph stays in the temporary build directory. The shell can also build an index using Python AST. A stale or corrupt index falls back to registry search. Graph content cannot grant permission or register an executable.

### Semantic skill search

The private Gradio page previews tool selection without invoking BitNet or tools. Try “На улице идёт дождь?” or “Please write a reminder”. The API and Telegram use the same router. Local commands and unambiguous keyword matches skip the encoder. Other requests can use multilingual MiniLM to compare the text with reviewed skill descriptions. The Space runs this step with `@spaces.GPU`. BitNet remains a separate service. The model download requires access to the pinned public checkpoint at startup.

A score below 0.38, a lead below 0.05, a busy worker, a GPU error or a 12-second timeout keeps the ordinary graph or registry result. These thresholds are initial heuristics. The status skill also includes calculator. Notes still require explicit approval. No raw queries are stored in the graph. The local shell defaults to CPU keyword routing and requires no model weights.

To check real embeddings on CPU, install the CPU build of PyTorch, `spaces==0.52.1` and `requirements-space.txt`, then run `python -m tests.encoder_smoke` after indexing. This verifies ranking separately from a live ZeroGPU allocation.

## Hugging Face and Telegram

1. The private Fas1/OpenFasAgent Space trusts GitHub Actions via OIDC. The publisher must match faske7/fas_agent, main and publish.yml. Only the publish job requests an ID token. A push to main or a manual run on main tests the revision before committing README.md, app.py, routing.json, combined requirements and ofa/*.py to the Space. Other remote files are preserved. Remove obsolete modules separately. The Gradio SDK supplies the UI dependency. A successful upload starts a separate Space build. Check its status and logs. Revert the source commit on main to roll back. Remove the trusted publisher in Space settings to stop access.

   The app generates a temporary inaccessible API key if the Space has no configured key. Telegram can still operate. Configure OFA_API_KEY and optional BITNET_TOKEN as secrets and BITNET_URL as a variable. Keep the app private where available. Check /health and the authenticated demo before enabling Telegram. Keep the skill preview private to limit GPU usage. Check /health for semantic_configured and verify an actual semantic result in the preview.
2. Create a dedicated bot using /newbot in the verified @BotFather chat. Set TG_BOT_TOKEN as a secret, TG_USERNAME to the assigned username and TG_OWNER_ID to your numeric Telegram user ID. For shell operation export the same variables before starting. Never commit the token. Use one active poller, no webhook. The app refuses to overwrite existing webhooks.
3. Check telegram_ready and send /start then /demo in a private chat. Expect 6 GB. Other senders and groups are ignored. Polling stops while a Space sleeps. A Telegram message cannot wake a sleeping process. Use the shell on an always-on host for continuous operation.
4. To stop, interrupt the shell or pause the Space. Remove TG_BOT_TOKEN to disable polling. In-memory approvals expire on restart. Telegram may redeliver unacknowledged updates.

This first slice covers core routing, deterministic RAM calculation, owner-only notes and the Telegram transport. The status fixture never connects to a VPS. Persistent memory, workers, browser automation and production operations remain separate roadmap items.
