#!/usr/bin/env python3
"""Make a tiny, random-weight Llama-style model on disk, with no download and no GPU.

    pip install numpy tokenizers safetensors        # about 30 MB, no PyTorch needed
    python3 make_tiny_model.py                # writes ./out, the folder ../compose and the Dockerfile expect

Why this exists: many corporate networks block Hugging Face. This file lets a learner practise the
whole open-weight serving path (model folder -> Docker image -> vLLM -> OpenAI-compatible API ->
health checks -> the bank agent's self-hosted route) on a laptop CPU, in a classroom with no internet.

The model has random weights, so its answers are nonsense. That is the point: the drill tests the
plumbing, not the model. Swap in a real open-weight model (see ../../deep-dives/model-supply.md) when
the plumbing works.

What it writes (the same files a Hugging Face model folder has):
    config.json              LlamaForCausalLM, 2 layers, hidden size 128, head size 64
    model.safetensors        random float32 weights, about 1.6 MB
    tokenizer.json           a small byte-level BPE tokenizer trained on banking phrases
    tokenizer_config.json    special tokens and a chat template
    generation_config.json   default sampling settings
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

CORPUS = [
    "What is my balance?", "Show my last five transactions.", "Increase my credit limit.",
    "Your request needs a one-time passcode.", "I have sent your request to a colleague for approval.",
    "Your cheque book is on its way to your registered address.", "Please confirm the delivery address.",
    "I cannot share card numbers in chat.", "Your statement for last month is ready.",
    "The transfer is pending. You will get a message when it completes.",
] * 20

PAD, BOS, EOS = "<|pad|>", "<|bos|>", "<|eos|>"
SPECIALS = [PAD, BOS, EOS, "<|system|>", "<|user|>", "<|assistant|>"]
# Always the same folder next to this file, so the script never writes anywhere else.
OUT = Path(__file__).resolve().parent / "out"

CHAT_TEMPLATE = (
    "{{ bos_token }}{% for m in messages %}<|{{ m['role'] }}|>{{ m['content'] }}{{ eos_token }}{% endfor %}"
    "{% if add_generation_prompt %}<|assistant|>{% endif %}"
)


def build(vocab: int = 512, hidden: int = 128, layers: int = 2, heads: int = 2, kv_heads: int = 1,
          ffn: int = 256, seed: int = 7) -> dict:
    import numpy as np
    from safetensors.numpy import save_file
    from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

    out = OUT
    out.mkdir(exist_ok=True)

    tok = Tokenizer(models.BPE(unk_token=None))
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(vocab_size=vocab, special_tokens=SPECIALS,
                                  initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), show_progress=False)
    tok.train_from_iterator(CORPUS, trainer=trainer)
    tok.save(str(out / "tokenizer.json"))
    real_vocab = tok.get_vocab_size()

    head_dim = hidden // heads   # 64: vLLM's CPU attention kernels reject small head sizes such as 16
    rng = np.random.default_rng(seed)

    def w(*shape):
        return (rng.standard_normal(shape) * 0.02).astype(np.float32)

    tensors = {"model.embed_tokens.weight": w(real_vocab, hidden), "model.norm.weight": np.ones(hidden, np.float32),
               "lm_head.weight": w(real_vocab, hidden)}
    for i in range(layers):
        p = f"model.layers.{i}."
        tensors |= {
            p + "self_attn.q_proj.weight": w(heads * head_dim, hidden),
            p + "self_attn.k_proj.weight": w(kv_heads * head_dim, hidden),
            p + "self_attn.v_proj.weight": w(kv_heads * head_dim, hidden),
            p + "self_attn.o_proj.weight": w(hidden, heads * head_dim),
            p + "mlp.gate_proj.weight": w(ffn, hidden),
            p + "mlp.up_proj.weight": w(ffn, hidden),
            p + "mlp.down_proj.weight": w(hidden, ffn),
            p + "input_layernorm.weight": np.ones(hidden, np.float32),
            p + "post_attention_layernorm.weight": np.ones(hidden, np.float32),
        }
    save_file(tensors, str(out / "model.safetensors"), metadata={"format": "pt"})

    ids = {s: tok.token_to_id(s) for s in SPECIALS}
    config = {
        "architectures": ["LlamaForCausalLM"], "model_type": "llama",
        "vocab_size": real_vocab, "hidden_size": hidden, "intermediate_size": ffn,
        "num_hidden_layers": layers, "num_attention_heads": heads, "num_key_value_heads": kv_heads,
        "head_dim": head_dim, "max_position_embeddings": 2048, "rms_norm_eps": 1e-5, "rope_theta": 10000.0,
        "hidden_act": "silu", "tie_word_embeddings": False, "torch_dtype": "float32", "dtype": "float32",
        "bos_token_id": ids[BOS], "eos_token_id": ids[EOS], "pad_token_id": ids[PAD],
    }
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    (out / "tokenizer_config.json").write_text(json.dumps({
        "tokenizer_class": "PreTrainedTokenizerFast", "bos_token": BOS, "eos_token": EOS,
        "pad_token": PAD, "model_max_length": 2048, "chat_template": CHAT_TEMPLATE,
        "added_tokens_decoder": {str(ids[s]): {"content": s, "special": True, "lstrip": False, "rstrip": False,
                                                "normalized": False, "single_word": False} for s in SPECIALS},
    }, indent=2) + "\n")
    (out / "generation_config.json").write_text(json.dumps({
        "bos_token_id": ids[BOS], "eos_token_id": ids[EOS], "max_new_tokens": 32,
    }, indent=2) + "\n")
    for f in out.iterdir():     # safetensors writes 0600; a non-root model server must be able to read it
        f.chmod(0o644)
    params = sum(int(t.size) for t in tensors.values())
    return {"folder": str(out), "parameters": params, "vocab": real_vocab}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    info = build()
    print(f"Wrote {info['folder']}: {info['parameters']:,} parameters, vocabulary {info['vocab']}.")
    print("Next: cd ../compose && docker compose --profile vllm-cpu up -d   (see ../README.md)")


if __name__ == "__main__":
    main()
