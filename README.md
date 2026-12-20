# 炉石传说内部标签库

一份炉石传说内部标签的静态参考资料。每个条目记录标签的数字编号和引用名，并按已知信息补充游戏原始枚举名、适用模式、含义和值类型，供人、AI 工具和应用程序查阅。

## 仓库结构

| 路径 | 用途 |
| --- | --- |
| [`data/tags/`](data/tags/) | 人工维护的源数据，每个标签一个文件。 |
| [`schema/`](schema/) | 标签条目的结构规范。 |
| [`scripts/`](scripts/) | 校验、聚合标签和从本地客户端生成缺失标签的工具。 |
| [`dist/`](dist/) | 本地构建产物，包含聚合数据集 `tags.json`。 |
| [`packages/npm/`](packages/npm/) | npm 打包目录。 |
| [`packages/python/`](packages/python/) | 用于发布到 PyPI 的 Python 打包目录。 |

## 项目状态

新增或更新标签时，请遵循[标签条目结构规范](schema/tag.schema.json)和[贡献指南](contributing.md)。[ATK 条目](data/tags/47.yaml)提供了填写示例。`description` 用中文概括标签含义，`note` 记录研究情况；`enumAliases` 记录同一编号的其它游戏枚举名。

推送到 `main` 时，GitHub Actions 会校验并尝试发布 [VERSION](VERSION) 中尚未发布的版本。若有待填描述，发布会暂缓，补齐后再次推送即可，无需改版本号。npm 和 PyPI 打包尚未实现。

## 校验与聚合

在仓库根目录使用 Python 3.10 或更新版本。已有 `.venv` 时跳过第一行。Windows PowerShell 下用 `py` 创建环境，并将后续命令中的 `.venv/bin/python` 换成 `.venv\Scripts\python.exe`。构建无需游戏客户端或 .NET。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements-build.txt
.venv/bin/python scripts/build_tags.py --check
.venv/bin/python scripts/build_tags.py
```

`--check` 校验源文件和内存中的聚合结果，不写入文件。默认命令在校验通过后替换 `dist/tags.json`。脚本检查 YAML 重复键、条目结构、文件名与编号的一致性、编号和名称的唯一性（`slug`，以及 `enumName` 与 `enumAliases` 共用枚举名命名空间）、`enumAliases` 不得包含自身的 `enumName`、取值上下限、枚举成员顺序和历史 build 顺序。

[聚合数据集](schema/dataset.schema.json)包含结构版本 `schemaVersion`（当前为 1）、数据集版本 `version`（默认读取 `VERSION`，本地可通过 `--version` 覆盖）和按数字编号升序排列的 `tags` 数组。编号不连续，请按 `id` 查找。缺少描述和描述为 `<TODO>` 的条目会触发汇总警告，产物中均省略该字段。其他字段（包括 `enumAliases` 和 `note`）保留原有的缺省状态、零值和布尔值。

运行脚本测试使用 `.venv/bin/python -B -m unittest discover -s scripts`。

## 从本地客户端生成标签

准备 Python 3.10 或更新版本和 .NET SDK。在仓库根目录创建项目专用的 `.venv`，用其中的 Python 安装 UnityPy 并运行脚本。`.venv` 可以重复使用，无需激活。首次使用时也需要安装与 .NET SDK 兼容的 [ilspycmd](https://github.com/icsharpcode/ILSpy/tree/master/ICSharpCode.ILSpyCmd)。

macOS

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
dotnet tool install --global ilspycmd
.venv/bin/python scripts/generate_tags.py
```

Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts/requirements.txt
dotnet tool install --global ilspycmd
.\.venv\Scripts\python.exe scripts/generate_tags.py
```

macOS 默认查找 `/Applications/Hearthstone`。Windows 依次查找系统的 `Program Files (x86)\Hearthstone` 和 `Program Files\Hearthstone`。安装在其他位置时，用 `--game-dir` 指定安装目录，例如 `--game-dir "D:\Games\Hearthstone"`。macOS 也接受其中的 `Hearthstone.app`。

如果终端找不到 `ilspycmd`，可以用 `--ilspycmd` 传入可执行文件的完整路径。客户端资源包未记录 Unity 版本时，脚本使用 `6000.3.11f1`，可以用 `--unity-version` 指定其他版本。

脚本读取本地安装中的 `Assembly-CSharp.dll` 和 `dbf.unity3d`，按 `GAME_TAG` 枚举与 DBF 标签表中的编号并集生成 `data/tags/<id>.yaml`，例如 `47.yaml`。已有文件按文件名跳过。用 `--output-dir` 指定另一目录，可在那里生成一套独立条目。

终端会显示反编译和资源包载入状态，以及 DBF 对象和标签文件的处理进度条。将标准错误重定向到日志时，进度改为每个阶段的开始和结束行。

新条目的语义类型标为 `unknown`，生成脚本会写入 `description: <REVIEW_REQUIRED>`。确认作用后，请用实际描述替换整个标记。保留标记可以先提交待研究的标签，工作流会列出待填文件并暂缓发布。历史条目中的 `<TODO>` 和缺省字段不触发暂缓。

只有 DBF 中出现的编号使用 `tag-<id>` 作为暂用引用名。一个编号对应多个枚举成员时，首个声明写入 `enumName`，其余原名按声明顺序写入 `enumAliases`。`appearInStaticData` 的覆盖范围是脚本列出的 DBF 表，包括卡牌标签、规则、关键字和佣兵相关表。缺少任何一张表时，未观察到的标签会省略 `appearInStaticData`。

默认输出目录下，脚本从安装目录的 `.product.db` 和 `Data/config` 核对游戏数据 Build，成功生成后更新 `VERSION` 的第三段。即使没有新增标签，Build 也可能变化。请将版本文件和对应的标签改动一起提交。使用其他输出目录时，脚本不读取或修改仓库版本。

## 相关文档

- [贡献指南](contributing.md)说明如何新增或纠正标签条目。
- [数据模型](docs/data-model.md)定义参考资料使用的术语。
- [值类型参考](docs/value-types.md)解释每种值的表示形式和语义类型。
- [发布指南](docs/releasing.md)说明版本规则和自动发布流程。
