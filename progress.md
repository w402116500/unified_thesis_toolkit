## 2026-04-30 Toolkit Git Root Fix

- Corrected the repository boundary so Git is now initialized inside `unified_thesis_toolkit/` rather than the parent workspace.
- Created `unified_thesis_toolkit/.gitignore` to ignore local virtualenv, `outputs/`, Python cache files, and `.claude/`.
- Added GitHub remote `origin` pointing to `https://github.com/w402116500/unified_thesis_toolkit.git` for the toolkit-local repository.

## 2026-04-30 Git Setup

- Confirmed the configured Git identity is `Geek_L <402116500@qq.com>`.
- Initialized a new Git repository at the project root and renamed the default branch to `main`.
- Added GitHub remote `origin` pointing to `https://github.com/w402116500/unified_thesis_toolkit.git`.
- Expanded `.gitignore` to keep local environment files and generated artifacts out of version control.

## 2026-04-30 Default Model Switch

- Compared the same target section under the default author-revision prompt across `deepseek-v4-pro`, `gemini-3-flash-preview`, and `qwen3-max-2026-01-23`.
- `deepseek-v4-pro` reproduced a pass in round 1 with external score `0`; Gemini reproduced a failed best score of `92.43`, and Qwen reproduced a failed best score of `93.42`.
- Updated root `model_config.json` so the default rewrite model is now `deepseek-v4-pro`.

## 2026-04-29

- Created planning files inside `unified_thesis_toolkit/`.
- Confirmed current project state before deeper fusion.
- Inspected reusable code and templates from the three reference projects.
- Copied humanize diagnostic scripts/data and DOCX helper into the unified package.
- Implemented new unified CLI commands: `diagnose`, `workspace`, and `docx`.
- Updated `README.md`, `toolkit_config.json`, `requirements.txt`, and `pyproject.toml` for the new commands and dependency.
- Ran syntax checks with `PYTHONPATH=unified_thesis_toolkit/src python3 -m py_compile unified_thesis_toolkit/src/thesis_toolkit/*.py unified_thesis_toolkit/src/thesis_toolkit/vendor/humanize_chinese/*.py`.
- Ran `./unified_thesis_toolkit/thesis-toolkit doctor --json` and `./unified_thesis_toolkit/thesis-toolkit doctor`; both returned `status: ok`.
- Ran `./unified_thesis_toolkit/thesis-toolkit diagnose --file 01-绪论.md --section 1 --output outputs/diagnostics/smoke_01_1.json --summary outputs/diagnostics/smoke_01_1.md`; it produced one-section diagnostic JSON and Markdown outputs.
- Ran `./unified_thesis_toolkit/thesis-toolkit workspace --output-dir outputs/workspaces/smoke`; it produced a master overview, manifest, and 10 chapter task records.
- Ran DOCX smoke tests with `docx read`, `docx analyze`, `docx formatted-write`, and `docx replace`; outputs stayed under `outputs/docx/` when writing.
- Checked selected generated JSON/Markdown/workspace files for absolute path leakage with `rg`; no absolute path matches were found.
- Removed generated `__pycache__` directories from the unified package after syntax checks.
- Re-tested config-driven defaults with `./unified_thesis_toolkit/thesis-toolkit diagnose --file 01-绪论.md --section 1`; output stayed under `outputs/diagnostics/`.
- Re-tested DOCX default replace output without `--output`; output stayed under `outputs/docx/`.
- Re-ran syntax checks and removed regenerated `__pycache__` directories.

## 2026-04-29 Test Smoke

- Ran `./unified_thesis_toolkit/thesis-toolkit --help`; unified commands were listed.
- Ran `./unified_thesis_toolkit/thesis-toolkit doctor --json`; status was `ok`.
- Ran package syntax checks with `py_compile`; passed.
- Ran `scan`, `diagnose`, `workspace`, `run --mode scan-only`, `report`, `pilot --dry-run`, and DOCX read/analyze/formatted-write tests.
- Ran QuillBot-backed `score --file 01-绪论.md --section 1`; saved session worked and returned `status=scored`.
- Verified key JSON outputs parse with `json.tool`.
- Checked test outputs for absolute path leakage; no matches were found.
- Removed regenerated `__pycache__` directories after tests.

