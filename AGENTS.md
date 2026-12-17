# 仓库协作说明

本仓库维护炉石传说的静态标签数据。在 [`data/tags/`](data/tags/) 中为每个标签维护一个源文件，发布产物由源数据生成。

- **标签条目与证据**。增改条目前先读[贡献指南](contributing.md)。用[数据模型](docs/data-model.md)确认标签标识、适用范围、取值和不确定结论的含义。
- **结构规范与构建**。修改结构规范或构建流程时，让源数据校验与生成产物保持一致。运行 [`scripts/`](scripts/) 中已有的相关检查，并说明哪些检查尚未实现。
- **打包与发布**。修改产物路径、打包方式或发布流程前，先读[发布指南](docs/releasing.md)。
- **项目概览**。用简体中文维护 [README.md](README.md)。
- **提交信息**。Git 提交信息必须遵循 Conventional Commits 规范，例如 `docs: 更新贡献指南`。

## Agent skills

### Issue tracker

issues 和 specs 以 Markdown 文件形式保存在仓库内 `.scratch/` 目录。详见 `docs/agents/issue-tracker.md`。

### Triage labels

使用五个默认 triage 标签：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。详见 `docs/agents/triage-labels.md`。

### Domain docs

single-context 布局：根目录 `CONTEXT.md` 与 `docs/adr/`。详见 `docs/agents/domain.md`。
