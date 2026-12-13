"""Presentation-only model names; requests retain the exact server model ID."""
import re
from .settings import PROVIDERS


def display_model_name(identifier):
    name = (identifier or "").replace("\\", "/").rsplit("/", 1)[-1]
    name = re.sub(r"\.(?:gguf|bin)$", "", name, flags=re.I)
    name = re.sub(r":(?:latest|[iq]q?\d[^:]*)$", "", name, flags=re.I)
    name = re.sub(r"[-_](?:UD[-_])?(?:IQ\d|Q\d|BF16|F16|FP16|FP32)(?:[-_].*)?$", "", name, flags=re.I)
    name = re.sub(r"-A\d+(?:\.\d+)?B$", "", name, flags=re.I)
    return name if len(name) <= 40 else name[:39]+"…"


def badge_text(provider, model):
    label = "Local AI" if provider in {"llama_cpp", "ollama"} else PROVIDERS[provider]["label"]
    return label + " · " + (display_model_name(model) or "choose model")