## 2026-04-29 Under-30 Trial

- Ran single-section QuillBot baseline for `01-绪论.md` section 1 with threshold `30`; baseline score was `96.8`.
- Ran `rewrite` for the same section with `max_rounds_per_section=4`; the section did not reach the target and ended as `failed_section`.
- Attempt scores were `94.93`, `95.81`, `97.51`, and `98.4`; the best attempt was round 1.
- Independently rescored the final output and best-attempt output; final score was `98.4`, best-attempt score was `94.93`.
- Ran final local `diagnose`; final quality total was `47.0` and average five-dimension risk was `11.0`.
- Wrote trial summary to `outputs/under30_trial/under30_trial_summary.md`.

## 2026-04-29 Qwen3-Max Trial Start

- Added a new planning phase for an isolated `qwen3-max-2026-01-23` single-section trial.
- The trial keeps the same target section, threshold `30`, and QuillBot scoring method, but uses a fresh output directory.
- Added unified CLI passthrough options for rewrite model overrides: `--model`, `--base-url`, `--temperature`, and `--max-output-tokens`.
- Ran `qwen3-max-2026-01-23` rewrite trial for `01-绪论.md` section 1; the section ended as `failed_section`.
- Attempt scores were `96.48`, `94.35`, `94.11`, and `94.79`; independent final score was `94.79`, independent best-attempt score was `94.11`.
- Ran final local `diagnose`; final quality total was `41.0` and average five-dimension risk was `16.0`.
- Wrote trial summary to `outputs/model_trials/qwen3_max_20260123_under30/qwen3_max_trial_summary.md`.

## 2026-04-29 Structural Strategy Trial Start

- Added `prompts/structural_academic_rewrite_prompt.md` as a structural academic rewrite strategy instead of the previous local-polish prompt.
- Extended unified `rewrite` with `--prompt-file`, `--model-config`, `--key-file`, `--min-visible-ratio`, and `--min-sentence-ratio` passthroughs so strategy trials can run through the new project entrypoint.
- Ran structural strategy with `qwen3-max-2026-01-23`; attempt scores were `93.56`, `96.03`, `95.69`, and `94.77`, so it still failed the threshold.
- Ran structural strategy with `claude-opus-4-5-20251101`; attempt scores were `96.90`, `97.19`, `96.19`, and `97.07`, so it also failed the threshold.
- Updated `rewrite_sections_iterative.py` so failed multi-round runs keep the best scored attempt in the output file instead of leaving the final round when the final round is worse.
- Tested an author-style manual revision of the same section; independent external score was `0`, with local quality total `50.0` and average five-dimension risk `7.0`.
- Added `prompts/author_revision_prompt.md` and changed the unified default prompt to this author-revision strategy.
- Ran the default author-revision prompt through `qwen3-max-2026-01-23` without passing `--prompt-file`; it used `prompts/author_revision_prompt.md`, passed on round 4, and independently rescored at `0`.
- Added `prompts/author_revision_strict_prompt.md` as a stricter optional variant; its Qwen trial did not pass and selected the best failed round with score `94.04`.
- Updated `README.md` with the default `rewrite` command and the conservative prompt override.

## 2026-04-29 DeepSeek Trial Start

- Queried the gateway model list and found 15 DeepSeek model IDs.
- Short probes showed `deepseek-v4-pro` and `deepseek-v3-250324` return clean chat-completions text; `deepseek-v3.2-251201`, `deepseek-v4-flash`, `deepseek-chat`, and `deepseek-reasoner` returned reasoning or extra conversational text under the current probe.
- Started an isolated `deepseek-v4-pro` single-section author-revision trial for `01-绪论.md` section 1.
- Ran `deepseek-v4-pro` with the default author-revision prompt; it passed on round 1 and independently rescored at `0`.
- Ran `deepseek-v4-pro` with the strict author-revision prompt; it failed after four rounds, selected the best scored failed attempt, and independently rescored at `93.06`.
