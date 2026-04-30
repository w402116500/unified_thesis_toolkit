# Changelog

## v1.0.0 - 2026-04-30

这是 `unified_thesis_toolkit` 的首个正式版本。

### Added

- 统一 CLI 入口 `thesis-toolkit`，覆盖 `doctor`、`scan`、`diagnose`、`workspace`、`rewrite`、`pilot`、`run`、`report` 和 `docx` 子命令。
- 本地 Markdown 论文质量分析、学术专项诊断、五维风险报告和章节任务工作台能力。
- `humanize-chinese`、`thesis-optimizer`、`AIGC-Detector-Pro` 三套参考能力的统一吸收与追踪资料保留。
- 作者复写式默认改写提示词 `prompts/author_revision_prompt.md`。
- DOCX 基础读写、替换和格式化写入能力。

### Changed

- 默认改写模型切换为 `deepseek-v4-pro`。
- 项目 Git 仓库边界固定到 `unified_thesis_toolkit/` 目录。
- 项目文档整理为 1.0 发布形态，明确版本范围、默认配置与验证基线。

### Verified

- `python3 -m py_compile src/thesis_toolkit/*.py src/thesis_toolkit/vendor/humanize_chinese/*.py`
- `./thesis-toolkit --version`
- `./thesis-toolkit doctor --json`
- `./thesis-toolkit diagnose --file 01-绪论.md --section 1`
- `./thesis-toolkit workspace --output-dir outputs/workspaces/smoke`

### Known limits

- 本地诊断优先，不保证外部检测平台的分数结果。
- `rewrite`、`pilot`、`run` 的部分流程仍依赖父工作区中的旧脚本与配置文件。
- 默认相对路径约定是兼容性设计，不应随意改为绝对路径。
