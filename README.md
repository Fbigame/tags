# 炉石传说内部标签库

一份炉石传说内部标签的静态参考资料。每个条目记录标签的数字编号、内部名称、含义、适用范围、值类型和依据，供人、AI 工具和应用程序查阅。

## 仓库结构

| 路径 | 用途 |
| --- | --- |
| [`data/tags/`](data/tags/) | 人工维护的源数据，每个标签一个文件。 |
| [`schema/`](schema/) | 标签条目与发布数据的结构规范。 |
| [`scripts/`](scripts/) | 校验条目和生成数据集的工具。 |
| [`dist/`](dist/) | 构建产物，计划包含聚合数据集 `tags.json`。 |
| [`packages/npm/`](packages/npm/) | npm 打包目录。 |
| [`packages/python/`](packages/python/) | 用于发布到 PyPI 的 Python 打包目录。 |

## 项目状态

仓库目前包含目录结构和文档，数据集、结构规范与构建工具待补充。首发计划通过 GitHub Releases、npm 和 PyPI 分发同一份 `tags.json`。

## 相关文档

- [贡献指南](contributing.md)说明如何新增或纠正标签条目。
- [数据模型](docs/data-model.md)定义参考资料使用的术语。
- [发布指南](docs/releasing.md)说明计划采用的构建和发布流程。
