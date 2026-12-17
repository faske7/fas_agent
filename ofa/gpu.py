"""ZeroGPU entry point. Only imported by the Space process."""
import os
import spaces
import torch
from torch.nn.functional import normalize
from transformers import AutoModel, AutoTokenizer

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "f16484b452bc5449a3ad85665709a2648b51d735"
DEVICE = "cuda" if os.getenv("SPACE_ID") else "cpu"
tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
encoder = AutoModel.from_pretrained(MODEL, revision=REVISION, use_safetensors=True).eval().to(DEVICE)


@spaces.GPU(duration=15)
@torch.inference_mode()
def score(text: str, descriptions: list[str]) -> list[float]:
    batch = tokenizer([text, *descriptions], padding=True, truncation=True,
                      max_length=128, return_tensors="pt").to(DEVICE)
    tokens = encoder(**batch).last_hidden_state
    mask = batch.attention_mask.unsqueeze(-1)
    vectors = normalize((tokens * mask).sum(1) / mask.sum(1).clamp_min(1), dim=1)
    return (vectors[1:] @ vectors[0]).cpu().tolist()
