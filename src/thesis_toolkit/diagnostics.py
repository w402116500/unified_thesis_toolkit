from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from .markdown import split_markdown_sections
from .quality import read_text, scan_section_text, strip_markdown_for_quality, summarize_quality_records, write_json


VENDOR_DIR = Path(__file__).resolve().parent / "vendor" / "humanize_chinese"
if str(VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(VENDOR_DIR))

import academic_cn as humanize_academic  # type: ignore  # noqa: E402
import detect_cn as humanize_detect  # type: ignore  # noqa: E402


def utc_now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def plain_issues(issues: Mapping) -> dict:
    result = {}
    for key, items in issues.items():
        result[key] = [
            {
                "text": item.get("text"),
                "count": item.get("count", 1),
                "severity": item.get("severity"),
            }
            for item in items
        ]
    return result


def issue_count(issues: Mapping, *keys: str) -> int:
    if keys:
        return sum(len([item for item in issues.get(key, []) if item.get("severity") != "info"]) for key in keys)
    return sum(len([item for item in items if item.get("severity") != "info"]) for items in issues.values())


def detect_general(text: str, sentence_count: int = 5) -> dict:
    issues, metrics = humanize_detect.detect_patterns(text)
    score = humanize_detect.calculate_score(issues, metrics)
    return {
        "score": score,
        "level": humanize_detect.score_to_level(score),
        "metrics": metrics,
        "issue_count": issue_count(issues),
        "issues": plain_issues(issues),
        "worst_sentences": humanize_detect.analyze_sentences(text, top_n=sentence_count),
    }


def detect_academic(text: str) -> dict:
    issues, metrics = humanize_academic.detect_academic(text)
    score = humanize_academic.calculate_academic_score(issues)
    return {
        "score": score,
        "level": humanize_academic.score_to_level(score),
        "metrics": metrics,
        "issue_count": issue_count(issues),
        "issues": plain_issues(issues),
    }


def clamp(value: float, low: int = 0, high: int = 100) -> int:
    return int(max(low, min(high, round(value))))


def five_dimension_diagnostic(quality: dict, general: dict, academic: dict) -> dict:
    quality_5d = quality["quality_5d"]
    sentence_stats = quality["sentence_stats"]
    vocab = quality["vocabulary_stats"]
    general_issues = general["issues"]
    academic_issues = academic["issues"]
    academic_metrics = academic["metrics"]

    sentence_regularity = clamp(
        (10 - quality_5d["rhythm"]) * 8
        + issue_count(general_issues, "three_part_structure", "low_burstiness", "uniform_paragraphs") * 8
        + issue_count(academic_issues, "paragraph_uniformity", "low_topic_diffusion") * 8
    )
    connector_density = clamp(
        academic_metrics.get("connector_density", 0) * 16
        + issue_count(general_issues, "mechanical_connectors", "filler_phrases", "template_sentences") * 6
        + issue_count(academic_issues, "connector_density") * 10
    )
    voice_characteristics = clamp(
        (10 - quality_5d["directness"]) * 7
        + issue_count(academic_issues, "passive_overuse", "certainty_overuse") * 9
    )
    ttr = vocab.get("ttr", 0)
    vocabulary_diversity = clamp(
        max(0, 0.65 - ttr) * 100
        + issue_count(general_issues, "empty_grand_words", "ai_high_freq_words") * 5
        + issue_count(academic_issues, "synonym_poverty", "ai_academic_phrases") * 5
    )
    argumentation_depth = clamp(
        (10 - quality_5d["naturalness"]) * 6
        + issue_count(academic_issues, "citation_integration", "data_template", "perfect_conclusion", "low_topic_diffusion") * 8
        + max(0, sentence_stats.get("long_count", 0) - sentence_stats.get("medium_count", 0)) * 2
    )

    dimensions = {
        "sentence_regularity": {
            "label": "句式规整度",
            "risk": sentence_regularity,
            "basis": "句长节奏、三段式、段落均匀度、主题扩散度",
        },
        "connector_density": {
            "label": "逻辑词密度",
            "risk": connector_density,
            "basis": "机械连接词、模板过渡、学术连接词密度",
        },
        "voice_characteristics": {
            "label": "语态特征",
            "risk": voice_characteristics,
            "basis": "被动句式、无主直接性、确定性表达",
        },
        "vocabulary_diversity": {
            "label": "词汇多样性",
            "risk": vocabulary_diversity,
            "basis": "TTR、空泛大词、高频模板词、同义表达贫乏",
        },
        "argumentation_depth": {
            "label": "论证深度",
            "risk": argumentation_depth,
            "basis": "引用整合、数据模板、结论留白、段间主题推进",
        },
    }
    weighted = (
        sentence_regularity * 0.25
        + connector_density * 0.20
        + voice_characteristics * 0.15
        + vocabulary_diversity * 0.15
        + argumentation_depth * 0.25
    )
    return {
        "note": "本地五维诊断分数用于定位写作质量风险，不代表外部检测器结论。",
        "overall_risk": clamp(weighted),
        "dimensions": dimensions,
    }


