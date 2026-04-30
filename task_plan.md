# Task Plan: Fuse Three Reference Projects into Unified Thesis Toolkit

## Goal

把 `thesis-optimizer`、`humanize-chinese`、`AIGC-Detector-Pro` 的可维护优点融合进 `unified_thesis_toolkit/`，让新项目不只是引用参考资料，而是具备统一 CLI 下的本地诊断、五维分析、学术专项检查、报告、任务追踪和 DOCX 基础能力。

## Constraints

- 新增代码和资料集中在 `unified_thesis_toolkit/`。
- 配置、README、报告和命令示例使用相对路径。
- 默认目标是论文 Markdown 闭环；DOCX 能力作为可选子命令接入。
- 保持旧根目录脚本兼容，不把新实现散回根目录。
- 本地诊断优先，不承诺外部检测结果。

## Phases

| Phase | Status | Work |
|---|---|---|
| 1 | complete | Inventory and decide concrete reusable assets from the three projects |
| 2 | complete | Migrate `humanize-chinese` diagnostic/statistical strengths into package modules |
| 3 | complete | Add `thesis-optimizer` style task tracking and reference-driven strategy utilities |
| 4 | complete | Add `AIGC-Detector-Pro` five-dimension report and DOCX IO adapter |
| 5 | complete | Extend unified CLI and reports |
| 6 | complete | Update docs and run smoke tests |
| 7 | complete | Run isolated single-section model trial with `qwen3-max-2026-01-23` |
| 8 | complete | Switch from local-polish rewrite to author-revision strategy and run fresh single-section trials |
| 9 | complete | Run a DeepSeek single-section author-revision trial |
| 10 | complete | Promote `deepseek-v4-pro` as the default rewrite model after reproducible comparison |
| 11 | complete | Initialize local Git version control and connect the GitHub remote |
| 12 | complete | Recreate Git with `unified_thesis_toolkit/` as the repository root |

## Decisions

- Use `unified_thesis_toolkit/src/thesis_toolkit/` as the only new runtime package.
- Keep original three source folders as upstream reference until code-level migration is verified.
- Store run artifacts under `unified_thesis_toolkit/outputs/`.
- Use `deepseek-v4-pro` as the default rewrite model because it is the strongest currently reproducible strategy on the target section.

## Errors Encountered

| Error | Attempt | Resolution |
|---|---|---|
| DOCX smoke test path pointed at a duplicated project segment | Ran `docx read` with `../AI_Detector_Bypass_Toolkit/...` after launcher changed into the toolkit directory | Retested with `../thesis-workspace_windows_final.docx`; read and analyze succeeded |
| Unified CLI did not expose rewrite model override | Needed to test another model through the new project entrypoint | Added `rewrite --model`, `--base-url`, `--temperature`, and `--max-output-tokens` passthroughs |
| Unified CLI did not expose rewrite prompt override | Needed to test a structurally different rewrite strategy through the new project entrypoint | Added `rewrite --prompt-file` plus related model config, key file, and preservation-ratio passthroughs |
| Failed iterative runs kept the last attempt even when it was not the best one | Structural Qwen attempt 1 scored better than attempt 4 | Updated the iterator to write the best scored failed attempt back to the output file |
| Structural model prompts still produced synonym-polish output | Qwen and Claude structural prompts stayed above `90` on the same section | Added an author-revision prompt and changed the unified default strategy to it |
| Need to test DeepSeek model family | User asked to try DeepSeek models after Qwen/Claude trials | Gateway probe found `deepseek-v4-pro` and `deepseek-v3-250324` return clean chat-completions text |
