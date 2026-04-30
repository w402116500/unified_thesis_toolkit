# Unified Thesis Toolkit

这是统一后的 Markdown 论文处理项目。它把一体化代码、配置、提示词、参考资料和输出目录集中放在本目录内，根目录只作为原始脚本和论文素材工作区。

## 1.0 版本说明

`v1.0.0` 是这个项目的首个正式版本，目标是把三套参考项目的可维护能力统一到一个本地 CLI 工作流中，覆盖 Markdown 论文诊断、五维分析、章节工作台、策略驱动改写和基础 DOCX 读写。

当前 1.0 默认改写配置为：

- 默认模型：`deepseek-v4-pro`
- 默认提示词：`prompts/author_revision_prompt.md`
- 统一入口：`./thesis-toolkit`

这个版本已经验证的核心能力包括：

- `doctor`：检查运行环境和配置状态
- `scan` / `diagnose`：执行本地质量扫描、学术专项检测和五维风险分析
- `workspace`：生成章节任务看板和总览文件
- `rewrite`：通过统一入口调用迭代改写流程
- `report` / `run` / `pilot`：生成运行报告并串联策略流程
- `docx`：提供基础 DOCX 读取、分析、替换和格式化写入能力

当前版本边界：

- 本地诊断优先，不承诺外部检测器一定通过
- 统一 CLI 仍与上层工作区的部分旧脚本和配置文件保持兼容
- 默认路径保持相对路径，避免破坏现有父工作区运行方式

## 目录

| 路径 | 用途 |
|---|---|
| `thesis-toolkit` | 统一 CLI 入口 |
| `toolkit_config.json` | 统一配置文件 |
| `src/thesis_toolkit/` | Python 包源码 |
| `src/thesis_toolkit/data/` | 已吸收的本地规则数据 |
| `src/thesis_toolkit/vendor/` | 已迁入的可运行参考脚本和统计数据 |
| `prompts/` | 三项目综合主提示词和策略提示词 |
| `docs/reference/` | 三个参考项目迁入后的文档、模板和规则来源 |
| `outputs/` | 统一 CLI 运行输出 |

## 初始化

从本目录运行：

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r ../requirements.txt
pip install -e .
python -m playwright install chromium
```

## 常用命令

```bash
./thesis-toolkit --version
./thesis-toolkit doctor
./thesis-toolkit scan
./thesis-toolkit scan --file 01-绪论.md --section 1
./thesis-toolkit diagnose --file 01-绪论.md --section 1
./thesis-toolkit workspace --output-dir outputs/workspaces/latest
./thesis-toolkit rewrite --file 01-绪论.md --section 1 --output-dir outputs/polished_iterative
./thesis-toolkit pilot --dry-run --run-id smoke_pilot
./thesis-toolkit run --mode pilot --dry-run --run-id smoke_run
./thesis-toolkit report --run-dir outputs/runs/smoke_run
```

当前默认 `rewrite` 策略是作者复写式修订，配置在 `prompts/author_revision_prompt.md`。如果需要回到较保守的局部润色策略，可以显式指定：

```bash
./thesis-toolkit rewrite --file 01-绪论.md --section 1 --prompt-file prompts/three_project_academic_prompt.md --output-dir outputs/polished_iterative
```

如果需要更严格限制模型不要展开原文没有明说的部门、系统或机制细节，可以使用：

```bash
./thesis-toolkit rewrite --file 01-绪论.md --section 1 --prompt-file prompts/author_revision_strict_prompt.md --output-dir outputs/polished_iterative
```

DOCX 基础读写能力也接入到统一入口，默认示例仍使用相对路径：

```bash
./thesis-toolkit docx read ../thesis-workspace_windows_final.docx
./thesis-toolkit docx analyze ../thesis-workspace_windows_final.docx
printf '替换后的段落文本\n' | ./thesis-toolkit docx replace ../thesis-workspace_windows_final.docx --paragraph-index 1
printf '# 标题\n\n正文段落\n' | ./thesis-toolkit docx formatted-write outputs/docx/sample.docx
```

## 默认路径约定

默认配置全部使用相对路径：

- `../polished_v3`
- `../model_config.json`
- `../strategy_config.json`
- `../key.txt`
- `prompts/author_revision_prompt.md`
- `outputs/runs`
- `outputs/diagnostics`
- `outputs/workspaces/latest`
- `outputs/docx`

## 融合状态

- `humanize-chinese`：已迁入通用诊断、学术专项诊断、统计模型数据和句子级可疑片段定位能力，统一由 `diagnose` 调用。
- `thesis-optimizer`：已迁入论文润色策略、taxonomy、词表、评估标准和任务模板，并由 `workspace` 生成章节任务看板。
- `AIGC-Detector-Pro`：已迁入五维写作质量报告形态和 DOCX IO 适配器，统一由 `diagnose` 与 `docx` 调用。

## 发布验证基线

这个 1.0 版本沿用了当前仓库里已经完成的 smoke 验证基线：

- `python3 -m py_compile src/thesis_toolkit/*.py src/thesis_toolkit/vendor/humanize_chinese/*.py`
- `./thesis-toolkit doctor --json`
- `./thesis-toolkit diagnose --file 01-绪论.md --section 1`
- `./thesis-toolkit workspace --output-dir outputs/workspaces/smoke`

后续代码级吸收优先在 `src/thesis_toolkit/` 内继续，不再向根目录新增一体化代码。
