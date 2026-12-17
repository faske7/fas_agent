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
    # Uvicorn owns the HTTP port. Disable the Gradio Node SSR listener.
    app = gr.mount_gradio_app(app, ui, path="/", ssr_mode=False)

uvicorn.run(app, host="0.0.0.0" if os.getenv("SPACE_ID") else "127.0.0.1",
            port=int(os.getenv("PORT", "7860")), access_log=False)
