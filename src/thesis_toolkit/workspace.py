from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from .markdown import split_markdown_sections
from .quality import read_text, scan_section_text, summarize_quality_records, visible_length


def utc_now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def safe_stem(name: str) -> str:
    stem = Path(name).stem
    stem = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", stem)
    return stem.strip("_") or "chapter"


def collect_chapters(source_dir: Path) -> list[dict]:
    chapters = []
    for file_path in sorted(source_dir.glob("*.md")):
        if file_path.name == "REFERENCES.md":
            continue
        text = read_text(file_path)
        sections = split_markdown_sections(text)
        records = []
        for section in sections:
            metadata = {
                "section_id": f"{file_path.name}::{section.index}::{section.title}",
                "file": file_path.name,
                "block_index": section.index,
                "title": section.title,
                "level": section.level,
            }
            records.append(scan_section_text(section.body, metadata))
        chapters.append(
            {
                "file": file_path.name,
                "title": Path(file_path.name).stem,
                "section_count": len(sections),
                "visible_length": visible_length(text),
                "sections": records,
                "summary": summarize_quality_records(records),
            }
        )
    return chapters


def priority_for_chapter(index: int, chapter: dict) -> str:
    title = chapter["title"]
    if "摘要" in title or "Abstract" in title:
        return "P0"
    if index in {1, 4, 5, 6}:
        return "P1"
    return "P2"


def strategy_for_chapter(chapter: dict) -> str:
    summary = chapter["summary"]
    if summary["average_template_density"] is not None and summary["average_template_density"] > 10:
        return "模板清理 + 最小干预润色"
    if summary["average_sentence_std"] is not None and summary["average_sentence_std"] < 8:
        return "句式节奏修正 + 语义深度修正"
    return "最小干预学术润色"


def build_master_overview(chapters: list[dict], source_label: str) -> str:
    total_sections = sum(chapter["section_count"] for chapter in chapters)
    total_visible = sum(chapter["visible_length"] for chapter in chapters)
    lines = [
        "# 论文总揽与优化规划",
        "",
        f"- created_at: `{utc_now()}`",
        f"- source_dir: `{source_label}`",
        f"- chapters: `{len(chapters)}`",
        f"- sections: `{total_sections}`",
        f"- visible_length: `{total_visible}`",
        "",
        "## 章节状态矩阵",
        "",
        "| 章节ID | 文件 | 小节数 | 优先级 | 本地质量均分 | 模板密度 | 句长标准差 | 优化策略 | 状态 |",
        "|---|---|---:|---|---:|---:|---:|---|---|",
    ]
    for index, chapter in enumerate(chapters, start=1):
        summary = chapter["summary"]
        lines.append(
            "| CH{idx:02d} | {file} | {section_count} | {priority} | {quality} | {density} | {std} | {strategy} | ⏳待处理 |".format(
                idx=index,
                file=chapter["file"],
                section_count=chapter["section_count"],
                priority=priority_for_chapter(index, chapter),
                quality=summary["average_quality_total"],
                density=summary["average_template_density"],
                std=summary["average_sentence_std"],
                strategy=strategy_for_chapter(chapter),
            )
        )
    lines.extend(
        [
            "",
            "## 全局优化目标",
            "",
            "- [ ] 完成本地质量扫描和五维诊断。",
            "- [ ] 优先处理模板密度高、句式节奏偏单一的小节。",
            "- [ ] 保留引用、术语、表格、代码块和事实边界。",
            "- [ ] 每轮改写后生成质量对比和报告。",
            "",
            "## 进度追踪",
            "",
            "```",
            f"[░░░░░░░░░░] 0% (0/{len(chapters)} 章已完成)",
            "```",
            "",
            "## 章节任务文档",
            "",
        ]
    )
    for index, chapter in enumerate(chapters, start=1):
        task_name = f"chapters/chapter_{index:02d}_{safe_stem(chapter['file'])}.md"
        lines.append(f"- [ ] [{chapter['file']}]({task_name})")
    return "\n".join(lines) + "\n"


def build_chapter_task(index: int, chapter: dict) -> str:
    summary = chapter["summary"]
    lines = [
        f"# Chapter CH{index:02d}: {chapter['title']} 优化任务",
        "",
        "> 返回总揽: [thesis_master_overview.md](../thesis_master_overview.md)",
        "",
        "## 基本信息",
        "",
        f"- file: `{chapter['file']}`",
        f"- priority: `{priority_for_chapter(index, chapter)}`",
        f"- section_count: `{chapter['section_count']}`",
        f"- visible_length: `{chapter['visible_length']}`",
        f"- status: `pending`",
        "",
        "## 本地质量摘要",
        "",
        f"- average_quality_total: `{summary['average_quality_total']}`",
        f"- average_template_density: `{summary['average_template_density']}`",
        f"- average_sentence_std: `{summary['average_sentence_std']}`",
        f"- review_needed: `{summary['review_needed']}`",
        f"- rewrite_needed: `{summary['rewrite_needed']}`",
        "",
        "## 小节清单",
        "",
        "| Index | Title | Quality | Grade | Template Density | Main Recommendation |",
        "|---:|---|---:|---|---:|---|",
    ]
    for section in chapter["sections"]:
        recommendation = section["recommendations"][0] if section["recommendations"] else ""
        lines.append(
            "| {idx} | {title} | {quality} | {grade} | {density} | {rec} |".format(
                idx=section["block_index"],
                title=section["title"].replace("|", "\\|"),
                quality=section["quality_5d"]["total_50"],
                grade=section["quality_5d"]["grade"],
                density=section["template_phrase_hits"]["density_per_1000_chars"],
                rec=recommendation.replace("|", "\\|"),
            )
        )
    lines.extend(
        [
            "",
            "## 优化策略",
            "",
            f"- recommended_strategy: `{strategy_for_chapter(chapter)}`",
            "- constraints: 保留事实、引用、术语、表格、代码块和章节结构。",
            "- validation: 改写后运行 `thesis-toolkit diagnose` 或 `thesis-toolkit run --dry-run` 复核。",
            "",
            "## 执行记录",
            "",
            "| Time | Action | Result | Notes |",
            "|---|---|---|---|",
        ]
    )
    return "\n".join(lines) + "\n"


def create_workspace(source_dir: Path, output_dir: Path, source_label: str | None = None) -> dict:
    chapters = collect_chapters(source_dir)
    display_source = source_label or str(source_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    chapter_dir = output_dir / "chapters"
    chapter_dir.mkdir(parents=True, exist_ok=True)

    overview_path = output_dir / "thesis_master_overview.md"
    overview_path.write_text(build_master_overview(chapters, display_source), encoding="utf-8")

    chapter_records = []
    for index, chapter in enumerate(chapters, start=1):
        task_path = chapter_dir / f"chapter_{index:02d}_{safe_stem(chapter['file'])}.md"
        task_path.write_text(build_chapter_task(index, chapter), encoding="utf-8")
        chapter_records.append(
            {
                "chapter_id": f"CH{index:02d}",
                "file": chapter["file"],
                "task_file": str(task_path.relative_to(output_dir)),
                "priority": priority_for_chapter(index, chapter),
                "strategy": strategy_for_chapter(chapter),
                "status": "pending",
            }
        )

    manifest = {
        "created_at": utc_now(),
        "source_dir": display_source,
        "overview": str(overview_path.relative_to(output_dir)),
        "chapters": chapter_records,
    }
    (output_dir / "workspace_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest
