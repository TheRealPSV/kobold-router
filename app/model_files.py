"""Read the weights name a KoboldCPP config file will load.

`GET /api/v1/model` reports the GGUF basename, not the `.kcpps` filename.
When the router can read that config, the reported name is checked after a
reload so a recovered or ignored switch is not treated as success.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from app.config import AppConfig

logger = logging.getLogger("kobold_router.switcher")

_CONFIG_SUFFIXES = (".kcpps", ".kcppt")
_WEIGHT_SUFFIXES = (".gguf", ".bin", ".ggml")


def resolved_models_dir(config: AppConfig) -> Path | None:
    """Directory that holds the files named in `models.<name>.filename`."""
    if config.models_dir:
        return Path(config.models_dir)
    default = Path("/models")
    if default.is_dir():
        return default
    return None


def effective_expect(config: AppConfig, filename: str, explicit: str | None) -> str | None:
    """Prefer the configured substring; otherwise use the weights name from disk."""
    if explicit:
        return explicit
    return expected_model_stem(config, filename)


def expected_model_stem(config: AppConfig, filename: str) -> str | None:
    """Return the sanitized GGUF stem KoboldCPP should report for `filename`."""
    models_dir = resolved_models_dir(config)
    if models_dir is None:
        return None
    path = _jailed_file(models_dir, filename)
    if path is None or not path.is_file():
        return None
    lower = filename.lower()
    if lower.endswith(_WEIGHT_SUFFIXES):
        return _stem(Path(filename).name)
    if not lower.endswith(_CONFIG_SUFFIXES):
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        logger.warning("could not read model file from %s: %s", path, exc)
        return None
    if not isinstance(data, dict):
        return None
    model = data.get("model_param") or data.get("model")
    if isinstance(model, list) and model:
        model = model[0]
    if not isinstance(model, str) or not model.strip():
        return None
    weights = model.strip().split("?", 1)[0]
    return _stem(Path(weights).name)


def _jailed_file(models_dir: Path, filename: str) -> Path | None:
    try:
        root = models_dir.resolve()
        path = (root / filename).resolve()
        path.relative_to(root)
    except (OSError, ValueError):
        return None
    return path


def _stem(filename: str) -> str | None:
    stem = Path(filename).stem
    # Same character class KoboldCPP keeps in `/api/v1/model`.
    cleaned = re.sub(r"[^\w\d.\-_]", "", stem)
    return cleaned or None
