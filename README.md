# 炉石传说内部标签库

一份炉石传说内部标签的静态参考资料。每个条目记录标签的数字编号和引用名，并按已知信息补充游戏原始枚举名、含义和值类型，供人、AI 工具和应用程序查阅。

## 仓库结构

| 路径 | 用途 |
| --- | --- |
| [`data/tags/`](data/tags/) | 人工维护的源数据，每个标签一个文件。 |
| [`schema/`](schema/) | 标签条目的结构规范。 |
| [`scripts/`](scripts/) | 校验和构建工具的预留目录。 |
| [`dist/`](dist/) | 构建产物，计划包含聚合数据集 `tags.json`。 |
| [`packages/npm/`](packages/npm/) | npm 打包目录。 |
| [`packages/python/`](packages/python/) | 用于发布到 PyPI 的 Python 打包目录。 |

## 项目状态

新增或更新标签时，请遵循[标签条目结构规范](schema/tag.schema.json)和[贡献指南](contributing.md)。[ATK 条目](data/tags/47.yaml)提供了填写示例。

校验与构建工具尚待实现。首发计划通过 GitHub Releases、npm 和 PyPI 分发同一份 `tags.json`。

## 相关文档

- [贡献指南](contributing.md)说明如何新增或纠正标签条目。
- [数据模型](docs/data-model.md)定义参考资料使用的术语。
- [值类型参考](docs/value-types.md)解释每种值的表示形式和语义类型。
- [发布指南](docs/releasing.md)说明计划采用的构建和发布流程。
