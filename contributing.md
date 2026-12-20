# 贡献指南

你可以新增标签、纠正现有条目，或为已有结论补充证据。标签编号、标签取值和取值含义的区别见[数据模型](docs/data-model.md)。

## 新增或更新标签

1. 在 [`data/tags/`](data/tags/) 中按数字编号、引用名或原始枚举名查找。同一标签已有条目时，在原条目中补充。
2. 为标签选择稳定的英文引用名 `slug`；尚未查明含义时可以使用 `tag-<id>` 占位。按[字段来源](docs/data-model.md#字段来源)填写 `enumName` 和中文 `description`；同一编号的其它游戏枚举名写入 `enumAliases`。标签有明确的游戏模式时按[游戏模式](docs/data-model.md#游戏模式)填写 `mode`，并从 `description` 中去掉模式前缀。`description` 只写中文含义；推断依据、不确定之处、待确认问题等研究情况写入 `note`，不要混入 `description`。`value.encoding` 缺省为 `integer`，可省略；只有非整数表示形式才需要显式填写。`value.type` 为 `enum` 时，用 `value.members` 记录已确认的成员编号、原始成员名和含义。[标签生成脚本](README.md#从本地客户端生成标签)会为缺失条目生成 `appearInStaticData`。
3. 在 Pull Request 中注明枚举声明所对应的游戏 build 和相关片段，并说明描述依据哪些线索推断得出。有可用的固定版本链接时附上链接。某个 build 或模式下出现的取值，只能证明在该场景中观察到了这个值。证据不足时，明确标记为推断或未知。

生成脚本为新标签写入 `description: <REVIEW_REQUIRED>`。作用尚未确认时请保留标记，确认后用实际描述替换整个标记。请勿删除字段或改用历史占位符 `<TODO>`。

## 提交改动

在 Pull Request 中列出受影响的标签编号，概述改动，有可用证据时附上链接。纠正条目时，说明证据修正了哪条原有结论。

提交前按[校验与聚合](README.md#校验与聚合)安装依赖，运行 `.venv/bin/python scripts/build_tags.py --check`。请根据[数据模型](docs/data-model.md)人工核对证据和语义。构建产物位于 `dist/`，无需提交。
