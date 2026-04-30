from __future__ import annotations

import argparse
import json
import math
import re
import statistics
from datetime import datetime
from pathlib import Path

from .markdown import split_markdown_sections


def load_humanize_reference_patterns() -> dict:
    pattern_path = Path(__file__).resolve().parent / "data" / "patterns_cn.json"
    if not pattern_path.exists():
        return {}
    try:
        return json.loads(pattern_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


HUMANIZE_REFERENCE_PATTERNS = load_humanize_reference_patterns()
HUMANIZE_REFERENCE_SOURCE = (
    "src/thesis_toolkit/data/patterns_cn.json" if HUMANIZE_REFERENCE_PATTERNS else None
)


def reference_values(*keys: str):
    node = HUMANIZE_REFERENCE_PATTERNS
    for key in keys:
        if not isinstance(node, dict):
            return []
        node = node.get(key, {})
    return node if isinstance(node, list) else []


def unique_items(*groups: list[str]) -> list[str]:
    seen = set()
    result = []
    for group in groups:
        for item in group:
            if not isinstance(item, str) or not item or item in seen:
                continue
            seen.add(item)
            result.append(item)
    return result


HIGH_RISK_PHRASES = unique_items([
    "此外",
    "综上所述",
    "至关重要",
    "深入探讨",
    "全面分析",
    "系统梳理",
    "充分体现",
    "深远影响",
    "重要意义",
    "宝贵经验",
    "在这一背景下",
    "值得注意的是",
    "不可否认的是",
],
    reference_values("critical_patterns", "mechanical_connectors", "phrases"),
    reference_values("critical_patterns", "empty_grand_words", "phrases"),
    reference_values("high_signal_patterns", "filler_phrases", "phrases"),
    reference_values("academic_patterns", "ai_academic_phrases", "phrases"),
)

MEDIUM_RISK_PHRASES = unique_items([
    "然而",
    "因此",
    "鉴于此",
    "基于此",
    "与此同时",
    "进一步",
    "有必要指出",
    "揭示了",
    "阐明了",
    "构建",
    "提供",
    "解决",
    "推动",
],
    reference_values("high_signal_patterns", "ai_high_freq_words", "phrases"),
    reference_values("medium_signal_patterns", "hedging_language", "phrases"),
    reference_values("academic_patterns", "logic_connectors", "phrases"),
)

DRAMATIC_PHRASES = unique_items([
    "革命性",
    "完美无缺",
    "卓越",
    "疯狂",
    "彻底粉碎",
    "无情",
    "撕裂",
    "暴力美学",
],
    reference_values("style_signals", "emotional_words"),
    reference_values("style_signals", "personal_markers"),
    reference_values("style_signals", "internet_slang"),
)

START_FLUFF_PHRASES = [
    "随着",
    "近年来",
    "在当前",
    "在这一背景下",
    "众所周知",
    "值得注意的是",
    "不可否认的是",
]

BASE_PATTERN_RULES = [
    ("through_so", "通过...从而", re.compile(r"通过[^。！？；;]{0,60}从而")),
    ("not_only_but", "不仅...而且/更", re.compile(r"不仅[^。！？；;]{0,60}(而且|更是|还)")),
    ("three_part_list", "规整三段式列举", re.compile(r"(首先|第一)[^。！？；;]{0,80}(其次|第二)[^。！？；;]{0,80}(最后|第三)")),
    ("parallel_pair", "一方面/另一方面并列", re.compile(r"一方面[^。！？；;]{0,80}另一方面")),
    ("false_range", "从...到...泛化范围", re.compile(r"从[^。！？；;]{2,30}到[^。！？；;]{2,30}")),
    ("generic_new_idea", "提供新思路类空泛结论", re.compile(r"提供[^。！？；;]{0,20}新思路")),
    ("play_role", "发挥作用类泛化表达", re.compile(r"发挥[^。！？；;]{0,20}作用")),
    ("mechanical_summary", "机械总结过渡", re.compile(r"(综上所述|总而言之|概括来说)")),
]


def build_pattern_rules() -> list[tuple[str, str, re.Pattern]]:
    rules = list(BASE_PATTERN_RULES)
    seen = {item[2].pattern for item in rules}
    reference_specs = [
        (("critical_patterns", "three_part_structure", "regex"), "reference_three_part", "三项目参考：规整三段式结构"),
        (("high_signal_patterns", "balanced_arguments", "regex"), "reference_balanced", "三项目参考：平衡式并列论述"),
        (("high_signal_patterns", "template_sentences", "regex"), "reference_template", "三项目参考：模板化句式"),
        (("medium_signal_patterns", "list_addiction", "regex"), "reference_list", "三项目参考：过度列举"),
        (("academic_patterns", "passive_patterns", "regex"), "reference_passive", "三项目参考：过度被动句式"),
    ]
    for key_path, code_prefix, label in reference_specs:
        for index, pattern_text in enumerate(reference_values(*key_path), start=1):
            if pattern_text in seen:
                continue
            try:
                compiled = re.compile(pattern_text, re.S)
            except re.error:
                continue
            seen.add(pattern_text)
            rules.append((f"{code_prefix}_{index}", label, compiled))
    return rules


PATTERN_RULES = build_pattern_rules()


def utc_now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def visible_length(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def strip_markdown_for_quality(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            lines.append("")
            continue
        if stripped.startswith("|") and stripped.endswith("|"):
            continue
        if re.match(r"^!\[[^\]]*]\([^)]+\)", stripped):
            continue
        if re.match(r"^[#>\-*+]\s+", stripped):
            line = re.sub(r"^[#>\-*+]\s+", "", line)
        lines.append(line)
    text = "\n".join(lines)
    text = re.sub(r"\[([^\]]+)]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_`]+", "", text)
    text = re.sub(r"\[\d+(?:\s*[-,，]\s*\d+)*]", "", text)
    return text.strip()


def split_sentences(text: str) -> list[str]:
    cleaned = strip_markdown_for_quality(text)
    # Treat sentence-ending periods in English prose as boundaries when they
    # are followed by whitespace and a likely sentence starter.
    cleaned = re.sub(r"(?<=[A-Za-z0-9\)])\.(?=(?:\s+|$)[\"'(\[]?[A-Z])", ".\n", cleaned)
    parts = re.split(r"(?<=[。！？；;!?])\s*|\n+", cleaned)
    return [part.strip() for part in parts if visible_length(part) > 0]


def sentence_lengths(text: str) -> list[int]:
    return [visible_length(sentence) for sentence in split_sentences(text)]


def tokenize_for_ttr(text: str) -> list[str]:
    cleaned = strip_markdown_for_quality(text).lower()
    return re.findall(r"[\u4e00-\u9fff]|[a-z][a-z0-9_+-]*|\d+(?:\.\d+)?", cleaned)


def count_phrases(text: str, phrases: list[str], category: str) -> list[dict]:
    hits = []
    for phrase in phrases:
        count = text.count(phrase)
        if count:
            hits.append({"phrase": phrase, "category": category, "count": count})
    return hits


def scan_patterns(text: str) -> list[dict]:
    hits = []
    for code, label, pattern in PATTERN_RULES:
        matches = list(pattern.finditer(text))
        if not matches:
            continue
        samples = []
        for match in matches[:3]:
            start = max(0, match.start() - 18)
            end = min(len(text), match.end() + 18)
            samples.append(text[start:end].replace("\n", " ").strip())
        hits.append({"code": code, "label": label, "count": len(matches), "samples": samples})
    duplicate_prefixes = repeated_sentence_prefixes(text)
    if duplicate_prefixes:
        hits.append(
            {
                "code": "repeated_sentence_prefix",
                "label": "连续句首结构重复",
                "count": len(duplicate_prefixes),
                "samples": [f"{item['prefix']} x{item['count']}" for item in duplicate_prefixes[:3]],
            }
        )
    return hits


def repeated_sentence_prefixes(text: str) -> list[dict]:
    prefixes = {}
    for sentence in split_sentences(text):
        normalized = re.sub(r"\s+", "", sentence)
        if len(normalized) < 10:
            continue
        prefix = normalized[:5]
        prefixes[prefix] = prefixes.get(prefix, 0) + 1
    return [
        {"prefix": prefix, "count": count}
        for prefix, count in sorted(prefixes.items(), key=lambda item: (-item[1], item[0]))
        if count >= 2
    ]


def sentence_stats(text: str) -> dict:
    lengths = sentence_lengths(text)
    if not lengths:
        return {
            "count": 0,
            "mean": 0,
            "std": 0,
            "min": 0,
            "max": 0,
            "short_count": 0,
            "medium_count": 0,
            "long_count": 0,
            "lengths": [],
        }
    std = statistics.pstdev(lengths) if len(lengths) > 1 else 0
    return {
        "count": len(lengths),
        "mean": round(sum(lengths) / len(lengths), 2),
        "std": round(std, 2),
        "min": min(lengths),
        "max": max(lengths),
        "short_count": sum(1 for item in lengths if item < 25),
        "medium_count": sum(1 for item in lengths if 25 <= item <= 60),
        "long_count": sum(1 for item in lengths if item > 60),
        "lengths": lengths,
    }


def vocabulary_stats(text: str) -> dict:
    tokens = tokenize_for_ttr(text)
    if not tokens:
        return {"token_count": 0, "unique_count": 0, "ttr": 0}
    unique = set(tokens)
    return {
        "token_count": len(tokens),
        "unique_count": len(unique),
        "ttr": round(len(unique) / len(tokens), 4),
    }


def score_rhythm(stats: dict) -> int:
    if stats["count"] < 2:
        return 6
    std = stats["std"]
    long_ratio = stats["long_count"] / stats["count"]
    if std >= 10:
        score = 10
    elif std >= 8:
        score = 9
    elif std >= 6:
        score = 7
    elif std >= 4:
        score = 5
    else:
        score = 3
    if long_ratio > 0.45:
        score -= 2
    return max(1, min(10, score))


def score_directness(text: str, phrase_hits: list[dict]) -> int:
    cleaned = strip_markdown_for_quality(text)
    first_sentence = split_sentences(cleaned)[0] if split_sentences(cleaned) else ""
    score = 10
    if any(first_sentence.startswith(phrase) for phrase in START_FLUFF_PHRASES):
        score -= 3
    high_count = sum(item["count"] for item in phrase_hits if item["category"] == "high")
    score -= min(4, high_count)
    return max(1, min(10, score))


def score_naturalness(pattern_hits: list[dict], phrase_density: float) -> int:
    score = 10
    score -= min(4, math.floor(phrase_density / 8))
    score -= min(4, sum(item["count"] for item in pattern_hits) // 2)
    return max(1, min(10, score))


def score_academic(text: str) -> int:
    score = 10
    for phrase in DRAMATIC_PHRASES:
        if phrase in text:
            score -= 2
    if re.search(r"(我觉得|我们都知道|大家都知道|非常棒|很厉害)", text):
        score -= 3
    return max(1, min(10, score))


def score_conciseness(stats: dict, phrase_density: float) -> int:
    score = 10
    if stats["mean"] > 70:
        score -= 3
    elif stats["mean"] > 55:
        score -= 2
    if stats["max"] > 120:
        score -= 2
    score -= min(4, math.floor(phrase_density / 10))
    return max(1, min(10, score))


def quality_grade(total: int) -> str:
    if total >= 45:
        return "excellent"
    if total >= 35:
        return "good"
    if total >= 25:
        return "review_needed"
    return "rewrite_needed"


def build_recommendations(record: dict) -> list[str]:
    recommendations = []
    stats = record["sentence_stats"]
    if stats["count"] >= 2 and stats["std"] < 6:
        recommendations.append("句长变化偏小，优先拆分或合并连续相似句式。")
    if stats["max"] > 120:
        recommendations.append("存在超长句，建议拆分为两到三个论述单元。")
    if record["template_phrase_hits"]["density_per_1000_chars"] > 18:
        recommendations.append("模板化过渡词密度偏高，优先删除不提供信息的连接词。")
    if any(item["code"] == "through_so" for item in record["pattern_hits"]):
        recommendations.append("存在“通过...从而”固定骨架，可改为主谓直接表达或拆分因果关系。")
    if any(item["code"] in {"three_part_list", "parallel_pair"} for item in record["pattern_hits"]):
        recommendations.append("存在规整并列结构，可改为递进、因果或对象职责描述。")
    if not recommendations and record["quality_5d"]["total_50"] < 40:
        recommendations.append("质量分偏低，建议人工复核段落直接性、自然度和精炼度。")
    return recommendations


def scan_section_text(text: str, metadata: dict | None = None) -> dict:
    metadata = dict(metadata or {})
    cleaned = strip_markdown_for_quality(text)
    visible = visible_length(cleaned)
    stats = sentence_stats(cleaned)
    vocab = vocabulary_stats(cleaned)
    phrase_hits = (
        count_phrases(cleaned, HIGH_RISK_PHRASES, "high")
        + count_phrases(cleaned, MEDIUM_RISK_PHRASES, "medium")
        + count_phrases(cleaned, DRAMATIC_PHRASES, "dramatic")
    )
    phrase_total = sum(item["count"] for item in phrase_hits)
    phrase_density = round(phrase_total / max(visible, 1) * 1000, 2)
    pattern_hits = scan_patterns(cleaned)

    quality_5d = {
        "directness": score_directness(cleaned, phrase_hits),
        "rhythm": score_rhythm(stats),
        "naturalness": score_naturalness(pattern_hits, phrase_density),
        "academic": score_academic(cleaned),
        "conciseness": score_conciseness(stats, phrase_density),
    }
    quality_5d["total_50"] = sum(quality_5d.values())
    quality_5d["grade"] = quality_grade(quality_5d["total_50"])

    record = {
        **metadata,
        "visible_length": visible,
        "sentence_stats": stats,
        "vocabulary_stats": vocab,
        "template_phrase_hits": {
            "total": phrase_total,
            "density_per_1000_chars": phrase_density,
            "items": sorted(phrase_hits, key=lambda item: (-item["count"], item["category"], item["phrase"])),
        },
        "pattern_hits": pattern_hits,
        "quality_5d": quality_5d,
    }
    record["recommendations"] = build_recommendations(record)
    return record


def compare_quality(before: dict, after: dict) -> dict:
    return {
        "quality_total_delta": round(after["quality_5d"]["total_50"] - before["quality_5d"]["total_50"], 2),
        "template_density_delta": round(
            after["template_phrase_hits"]["density_per_1000_chars"]
            - before["template_phrase_hits"]["density_per_1000_chars"],
            2,
        ),
        "sentence_std_delta": round(after["sentence_stats"]["std"] - before["sentence_stats"]["std"], 2),
        "visible_length_delta": after["visible_length"] - before["visible_length"],
    }


def scan_source_dir(source_dir: Path, only_file: str | None = None, only_block_index: int | None = None) -> list[dict]:
    records = []
    for file_path in sorted(source_dir.glob("*.md")):
        if file_path.name == "REFERENCES.md":
            continue
        if only_file and file_path.name != only_file:
            continue
        text = read_text(file_path)
        for section in split_markdown_sections(text):
            if only_block_index is not None and section.index != only_block_index:
                continue
            metadata = {
                "section_id": f"{file_path.name}::{section.index}::{section.title}",
                "file": file_path.name,
                "block_index": section.index,
                "title": section.title,
                "level": section.level,
            }
            records.append(scan_section_text(section.body, metadata))
    return records


def summarize_quality_records(records: list[dict]) -> dict:
    if not records:
        return {
            "sections": 0,
            "average_quality_total": None,
            "average_template_density": None,
            "average_sentence_std": None,
            "review_needed": 0,
            "rewrite_needed": 0,
        }
    totals = [item["quality_5d"]["total_50"] for item in records]
    densities = [item["template_phrase_hits"]["density_per_1000_chars"] for item in records]
    stds = [item["sentence_stats"]["std"] for item in records]
    return {
        "sections": len(records),
        "average_quality_total": round(sum(totals) / len(totals), 2),
        "average_template_density": round(sum(densities) / len(densities), 2),
        "average_sentence_std": round(sum(stds) / len(stds), 2),
        "review_needed": sum(1 for item in records if item["quality_5d"]["grade"] == "review_needed"),
        "rewrite_needed": sum(1 for item in records if item["quality_5d"]["grade"] == "rewrite_needed"),
    }


def write_summary_md(path: Path, payload: dict) -> None:
    summary = payload["summary"]
    records = payload["sections"]
    lines = [
        "# Quality Scan Summary",
        "",
        f"- created_at: `{payload['created_at']}`",
        f"- source_dir: `{payload['source_dir']}`",
        f"- sections: `{summary['sections']}`",
        f"- average_quality_total: `{summary['average_quality_total']}`",
        f"- average_template_density: `{summary['average_template_density']}`",
        f"- average_sentence_std: `{summary['average_sentence_std']}`",
        "",
        "## Lowest Quality Sections",
        "",
        "| File | Block | Title | Quality | Grade | Sentence Std | Template Density | Main Recommendation |",
        "|---|---:|---|---:|---|---:|---:|---|",
    ]
    for item in sorted(records, key=lambda record: (record["quality_5d"]["total_50"], -record["template_phrase_hits"]["density_per_1000_chars"]))[:20]:
        recommendation = item["recommendations"][0] if item["recommendations"] else ""
        lines.append(
            "| {file} | {block_index} | {title} | {quality} | {grade} | {std} | {density} | {recommendation} |".format(
                file=item.get("file", ""),
                block_index=item.get("block_index", ""),
                title=item.get("title", "").replace("|", "\\|"),
                quality=item["quality_5d"]["total_50"],
                grade=item["quality_5d"]["grade"],
                std=item["sentence_stats"]["std"],
                density=item["template_phrase_hits"]["density_per_1000_chars"],
                recommendation=recommendation.replace("|", "\\|"),
            )
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def default_output_paths(source_dir: Path, only_file: str | None, only_block_index: int | None) -> tuple[Path, Path]:
    base_name = source_dir.name
    if only_file:
        base_name = Path(only_file).stem
    if only_block_index is not None:
        base_name += f"_block{only_block_index}"
    output = Path("outputs/quality_scans") / f"{base_name}_quality.json"
    return output, output.with_suffix(".md")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Scan Markdown thesis sections for local academic writing quality metrics.")
    parser.add_argument("--source-dir", default="polished_v3", help="Directory containing markdown chapter files.")
    parser.add_argument("--output", help="JSON output path.")
    parser.add_argument("--summary", help="Markdown summary output path.")
    parser.add_argument("--file", help="Only scan one markdown file name.")
    parser.add_argument("--block-index", type=int, help="Only scan one section index.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    source_dir = Path(args.source_dir)
    default_output, default_summary = default_output_paths(source_dir, args.file, args.block_index)
    output = Path(args.output) if args.output else default_output
    summary_path = Path(args.summary) if args.summary else default_summary
    sections = scan_source_dir(source_dir, args.file, args.block_index)
    payload = {
        "created_at": utc_now(),
        "source_dir": str(source_dir),
        "file": args.file,
        "block_index": args.block_index,
        "summary": summarize_quality_records(sections),
        "sections": sections,
    }
    write_json(output, payload)
    write_summary_md(summary_path, payload)
    print(json.dumps({"status": "completed", "output": str(output), "summary": str(summary_path), "sections": len(sections)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
