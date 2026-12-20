# 值类型参考

`value.encoding` 记录值在数据中的表示形式，省略时默认为 `integer`。`value.type` 记录应用应如何解释这个值。两者可以独立填写，历史条目使用相同的选项。字段结构见 [JSON Schema](../schema/tag.schema.json)。

## 表示形式

| `encoding` | 如何识别 |
| --- | --- |
| `integer` | 数据用整数表示，例如 `0`、`1` 或 `47`。整数也可以承载布尔标记、枚举编号或引用。 |
| `boolean` | 数据直接表示布尔值，例如 `true` 或 `false`。 |
| `string` | 数据用单个字符串表示，例如卡牌 ID `EX1_001`。 |
| `localizedString` | 数据以语言或区域代码区分多个文本值，例如按 `zhCN` 和 `enUS` 提供名称。 |
| `cardReference` | 格式提供专门的卡牌引用表示，例如卡牌定义 XML 中带 `cardID` 的 `Card` 类型。 |
| `json` | 数据采用 JSON 表示，例如带命名字段的对象或数组。 |

`encoding` 可省略，缺省值为 `integer`；只有非整数表示形式才需要显式填写。

## 语义类型

| `type` | 用于记录 |
| --- | --- |
| `integer` | 只有整数有意义的数值，例如数量、层数或回合计数。 |
| `number` | 数值含义已知，并且允许非整数，或尚未确认只允许整数。 |
| `boolean` | 开启或关闭、是或否等两态信息。原始数据用 `0` 和 `1` 表示时，`encoding` 可省略（缺省即 `integer`）。 |
| `enum` | 从定义好的成员中选择一项。成员编号用于查找对应含义；已知成员记录在 `value.members`。 |
| `bitmask` | 每个已定义的位表示一个标记，单个值可以组合多个标记。例如 `5` 可表示同时启用代表 `1` 和 `4` 的位。 |
| `entityReference` | 指向一场对局中的实体，例如玩家、英雄或场上的具体卡牌实体。 |
| `cardReference` | 指向卡牌定义，具体用字符串卡牌 ID 或 DBF 编号表示尚未确定，或者两种形式都可用。已知单一标识体系时，使用下方对应类型。 |
| `cardDbfId` | 用数字 DBF ID 标识一张卡牌定义。 |
| `cardId` | 用字符串卡牌 ID 标识一张卡牌定义，例如 `EX1_001`。 |
| `subsetId` | 指向卡牌子集的标识。使用相应的子集记录解释取值。 |
| `setId` | 指向卡牌系列的标识。使用相应的系列记录解释取值。 |
| `deckId` | 指向套牌定义或记录的标识。 |
| `scenarioId` | 指向冒险场景定义或记录的标识。 |
| `tagId` | 指向另一个标签的数字编号。 |
| `string` | 值的含义是普通文本，例如单条说明。用作特定标识符的字符串可以填写更具体的语义类型。 |
| `localizedString` | 值的含义是按语言或区域选择的文本，例如本地化名称或说明。 |
| `multipurpose` | 已确认同一标签在不同对象或场景会承载多种含义。在条目说明里注明各含义适用的场景。 |
| `unknown` | 显式记录语义暂未确认。只知道原始表示形式时，仍可填写 `encoding`；整数可省略。 |

条目尚未整理类型信息时可以省略 `type`。如果有意记录「语义未确认」，使用 `unknown`。

## 示例

用整数表示布尔标记（`encoding` 缺省为 `integer`，可省略）：

```yaml
value:
  type: boolean
```

显式注明原始值为整数、语义待确认：

```yaml
value:
  encoding: integer
  type: unknown
```

枚举取值及其成员含义：

```yaml
value:
  type: enum
  members:
    - value: 1
      name: DEATHKNIGHT
      description: 死亡骑士
    - value: 2
      name: DRUID
      description: 德鲁伊
```

`members` 只用于 `value.type: enum`。每项必须填写整数 `value` 和原始成员名 `name`，`description` 可省略。同一标签内 `value` 不应重复。`members` 可以只列出已确认的成员，不要求覆盖完整枚举。
