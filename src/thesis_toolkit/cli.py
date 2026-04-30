from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .config import load_toolkit_config
from .diagnostics import build_diagnostics_payload, diagnose_source_dir, write_diagnostics_markdown
from .legacy import project_root, run_legacy_script, toolkit_root
from .quality import scan_source_dir, summarize_quality_records, write_json, write_summary_md
from .reporting import write_report
from .workspace import create_workspace


def utc_run_id() -> str:
    return datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")


def add_common_source_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--source-dir", help="Markdown chapter directory. Defaults to toolkit_config.json or polished_v3.")
    parser.add_argument("--file", help="Only process one markdown file name.")
    parser.add_argument("--section", "--block-index", dest="section", type=int, help="Only process one 1-based section index.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="thesis-toolkit", description="Unified Markdown thesis polishing toolkit.")
    parser.add_argument("--config", default="toolkit_config.json", help="Unified toolkit config path.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan = subparsers.add_parser("scan", help="Run local Markdown thesis quality scan.")
    add_common_source_args(scan)
    scan.add_argument("--output", help="JSON output path.")
    scan.add_argument("--summary", help="Markdown summary output path.")

    diagnose = subparsers.add_parser("diagnose", help="Run comprehensive local writing diagnostics.")
    add_common_source_args(diagnose)
    diagnose.add_argument("--output", help="JSON output path.")
    diagnose.add_argument("--summary", help="Markdown summary output path.")

    score = subparsers.add_parser("score", help="Run external section scoring through the legacy scorer.")
    add_common_source_args(score)
    score.add_argument("--output", help="Scores JSON output path.")
    score.add_argument("--threshold", type=float, help="External score threshold.")
    score.add_argument("--split-mode", choices=["section", "block"], default="section")

    pilot = subparsers.add_parser("pilot", help="Run strategy pilot workflow.")
    add_common_source_args(pilot)
    pilot.add_argument("--dry-run", action="store_true")
    pilot.add_argument("--run-id")
    pilot.add_argument("--output-root")
    pilot.add_argument("--strategy", action="append", help="Strategy id. Can be repeated.")

    rewrite = subparsers.add_parser("rewrite", help="Run section-by-section rewrite workflow.")
    add_common_source_args(rewrite)
    rewrite.add_argument("--output-dir", default="outputs/polished_iterative")
    rewrite.add_argument("--state-file")
    rewrite.add_argument("--threshold", type=float)
    rewrite.add_argument("--max-rounds-per-section", type=int)
    rewrite.add_argument("--model-config", help="Override rewrite model config path.")
    rewrite.add_argument("--model", help="Override rewrite model id.")
    rewrite.add_argument("--base-url", help="Override chat completions endpoint.")
    rewrite.add_argument("--key-file", help="Override rewrite API key file path.")
    rewrite.add_argument("--prompt-file", help="Override rewrite prompt file.")
    rewrite.add_argument("--temperature", type=float, help="Override rewrite sampling temperature.")
    rewrite.add_argument("--max-output-tokens", type=int, help="Override rewrite output token budget.")
    rewrite.add_argument(
        "--min-visible-ratio",
        type=float,
        help="Override minimum visible-length ratio against the original section body.",
    )
    rewrite.add_argument(
        "--min-sentence-ratio",
        type=float,
        help="Override minimum sentence-count ratio against the original section body.",
    )

    run = subparsers.add_parser("run", help="Run local scan plus optional strategy workflow.")
    add_common_source_args(run)
    run.add_argument("--run-id")
    run.add_argument("--output-root")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--mode", choices=["scan-only", "pilot", "full"], default="pilot")

    report = subparsers.add_parser("report", help="Build a Markdown report for a run directory.")
    report.add_argument("--run-dir", required=True)
    report.add_argument("--output")

    workspace = subparsers.add_parser("workspace", help="Generate thesis-optimizer style chapter task workspace.")
    workspace.add_argument("--source-dir", help="Markdown chapter directory. Defaults to toolkit_config.json or polished_v3.")
    workspace.add_argument("--output-dir", help="Workspace output directory.")

    docx = subparsers.add_parser("docx", help="Read, inspect, and write DOCX documents.")
    docx_subparsers = docx.add_subparsers(dest="docx_command", required=True)
    docx_read = docx_subparsers.add_parser("read", help="Print numbered non-empty paragraphs.")
    docx_read.add_argument("file")
    docx_analyze = docx_subparsers.add_parser("analyze", help="Print template and structure metadata.")
    docx_analyze.add_argument("file")
    docx_replace = docx_subparsers.add_parser("replace", help="Replace one paragraph from stdin.")
    docx_replace.add_argument("file")
    docx_replace.add_argument("--paragraph-index", "-p", required=True, type=int)
    docx_replace.add_argument("--output", help="Output DOCX path. Defaults to outputs/docx/<name>_rewritten.docx.")
    docx_write = docx_subparsers.add_parser("write", help="Write plain stdin text to a DOCX file.")
    docx_write.add_argument("file")
    docx_formatted = docx_subparsers.add_parser("formatted-write", help="Write Markdown-like stdin text to a formatted DOCX file.")
    docx_formatted.add_argument("file")
    docx_formatted.add_argument("--template", help="Optional DOCX template path.")

    doctor = subparsers.add_parser("doctor", help="Check project configuration and required runtime files.")
    doctor.add_argument("--json", action="store_true", help="Print machine-readable status.")
    return parser


def resolve_source_dir(config: dict, requested: str | None) -> str:
    return requested or config["paths"]["source_dir"]


def resolve_toolkit_path(value: str | Path, base: Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else base / path


def relative_path(path: Path, base: Path) -> str:
    return os.path.relpath(path, base)


def legacy_path(path: Path, workspace_root: Path) -> str:
    return relative_path(path, workspace_root)


def command_scan(args, config: dict, base: Path) -> int:
    source_label = resolve_source_dir(config, args.source_dir)
    source_dir = resolve_toolkit_path(source_label, base)
    output = resolve_toolkit_path(args.output, base) if args.output else base / "outputs/quality_scans" / f"{source_dir.name}_quality.json"
    if args.file:
        output = resolve_toolkit_path(args.output, base) if args.output else base / "outputs/quality_scans" / f"{Path(args.file).stem}_quality.json"
    if args.section is not None and args.output is None:
        output = output.with_name(f"{output.stem}_section{args.section}{output.suffix}")
    summary = resolve_toolkit_path(args.summary, base) if args.summary else output.with_suffix(".md")
    sections = scan_source_dir(source_dir, args.file, args.section)
    payload = {
        "created_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "source_dir": source_label,
        "file": args.file,
        "section": args.section,
        "summary": summarize_quality_records(sections),
        "sections": sections,
    }
    write_json(output, payload)
    write_summary_md(summary, payload)
    print(json.dumps({"status": "completed", "output": relative_path(output, base), "summary": relative_path(summary, base), "sections": len(sections)}, ensure_ascii=False))
    return 0


def command_diagnose(args, config: dict, base: Path) -> int:
    source_label = resolve_source_dir(config, args.source_dir)
    source_dir = resolve_toolkit_path(source_label, base)
    output_name = Path(args.file).stem if args.file else Path(source_label).name
    if args.section is not None:
        output_name = f"{output_name}_section{args.section}"
    diagnostics_root = resolve_toolkit_path(config["paths"].get("diagnostics_output_root", "outputs/diagnostics"), base)
    output = resolve_toolkit_path(args.output, base) if args.output else diagnostics_root / f"{output_name}_diagnostics.json"
    summary = resolve_toolkit_path(args.summary, base) if args.summary else output.with_suffix(".md")
    records = diagnose_source_dir(source_dir, args.file, args.section)
    payload = build_diagnostics_payload(source_label, records, args.file, args.section)
    write_json(output, payload)
    write_diagnostics_markdown(summary, payload)
    print(
        json.dumps(
            {
                "status": "completed",
                "output": relative_path(output, base),
                "summary": relative_path(summary, base),
                "sections": len(records),
            },
            ensure_ascii=False,
        )
    )
    return 0


def command_score(args, config: dict, base: Path, workspace_root: Path) -> int:
    source_dir = resolve_toolkit_path(resolve_source_dir(config, args.source_dir), base)
    legacy_args = ["--source-dir", legacy_path(source_dir, workspace_root), "--split-mode", args.split_mode]
    if args.output:
        legacy_args.extend(["--output", legacy_path(resolve_toolkit_path(args.output, base), workspace_root)])
    if args.threshold is not None:
        legacy_args.extend(["--threshold", str(args.threshold)])
    if args.file:
        legacy_args.extend(["--file", args.file])
    if args.section is not None:
        legacy_args.extend(["--block-index", str(args.section)])
    return run_legacy_script("score_blocks.py", legacy_args)


def command_pilot(args, config: dict, base: Path, workspace_root: Path) -> int:
    source_dir = resolve_toolkit_path(resolve_source_dir(config, args.source_dir), base)
    legacy_args = ["--mode", "pilot", "--source-dir", legacy_path(source_dir, workspace_root)]
    if args.dry_run:
        legacy_args.append("--dry-run")
    if args.run_id:
        legacy_args.extend(["--run-id", args.run_id])
    if args.output_root:
        legacy_args.extend(["--output-root", legacy_path(resolve_toolkit_path(args.output_root, base), workspace_root)])
    if args.strategy:
        for strategy_id in args.strategy:
            legacy_args.extend(["--strategy", strategy_id])
    if args.file or args.section:
        print("pilot currently works at inventory/sample level; --file/--section are ignored by the strategy runner.", file=sys.stderr)
    return run_legacy_script("strategy_runner.py", legacy_args)


def command_rewrite(args, config: dict, base: Path, workspace_root: Path) -> int:
    source_dir = resolve_toolkit_path(resolve_source_dir(config, args.source_dir), base)
    output_dir = resolve_toolkit_path(args.output_dir, base)
    legacy_args = ["--source-dir", legacy_path(source_dir, workspace_root), "--output-dir", legacy_path(output_dir, workspace_root)]
    if args.state_file:
        legacy_args.extend(["--state-file", legacy_path(resolve_toolkit_path(args.state_file, base), workspace_root)])
    if args.threshold is not None:
        legacy_args.extend(["--threshold", str(args.threshold)])
    if args.max_rounds_per_section is not None:
        legacy_args.extend(["--max-rounds-per-section", str(args.max_rounds_per_section)])
    if args.model_config:
        legacy_args.extend(["--model-config", legacy_path(resolve_toolkit_path(args.model_config, base), workspace_root)])
    if args.model:
        legacy_args.extend(["--model", args.model])
    if args.base_url:
        legacy_args.extend(["--base-url", args.base_url])
    if args.key_file:
        legacy_args.extend(["--key-file", legacy_path(resolve_toolkit_path(args.key_file, base), workspace_root)])
    prompt_file = args.prompt_file or config["paths"].get("prompt_file")
    if prompt_file:
        legacy_args.extend(["--prompt-file", legacy_path(resolve_toolkit_path(prompt_file, base), workspace_root)])
    if args.temperature is not None:
        legacy_args.extend(["--temperature", str(args.temperature)])
    if args.max_output_tokens is not None:
        legacy_args.extend(["--max-output-tokens", str(args.max_output_tokens)])
    if args.min_visible_ratio is not None:
        legacy_args.extend(["--min-visible-ratio", str(args.min_visible_ratio)])
    if args.min_sentence_ratio is not None:
        legacy_args.extend(["--min-sentence-ratio", str(args.min_sentence_ratio)])
    if args.file:
        legacy_args.extend(["--only-file", args.file])
    if args.section is not None:
        legacy_args.extend(["--only-block-index", str(args.section)])
    return run_legacy_script("rewrite_sections_iterative.py", legacy_args)


def command_run(args, config: dict, base: Path, workspace_root: Path) -> int:
    run_id = args.run_id or utc_run_id()
    output_root = resolve_toolkit_path(args.output_root or config["paths"]["output_root"], base)
    run_dir = output_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    source_label = resolve_source_dir(config, args.source_dir)
    source_dir = resolve_toolkit_path(source_label, base)
    quality_output = run_dir / "quality_scan.json"
    quality_summary = run_dir / "quality_scan.md"
    sections = scan_source_dir(source_dir, args.file, args.section)
    payload = {
        "created_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "source_dir": source_label,
        "file": args.file,
        "section": args.section,
        "summary": summarize_quality_records(sections),
        "sections": sections,
    }
    write_json(quality_output, payload)
    write_summary_md(quality_summary, payload)

    status = {"status": "scan_completed", "run_dir": relative_path(run_dir, base), "sections": len(sections)}
    if args.mode in {"pilot", "full"}:
        strategy_args = [
            "--mode",
            args.mode,
            "--source-dir",
            legacy_path(source_dir, workspace_root),
            "--output-root",
            legacy_path(run_dir / "strategy_runs", workspace_root),
            "--run-id",
            "strategy",
        ]
        if args.dry_run:
            strategy_args.append("--dry-run")
        rc = run_legacy_script("strategy_runner.py", strategy_args)
        status["strategy_returncode"] = rc
        if rc != 0:
            print(json.dumps(status, ensure_ascii=False, indent=2))
            return rc
    report_path = write_report(run_dir, display_base=base)
    status["status"] = "completed"
    status["run_dir"] = relative_path(run_dir, base)
    status["report"] = relative_path(report_path, base)
    print(json.dumps(status, ensure_ascii=False, indent=2))
    return 0


def command_report(args, base: Path) -> int:
    run_dir = resolve_toolkit_path(args.run_dir, base)
    output = resolve_toolkit_path(args.output, base) if args.output else None
    report_path = write_report(run_dir, output, display_base=base)
    print(json.dumps({"status": "completed", "report": relative_path(report_path, base)}, ensure_ascii=False))
    return 0


def command_workspace(args, config: dict, base: Path) -> int:
    source_label = resolve_source_dir(config, args.source_dir)
    source_dir = resolve_toolkit_path(source_label, base)
    output_label = args.output_dir or config["paths"].get("workspace_output_root", "outputs/workspaces/latest")
    output_dir = resolve_toolkit_path(output_label, base)
    manifest = create_workspace(source_dir, output_dir, source_label=source_label)
    print(
        json.dumps(
            {
                "status": "completed",
                "output_dir": relative_path(output_dir, base),
                "manifest": relative_path(output_dir / "workspace_manifest.json", base),
                "overview": relative_path(output_dir / manifest["overview"], base),
                "chapters": len(manifest["chapters"]),
            },
            ensure_ascii=False,
        )
    )
    return 0


def command_docx(args, config: dict, base: Path) -> int:
    from . import docx_tools

    docx_path = resolve_toolkit_path(args.file, base)
    docx_output_root = resolve_toolkit_path(config["paths"].get("docx_output_root", "outputs/docx"), base)
    try:
        if args.docx_command == "read":
            if not docx_path.exists():
                print(f"file not found: {relative_path(docx_path, base)}", file=sys.stderr)
                return 1
            print(docx_tools.read_docx(str(docx_path)))
            return 0
        if args.docx_command == "analyze":
            if not docx_path.exists():
                print(f"file not found: {relative_path(docx_path, base)}", file=sys.stderr)
                return 1
            print(docx_tools.analyze_docx(str(docx_path)))
            return 0
        if args.docx_command == "replace":
            if not docx_path.exists():
                print(f"file not found: {relative_path(docx_path, base)}", file=sys.stderr)
                return 1
            replacement = sys.stdin.read().rstrip("\n")
            output = (
                resolve_toolkit_path(args.output, base)
                if args.output
                else docx_output_root / f"{docx_path.stem}_rewritten{docx_path.suffix or '.docx'}"
            )
            output.parent.mkdir(parents=True, exist_ok=True)
            written = Path(docx_tools.replace_paragraph(str(docx_path), args.paragraph_index, replacement, str(output)))
            print(json.dumps({"status": "completed", "output": relative_path(written, base)}, ensure_ascii=False))
            return 0
        if args.docx_command == "write":
            text = sys.stdin.read()
            docx_path.parent.mkdir(parents=True, exist_ok=True)
            docx_tools.write_docx(str(docx_path), text)
            print(json.dumps({"status": "completed", "output": relative_path(docx_path, base)}, ensure_ascii=False))
            return 0
        if args.docx_command == "formatted-write":
            text = sys.stdin.read()
            template = resolve_toolkit_path(args.template, base) if args.template else None
            docx_path.parent.mkdir(parents=True, exist_ok=True)
            docx_tools.formatted_write_docx(str(docx_path), text, str(template) if template else None)
            payload = {"status": "completed", "output": relative_path(docx_path, base)}
            if template:
                payload["template"] = relative_path(template, base)
            print(json.dumps(payload, ensure_ascii=False))
            return 0
    except ModuleNotFoundError as exc:
        if exc.name == "docx":
            print("python-docx is required. Install with `pip install -r ../requirements.txt`.", file=sys.stderr)
            return 2
        raise
    return 2


def command_doctor(args, config: dict, base: Path, workspace_root: Path) -> int:
    checks = []
    for label, rel_path in [
        ("source_dir", config["paths"]["source_dir"]),
        ("model_config", config["paths"]["model_config"]),
        ("strategy_config", config["paths"]["strategy_config"]),
        ("prompt_file", config["paths"]["prompt_file"]),
        ("key_file", config["paths"]["key_file"]),
    ]:
        path = resolve_toolkit_path(rel_path, base)
        checks.append({"name": label, "path": rel_path, "exists": path.exists()})
    checks.append({"name": "legacy_scripts", "path": relative_path(workspace_root, base), "exists": (workspace_root / "strategy_runner.py").exists()})
    checks.append({"name": "local_patterns", "path": "src/thesis_toolkit/data/patterns_cn.json", "exists": (base / "src/thesis_toolkit/data/patterns_cn.json").exists()})
    checks.append({"name": "humanize_vendor_data", "path": "src/thesis_toolkit/vendor/humanize_chinese/patterns_cn.json", "exists": (base / "src/thesis_toolkit/vendor/humanize_chinese/patterns_cn.json").exists()})
    checks.append({"name": "docx_adapter", "path": "src/thesis_toolkit/docx_tools.py", "exists": (base / "src/thesis_toolkit/docx_tools.py").exists()})
    checks.append({"name": "python_docx", "path": "python-docx", "exists": importlib.util.find_spec("docx") is not None, "optional": True})
    payload = {
        "status": "ok"
        if all(item["exists"] for item in checks if item["name"] != "key_file" and not item.get("optional"))
        else "needs_attention",
        "checks": checks,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"status: {payload['status']}")
        for item in checks:
            mark = "ok" if item["exists"] else "missing"
            suffix = ", optional" if item.get("optional") else ""
            print(f"- {item['name']}: {mark} ({item['path']}{suffix})")
    return 0 if payload["status"] == "ok" else 1


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    base = toolkit_root()
    workspace_root = project_root(base)
    config = load_toolkit_config(base, args.config)

    if args.command == "scan":
        rc = command_scan(args, config, base)
    elif args.command == "diagnose":
        rc = command_diagnose(args, config, base)
    elif args.command == "score":
        rc = command_score(args, config, base, workspace_root)
    elif args.command == "pilot":
        rc = command_pilot(args, config, base, workspace_root)
    elif args.command == "rewrite":
        rc = command_rewrite(args, config, base, workspace_root)
    elif args.command == "run":
        rc = command_run(args, config, base, workspace_root)
    elif args.command == "report":
        rc = command_report(args, base)
    elif args.command == "workspace":
        rc = command_workspace(args, config, base)
    elif args.command == "docx":
        rc = command_docx(args, config, base)
    elif args.command == "doctor":
        rc = command_doctor(args, config, base, workspace_root)
    else:
        parser.error(f"Unknown command: {args.command}")
        rc = 2
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
