"""Gradio Space entry point. Shell users can run python -m ofa directly."""
import os
import secrets

if os.getenv("SPACE_ID"):
    # Keep API access locked until the owner provisions a stable Space secret.
    os.environ.setdefault("OFA_API_KEY", secrets.token_urlsafe(48))

import ofa.__main__  # noqa: E402,F401
