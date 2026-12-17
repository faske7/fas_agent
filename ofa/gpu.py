"""ZeroGPU entry point. Only imported by the Space process."""
import os
import spaces
import torch
from torch.nn.functional import normalize
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer
from transformers import AutoModel

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "f16484b452bc5449a3ad85665709a2648b51d735"
DEVICE = "cuda" if os.getenv("SPACE_ID") else "cpu"
# This BERT checkpoint uses an XLM-R tokenizer. Read its exact token
# vocabulary and post-processor instead of inferring them from model_type.
tokenizer = Tokenizer.from_file(hf_hub_download(MODEL, "tokenizer.json", revision=REVISION))
tokenizer.enable_truncation(max_length=128)
tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>"), pad_token="<pad>")
encoder = AutoModel.from_pretrained(MODEL, revision=REVISION, use_safetensors=True).eval().to(DEVICE)


@spaces.GPU(duration=15)
@torch.inference_mode()
def score(text: str, descriptions: list[tuple[str, ...]]) -> list[float]:
    phrases = [phrase for group in descriptions for phrase in group]
    batch = tokenizer.encode_batch([text, *phrases])
    ids = torch.tensor([item.ids for item in batch], device=DEVICE)
    attention = torch.tensor([item.attention_mask for item in batch], device=DEVICE)
    tokens = encoder(input_ids=ids, attention_mask=attention).last_hidden_state
    mask = attention.unsqueeze(-1)
    vectors = normalize((tokens * mask).sum(1) / mask.sum(1).clamp_min(1), dim=1)
    scores = vectors[1:] @ vectors[0]
    groups = scores.split([len(group) for group in descriptions])
    return torch.stack([group.max() for group in groups]).cpu().tolist()
