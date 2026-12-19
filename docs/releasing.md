# 发布指南

项目计划通过 GitHub Releases、npm 和 PyPI 分发同一份静态数据集。[本地校验与构建](../README.md#校验与聚合)已可用，打包配置和发布自动化尚待实现。

## 计划中的发布流程

1. 在选定的 Git 修订版本运行 `.venv/bin/python scripts/build_tags.py --version <发行版本>`，校验源数据并生成 `dist/tags.json`。
2. 将同一份文件放入 npm 和 Python 的打包目录，并为两个包使用同一数据集发行版本。
3. 检查打包产物。提取各包中的 `tags.json`，与 `dist/` 中的原文件比较哈希值。
4. 发布两个包，并将 `tags.json`、`dataset.schema.json` 和它引用的 `tag.schema.json` 作为对应 GitHub Release 的附件。

分别记录数据集发行版本和结构规范版本。在结论与游戏 build 相关时，注明适用的 build。需要复现相同数据的使用者应使用带版本号的发行链接。
