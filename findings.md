# Findings

## 2026-04-29 Initial Inventory

- `unified_thesis_toolkit/` currently contains the package skeleton, unified CLI, prompts, copied reference docs, and `patterns_cn.json`.
- Current runtime fusion is partial: `quality.py` uses package-local `data/patterns_cn.json`, while richer `humanize-chinese` scripts and `AIGC-Detector-Pro` DOCX code are not yet runtime modules.
- Existing CLI commands are `scan`, `score`, `pilot`, `rewrite`, `run`, `report`, and `doctor`.
- Root project still contains the original scripts and three original source projects; new runtime code should stay inside `unified_thesis_toolkit/`.

## Candidate Strengths to Fuse

- `humanize-chinese`: rule categories, academic-specific issue detection, ngram/LR statistical features, sentence-level suspect analysis, style script caveats.
- `thesis-optimizer`: minimal-intervention thesis polishing, pattern taxonomy, vocabulary blacklist, 5D evaluation criteria, master/chapter task templates.
- `AIGC-Detector-Pro`: five-dimension report shape, rewrite method taxonomy, DOCX read/write helper, bilingual diagnosis concepts.

## 2026-04-29 Source Code Findings

- `humanize-chinese/scripts/detect_cn.py` exposes reusable functions: `detect_patterns`, `calculate_score`, `score_to_level`, `analyze_sentences`, and JSON formatting.
- `humanize-chinese/scripts/academic_cn.py` exposes academic-specific `detect_academic`, `calculate_academic_score`, `score_to_level`, plus 10 dimensions such as academic phrase templates, passive overuse, connector density, citation integration, data templates, enumeration, certainty, topic diffusion, and ngram features.
- `AIGC-Detector-Pro/.claude/skills/aigc-detector/scripts/docx_io.py` is a practical DOCX adapter with read, replace, write, analyze, and formatted write operations. It depends on `python-docx`.
- `thesis-optimizer/templates/*` provide a concrete master overview and chapter task structure that can be generated from Markdown section inventory and local quality scans.

## 2026-04-29 Migration Findings

- Copied the reusable `humanize-chinese` diagnostic scripts and data into `src/thesis_toolkit/vendor/humanize_chinese/` so the unified project can run them without reading the original source folder.
- Copied `AIGC-Detector-Pro` DOCX helper into `src/thesis_toolkit/docx_tools.py`; CLI wrapping still needs to be added.
- `quality.py` already provides local 5D writing-quality scoring, but not the source projects' richer academic/general diagnostic score or paragraph-level report shape.

## 2026-04-29 Integration Findings

- Added `diagnose` as the code-level integration point for the local quality scan, `humanize-chinese` general diagnostics, `humanize-chinese` academic diagnostics, and the five-dimension report shape.
- Added `workspace` as the code-level integration point for the `thesis-optimizer` task-board style: master overview, chapter task files, manifest, priorities, and recommended strategies.
- Added `docx` subcommands for the migrated DOCX adapter: `read`, `analyze`, `replace`, `write`, and `formatted-write`.
- Added `python-docx` as a dependency in both `requirements.txt` and `pyproject.toml`.
- Verified generated reports and manifests use relative paths such as `../polished_v3`, `outputs/diagnostics/...`, and `outputs/workspaces/...`.
- Default output roots for diagnostics, workspaces, and DOCX are now centralized in `toolkit_config.json`.

## 2026-04-29 Model Trial Findings

- Current default rewrite model is `gemini-3-flash-preview`; prior under-30 trial did not test alternative models.
- Gateway model list includes `qwen3-max-2026-01-23`, `qwen3-max`, `claude-opus-4-5-20251101`, `claude-opus-4-6`, and `gpt-5.5`.
- Short Chat Completions probes returned usable `OK` responses for `qwen3-max-2026-01-23`, `qwen3-max`, `claude-opus-4-5-20251101`, `claude-opus-4-6`, and `gpt-5.5`.
- The next clean experiment should use the same section and threshold but a fresh output directory so state from `gemini-3-flash-preview` does not influence the result.
- `qwen3-max-2026-01-23` completed four rewrite rounds for `01-绪论.md` section 1 but did not reach QuillBot `<30`; independent best-attempt score was `94.11`.
- Qwen3-Max improved slightly over the previous default-model best score (`94.93`) but not enough to change the outcome.
- The unified `rewrite` command now exposes model override parameters so future trials can run through the new project entrypoint instead of calling legacy scripts directly.
- The previous prompt is intentionally conservative and mainly performs local academic polishing; that makes model changes alone weak because the section structure and sentence patterns remain close to the original.
- The next useful experiment is a structural rewrite prompt with the same protected facts/citations but paragraph-level reorganization, varied sentence rhythm, fewer template connectors, and a fresh output directory.
- The structural Qwen3-Max run improved the best external score to `93.56`, but not enough to meet the target.
- The structural Claude Opus 4.5 run did not improve the section; its best score was `96.19`.
- The iterative writer previously left the last attempt on disk even when an earlier retry scored better; failed runs should persist the best scored attempt to avoid output regression.
- A manually written author-revision sample using only the original facts scored `0`, which indicates the effective direction is not heavier synonym replacement but a genuine paragraph-level reconstruction with less polished template phrasing.
- The successful sample kept academic tone, citation `[1]`, the same Fabric/off-chain/on-chain facts, and the same section scope; the key difference was reorganizing the argument around workflow, trust boundary, and design choice instead of mirroring the original sentence order.
- The default author-revision prompt also reached `0` with Qwen3-Max on round 4, confirming the unified CLI now routes the new default prompt correctly.
- The stricter prompt variant improved fidelity constraints on paper, but the Qwen run still introduced unmentioned department names and did not pass; use it when content preservation is more important than the external score target.

## 2026-04-29 DeepSeek Findings

- Gateway model list includes `deepseek-reasoner`, `deepseek-r1-250528`, `deepseek-v4-pro`, `deepseek-v4-flash`, `deepseek-chat`, `deepseek-v3-250324`, `deepseek-v3.2-251201`, and related thinking variants.
- `deepseek-v4-pro` and `deepseek-v3-250324` returned clean `OK` responses in a short Chat Completions probe.
- Several DeepSeek IDs returned reasoning or extra assistant text with a short probe, so they are less suitable for the current rewrite parser without additional response cleanup.
- `deepseek-v4-pro` with the default author-revision prompt passed the same target section in one round; baseline was `96.8`, independent final score was `0`.
- The DeepSeek default output did not show obvious new facts in manual inspection, but it compressed the original three paragraphs into two paragraphs.
- `deepseek-v4-pro` with the strict author-revision prompt preserved the original paragraph structure better but failed the threshold; independent final score was `93.06`.
- Compared with Qwen3-Max, DeepSeek V4 Pro reached the same external score target with fewer rounds and lower local five-dimension risk on this section.
