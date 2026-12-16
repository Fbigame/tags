# 炉石传说内部标签库

一份炉石传说内部标签的静态参考资料。每个条目记录标签的数字编号和引用名，并按已知信息补充游戏原始枚举名、适用模式、含义和值类型，供人、AI 工具和应用程序查阅。

## 仓库结构

| 路径 | 用途 |
| --- | --- |
| [`data/tags/`](data/tags/) | 人工维护的源数据，每个标签一个文件。 |
| [`schema/`](schema/) | 标签条目的结构规范。 |
| [`scripts/`](scripts/) | 从本地客户端生成缺失标签的工具。 |
| [`dist/`](dist/) | 构建产物，计划包含聚合数据集 `tags.json`。 |
| [`packages/npm/`](packages/npm/) | npm 打包目录。 |
| [`packages/python/`](packages/python/) | 用于发布到 PyPI 的 Python 打包目录。 |

## 项目状态

新增或更新标签时，请遵循[标签条目结构规范](schema/tag.schema.json)和[贡献指南](contributing.md)。[ATK 条目](data/tags/47.yaml)提供了填写示例。

校验与构建工具尚待实现。首发计划通过 GitHub Releases、npm 和 PyPI 分发同一份 `tags.json`。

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

新条目的语义类型标为 `unknown`，描述以 `description: <TODO>` 占位。只有 DBF 中出现的编号使用 `tag-<id>` 作为暂用引用名。一个编号对应多个枚举成员时，首个声明写入 `enumName`，其余原名记录在 YAML 注释里。`appearInStaticData` 的覆盖范围是脚本列出的 DBF 表，包括卡牌标签、规则、关键字和佣兵相关表。缺少任何一张表时，未观察到的标签会省略 `appearInStaticData`。

## 相关文档

- [贡献指南](contributing.md)说明如何新增或纠正标签条目。
- [数据模型](docs/data-model.md)定义参考资料使用的术语。
- [值类型参考](docs/value-types.md)解释每种值的表示形式和语义类型。
- [发布指南](docs/releasing.md)说明计划采用的构建和发布流程。
