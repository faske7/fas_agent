import os

import uvicorn

from .api import app
from .graph import INDEX, build

if not INDEX.exists():
    build(os.getenv("OFA_GRAPHIFY_JSON"))

if os.getenv("SPACE_ID") or os.getenv("OFA_GRADIO"):
    from .semantic import Router

    if os.getenv("SPACE_ID") and os.getenv("OFA_GPU", "1") == "1":
        from .gpu import score
        app.state.router = Router(score)
    else:
        app.state.router = Router()

    import gradio as gr

    async def preview(query):
        if not query or len(query) > 500:
            raise gr.Error("Enter 1 to 500 characters.")
        names, mode = await app.state.router.select(query)
        return {"tools": names, "route": mode}


    with gr.Blocks() as ui:
        gr.Markdown("# OpenFasAgent\nOwner API · Telegram\n\n[Service status](/health)")
        query = gr.Textbox(label="Find a skill · RU / EN")
        result = gr.JSON(label="Candidate tools (preview only)")
        gr.Button("Find tools").click(preview, inputs=query, outputs=result,
                                      api_visibility="private")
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
