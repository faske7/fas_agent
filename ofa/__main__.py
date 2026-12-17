import os

import uvicorn

from .api import app
from .graph import INDEX, build

if not INDEX.exists():
    build(os.getenv("OFA_GRAPHIFY_JSON"))

if os.getenv("SPACE_ID") or os.getenv("OFA_GRADIO"):
    import gradio as gr

    with gr.Blocks() as ui:
        gr.Markdown("# OpenFasAgent\nOwner API · Telegram\n\n[Service status](/health)")
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def lifecycle(_):
        async with app.router.lifespan_context(app):
            yield

    ui.launch(server_name="0.0.0.0" if os.getenv("SPACE_ID") else "127.0.0.1",
              server_port=int(os.getenv("PORT", "7860")), ssr_mode=False,
              app_kwargs={"routes": app.router.routes, "lifespan": lifecycle})
else:
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "7860")), access_log=False)
