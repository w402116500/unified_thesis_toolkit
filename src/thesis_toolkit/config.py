from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path


DEFAULT_TOOLKIT_CONFIG = {
    "paths": {
        "source_dir": "polished_v3",
        "output_root": "outputs/runs",
        "legacy_strategy_output_root": "outputs/strategy_runs",
        "model_config": "model_config.json",
        "strategy_config": "strategy_config.json",
        "key_file": "key.txt",
        "prompt_file": "prompts/three_project_academic_prompt.md",
    },
    "diagnostics": {
        "default_mode": "local",
        "threshold": 20.0,
        "external": "none",
    },
    "rewrite": {
        "max_attempts_per_section": 2,
        "max_rounds_per_section": 4,
        "min_visible_ratio": 0.55,
        "min_sentence_ratio": 0.45,
    },
    "strategy": {
        "pilot_sample_size": 12,
        "include_quality_hints": True,
        "strategies": [
            "three_project_minimal_polish",
            "three_project_pattern_cleanup",
            "three_project_semantic_depth",
        ],
    },
}


def merge_dict(base: dict, override: dict) -> dict:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def derive_from_legacy(root: Path) -> dict:
    config = deepcopy(DEFAULT_TOOLKIT_CONFIG)
    strategy_path = root / "strategy_config.json"
    model_path = root / "model_config.json"

    if strategy_path.exists():
        strategy = load_json(strategy_path)
        paths = config["paths"]
        paths["source_dir"] = strategy.get("source_dir", paths["source_dir"])
        paths["legacy_strategy_output_root"] = strategy.get("output_root", paths["legacy_strategy_output_root"])
        paths["model_config"] = strategy.get("model_config", paths["model_config"])
        paths["key_file"] = strategy.get("key_file", paths["key_file"])
        paths["prompt_file"] = strategy.get("base_prompt_file", paths["prompt_file"])
        config["diagnostics"]["threshold"] = strategy.get("diagnostic_threshold", config["diagnostics"]["threshold"])
        config["strategy"]["pilot_sample_size"] = strategy.get("pilot_sample_size", config["strategy"]["pilot_sample_size"])
        config["strategy"]["include_quality_hints"] = strategy.get(
            "include_quality_hints", config["strategy"]["include_quality_hints"]
        )
        enabled = [
            item["id"]
            for item in strategy.get("strategies", [])
            if isinstance(item, dict) and item.get("enabled", True) and item.get("id")
        ]
        if enabled:
            config["strategy"]["strategies"] = enabled
        config["rewrite"]["max_attempts_per_section"] = strategy.get(
            "max_attempts_per_section", config["rewrite"]["max_attempts_per_section"]
        )
        config["rewrite"]["min_visible_ratio"] = strategy.get("min_visible_ratio", config["rewrite"]["min_visible_ratio"])
        config["rewrite"]["min_sentence_ratio"] = strategy.get(
            "min_sentence_ratio", config["rewrite"]["min_sentence_ratio"]
        )

    if model_path.exists():
        model = load_json(model_path)
        iterative = model.get("rewrite_sections_iterative", {})
        if isinstance(iterative, dict):
            config["rewrite"]["max_rounds_per_section"] = iterative.get(
                "max_rounds_per_section", config["rewrite"]["max_rounds_per_section"]
            )
            config["rewrite"]["min_visible_ratio"] = iterative.get(
                "min_visible_ratio", config["rewrite"]["min_visible_ratio"]
            )
            config["rewrite"]["min_sentence_ratio"] = iterative.get(
                "min_sentence_ratio", config["rewrite"]["min_sentence_ratio"]
            )

    return config


def load_toolkit_config(root: Path, config_path: str | Path = "toolkit_config.json") -> dict:
    base = derive_from_legacy(root)
    path = root / config_path if not Path(config_path).is_absolute() else Path(config_path)
    if path.exists():
        return merge_dict(base, load_json(path))
    return base
