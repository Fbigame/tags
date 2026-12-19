# 发布指南

仓库根目录的 [VERSION](../VERSION) 记录 `major.minor.build`。Git Tag 在版本前加 `v`，例如 `v0.1.260747`。聚合数据的 `version` 不带前缀，`schemaVersion` 仍按聚合结构规范单独维护。

- 破坏性结构变更时手动增加 major，将 minor 归零。
- 向后兼容的结构变更时手动增加 minor。
- 运行[标签生成脚本](../README.md#从本地客户端生成标签)自动更新 build。结构变更可以保留原 build。日常纠正数据无需改版本。

脚本匹配安装记录中引用的配置文件，以 `build-name = 260747_37.2.2` 和安装记录中的 `37.2.2.260747.258741R` 为例，取游戏数据 Build `260747`。无法确认唯一匹配、生成期间 Build 改变或本机 Build 更旧时，脚本报错并保留原版本。脚本只补充缺失标签，现有条目的内容仍需人工复核。

## 自动发布

将 `VERSION` 与对应的标签和结构改动一起提交。无需手动创建 Git Tag。默认分支为 `main`，仓库需要允许 Actions 的发布任务使用 `contents: write`。校验任务只有读取权限。

| 事件 | 行为 |
| --- | --- |
| 提交 PR | [校验工作流](../.github/workflows/validate.yml)运行单元测试、版本检查和全量构建，禁止版本或 Build 回退。 |
| 推送到 `main` | [发布工作流](../.github/workflows/release.yml)复用同一套校验。每次推送都检查当前版本。即使版本号未变，只要尚未打 Tag，就会重新检查能否发布。已有正式版保持不变。 |
| 手动补发 | 在 Actions 中选择“发布标签”，点击 Run workflow 并选择 `main`。使用所选提交中的版本，不接受任意版本号。 |

### 待填描述

生成脚本会写入 `description: <REVIEW_REQUIRED>`。只要任一标签的顶层描述仍含 `<REVIEW_REQUIRED>`，或该字段显式留空（YAML 的 null、空字符串或纯空白字符串），自动发布和手动补发都会暂缓。工作流继续完成测试和构建，在任务摘要中列出待填文件，不创建 Git Tag 或 Release。可用 `.venv/bin/python scripts/build_tags.py --check` 在本地查看清单。

根据证据补齐描述并推送到 `main` 后，工作流会用补齐后的提交发布当前版本。期间若 Build 再次升级，只发布最新版本。已有条目省略描述、使用 `<TODO>` 或取值类型为 `unknown` 都不会单独阻止发布。工作流只能检查待填标记和空值，描述是否准确仍需人工核对。

### 发布产物

校验任务生成一次数据集并传给发布任务。发布任务检查 SHA-256、版本和同名 Git Tag。它会下载版本号最高的正式版 `tags.json`，按数字 ID 统计新增、更新和删除条数。更新表示同一 ID 的聚合条目内容改变，包含上次发布后累积的日常纠正。首次发布只显示总数、游戏 Build 和 Schema 版本。

Git Tag 指向触发工作流的提交。每个 Release 提供 `tags.json`、`dataset.schema.json`、`tag.schema.json` 和 `SHA256SUMS`。可在附件目录运行 `sha256sum --check SHA256SUMS`。首次发布后可通过[最新数据集](https://github.com/Fbigame/tags/releases/latest/download/tags.json)获取当前正式版。需要复现时使用具体版本的附件。

## 发布失败时

- 临时故障可在 Actions 重跑原工作流。若需修改数据，推送修复后会自动重试尚未打 Tag 的当前版本。
- 同名正式版会跳过。存在同名草稿、预发行版或孤立 Git Tag 时，先核对提交和附件，工作流不会覆盖已有版本。
- 当前版本低于已发布版本、游戏 Build 回退或上一版数据无法读取时，工作流停止发布。

npm 和 PyPI 打包留待后续实现，计划复用同一份 `tags.json`。
