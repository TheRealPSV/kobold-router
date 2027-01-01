from __future__ import annotations

import json
from pathlib import Path

from app.config import AppConfig
from app.model_files import effective_expect, expected_model_stem


def _config(models_dir: Path) -> AppConfig:
    return AppConfig.model_validate(
        {
            "models_dir": str(models_dir),
            "models": {
                "gemma": {"filename": "gemma.kcpps"},
                "qwen": {"filename": "qwen.kcpps", "expect": "custom-qwen"},
            },
            "default_model": "gemma",
        }
    )


def test_reads_weights_stem_from_kcpps(tmp_path: Path) -> None:
    (tmp_path / "gemma.kcpps").write_text(
        json.dumps({"model_param": "/models/gemma-4-31B-it-qat-UD-Q4_K_XL.gguf"}),
        encoding="utf-8",
    )
    (tmp_path / "qwen.kcpps").write_text(
        json.dumps({"model": ["https://example.test/qwen3-32b-q4_k_m.gguf?download=true"]}),
        encoding="utf-8",
    )
    config = _config(tmp_path)
    assert expected_model_stem(config, "gemma.kcpps") == "gemma-4-31B-it-qat-UD-Q4_K_XL"
    assert expected_model_stem(config, "qwen.kcpps") == "qwen3-32b-q4_k_m"
    assert effective_expect(config, "qwen.kcpps", "custom-qwen") == "custom-qwen"
    assert effective_expect(config, "gemma.kcpps", None) == "gemma-4-31B-it-qat-UD-Q4_K_XL"


def test_missing_config_leaves_expect_unset(tmp_path: Path) -> None:
    config = _config(tmp_path)
    assert expected_model_stem(config, "gemma.kcpps") is None