def diagnose_text(text: str, metadata: dict | None = None) -> dict:
    metadata = dict(metadata or {})
    cleaned = strip_markdown_for_quality(text)
    quality = scan_section_text(text, metadata)
    general = detect_general(cleaned)
    academic = detect_academic(cleaned)
    five_dim = five_dimension_diagnostic(quality, general, academic)
    return {
        **metadata,
        "visible_length": quality["visible_length"],
        "quality": quality,
        "general_diagnostic": general,
        "academic_diagnostic": academic,
        "aigc_detector_five_dimension": five_dim,
        "recommendations": build_recommendations(quality, general, academic, five_dim),
    }


def build_recommendations(quality: dict, general: dict, academic: dict, five_dim: dict) -> list[str]:
    recommendations = list(quality.get("recommendations", []))
    dimensions = five_dim["dimensions"]
    ranked = sorted(dimensions.values(), key=lambda item: item["risk"], reverse=True)
    for item in ranked[:3]:
        if item["risk"] >= 30:
            recommendations.append(f"优先复核{item['label']}：{item['basis']}。")
    if general["worst_sentences"]:
        recommendations.append("结合 `worst_sentences` 优先处理命中模板短语的句子。")
    if academic["score"] >= 50:
        recommendations.append("学术专项诊断偏高，建议重点检查被动句式、连接词密度和引用/数据模板。")
    return list(dict.fromkeys(recommendations))


def diagnose_source_dir(source_dir: Path, only_file: str | None = None, only_block_index: int | None = None) -> list[dict]:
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
            records.append(diagnose_text(section.body, metadata))
    return records


def summarize_diagnostics(records: list[dict]) -> dict:
    if not records:
        return {
            "sections": 0,
            "average_quality_total": None,
            "average_general_score": None,
            "average_academic_score": None,
            "average_five_dim_risk": None,
            "highest_risk_sections": [],
        }
    return {
        "sections": len(records),
        "average_quality_total": round(sum(item["quality"]["quality_5d"]["total_50"] for item in records) / len(records), 2),
        "average_general_score": round(sum(item["general_diagnostic"]["score"] for item in records) / len(records), 2),
        "average_academic_score": round(sum(item["academic_diagnostic"]["score"] for item in records) / len(records), 2),
        "average_five_dim_risk": round(
            sum(item["aigc_detector_five_dimension"]["overall_risk"] for item in records) / len(records), 2
        ),
        "highest_risk_sections": [
            {
                "file": item["file"],
                "block_index": item["block_index"],
                "title": item["title"],
                "five_dim_risk": item["aigc_detector_five_dimension"]["overall_risk"],
                "general_score": item["general_diagnostic"]["score"],
                "academic_score": item["academic_diagnostic"]["score"],
            }
            for item in sorted(
                records,
                key=lambda record: (
                    -record["aigc_detector_five_dimension"]["overall_risk"],
                    -record["academic_diagnostic"]["score"],
                ),
            )[:20]
        ],
    }


def write_diagnostics_markdown(path: Path, payload: dict) -> None:
    summary = payload["summary"]
    lines = [
        "# Comprehensive Diagnostics",
        "",
        f"- created_at: `{payload['created_at']}`",
        f"- source_dir: `{payload['source_dir']}`",
        f"- sections: `{summary['sections']}`",
        f"- average_quality_total: `{summary['average_quality_total']}`",
        f"- average_general_score: `{summary['average_general_score']}`",
        f"- average_academic_score: `{summary['average_academic_score']}`",
        f"- average_five_dim_risk: `{summary['average_five_dim_risk']}`",
        "",
        "## Highest Risk Sections",
        "",
        "| File | Section | Title | 5D Risk | General | Academic |",
        "|---|---:|---|---:|---:|---:|",
    ]
    for item in summary["highest_risk_sections"]:
        lines.append(
            "| {file} | {block_index} | {title} | {five_dim_risk} | {general_score} | {academic_score} |".format(
                file=item["file"],
                block_index=item["block_index"],
                title=item["title"].replace("|", "\\|"),
                five_dim_risk=item["five_dim_risk"],
                general_score=item["general_score"],
                academic_score=item["academic_score"],
            )
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_diagnostics_payload(source_label: str | Path, records: list[dict], file_name: str | None, section: int | None) -> dict:
    quality_records = [item["quality"] for item in records]
    return {
        "created_at": utc_now(),
        "source_dir": str(source_label),
        "file": file_name,
        "section": section,
        "summary": summarize_diagnostics(records),
        "quality_summary": summarize_quality_records(quality_records),
        "sections": records,
    }
