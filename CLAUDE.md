# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development commands

Run commands from `unified_thesis_toolkit/`.

### Environment setup

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r ../requirements.txt
pip install -e .
python -m playwright install chromium
```

### Primary CLI entrypoint

Prefer wrapper script because it changes into toolkit root and prepends `src/` to `sys.path`.

```bash
./thesis-toolkit --help
./thesis-toolkit doctor
./thesis-toolkit doctor --json
```

### Common workflow commands

```bash
./thesis-toolkit scan
./thesis-toolkit scan --file 01-绪论.md --section 1
./thesis-toolkit diagnose --file 01-绪论.md --section 1
./thesis-toolkit workspace --output-dir outputs/workspaces/latest
./thesis-toolkit rewrite --file 01-绪论.md --section 1 --output-dir outputs/polished_iterative
./thesis-toolkit pilot --dry-run --run-id smoke_pilot
./thesis-toolkit run --mode pilot --dry-run --run-id smoke_run
./thesis-toolkit report --run-dir outputs/runs/smoke_run
```

### DOCX commands

```bash
./thesis-toolkit docx read ../thesis-workspace_windows_final.docx
./thesis-toolkit docx analyze ../thesis-workspace_windows_final.docx
printf '替换后的段落文本\n' | ./thesis-toolkit docx replace ../thesis-workspace_windows_final.docx --paragraph-index 1
printf '# 标题\n\n正文段落\n' | ./thesis-toolkit docx formatted-write outputs/docx/sample.docx
```

### Validation

No dedicated test suite or lint config is present in this repository. Existing project docs record validation with syntax checks plus CLI smoke runs.

```bash
python3 -m py_compile src/thesis_toolkit/*.py src/thesis_toolkit/vendor/humanize_chinese/*.py
./thesis-toolkit doctor --json
./thesis-toolkit diagnose --file 01-绪论.md --section 1
./thesis-toolkit workspace --output-dir outputs/workspaces/smoke
```

## Architecture overview

This repository is unified Python CLI for Markdown thesis diagnosis, rewrite orchestration, report generation, and DOCX utilities. Runtime code is intentionally concentrated under `src/thesis_toolkit/`; reference material and generated artifacts stay outside package code.

### Big picture

- `thesis-toolkit` is thin launcher script. It `chdir`s into repository root and inserts `src/` into `sys.path`, so local development should use it instead of depending on editable install behavior.
- `src/thesis_toolkit/cli.py` is orchestration hub. It defines all subcommands and routes work into local modules or legacy root-level scripts.
- `src/thesis_toolkit/config.py` merges three config layers: hardcoded defaults, legacy root files (`model_config.json`, `strategy_config.json`), and `toolkit_config.json`. Many default paths are intentionally relative to parent workspace, not only this directory.
- `src/thesis_toolkit/legacy.py` is compatibility bridge back to parent project root. `score`, `pilot`, `rewrite`, and strategy part of `run` still delegate to legacy scripts like `score_blocks.py`, `strategy_runner.py`, and `rewrite_sections_iterative.py` outside this directory.
- `outputs/` is canonical destination for generated scans, diagnostics, workspaces, reports, trial outputs, and DOCX artifacts.

### Core module roles

- `markdown.py`: shared Markdown parsing primitives. Section-oriented commands use `##`/`###` headings as canonical split points; `--section` refers to this 1-based parsed section index.
- `quality.py`: local writing-quality engine. It strips Markdown noise, splits sentences, computes phrase/pattern hits from `data/patterns_cn.json`, and produces five local quality dimensions plus recommendations.
- `diagnostics.py`: higher-level diagnostic composition layer. It combines local `quality.py` scoring with vendorized `humanize-chinese` detectors and emits AIGC-style five-dimension risk reports.
- `workspace.py`: converts chapter inventory plus local quality summaries into thesis-optimizer-style planning artifacts (`thesis_master_overview.md`, chapter task files, `workspace_manifest.json`).
- `reporting.py`: builds top-level run report by combining `quality_scan.json` with strategy summary output from strategy runs.
- `docx_tools.py`: migrated DOCX adapter used by `docx` subcommands. `python-docx` is optional at import time and only required when DOCX commands run.

### Vendor and reference layout

- `src/thesis_toolkit/vendor/humanize_chinese/` contains runtime-vendored detector code and JSON data. `diagnostics.py` temporarily injects this directory into `sys.path` and imports `academic_cn` / `detect_cn` directly.
- `docs/reference/` is traceability store for absorbed material from `humanize-chinese`, `thesis-optimizer`, and `AIGC-Detector-Pro`. Future runtime changes should go into `src/thesis_toolkit/`, not back into reference trees.
- `prompts/` holds rewrite prompts. Current default rewrite prompt in `toolkit_config.json` is `prompts/author_revision_prompt.md`; conservative fallback is `prompts/three_project_academic_prompt.md`; stricter preservation variant is `prompts/author_revision_strict_prompt.md`.

### Important operational constraints

- `doctor` treats `key_file` as optional for status, but most model-backed rewrite flows still need parent-level config files and keys to actually run.
- Because config paths are relative, changing working directory assumptions or converting paths to absolute paths can break compatibility with parent workspace and legacy runners.
- `pilot` ignores `--file` and `--section`; only inventory/sample-level runs are supported there.
- `run` always performs local scan first, then optionally runs legacy strategy workflow, then writes `report.md`.
- Generated reports and manifests are expected to preserve relative paths rather than leaking machine-specific absolute paths.

# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
