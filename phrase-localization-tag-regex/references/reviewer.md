# Tag Reviewer 2.3 · 交付、问题导出与回归

## 四个模块

1. **识别**。首次打开使用 Java Pattern 的 UTF-16 区间（随报告内嵌）。正则、文本或文件改变后由常驻 Web Worker 试算并显示引擎。禁止为了显示而改写生产表达式。
2. **渲染**。只用识别区间切片并创建文本节点。匹配为青绿玻璃标签，差异为琥珀色；悬停轻微上移放大，支持 Tab 与 focus-visible，提示放在独立区域显示“正则已匹配 · 已渲染为 Phrase Tag”与命中内容。浅色、深色、跟随系统三套主题均须检查计算样式，并尊重减少动画偏好。
3. **统计**。按出现顺序逐项严格比较两侧命中文本，保留重复项。普通文字差异忽略，双空算匹配。源译缺失、内容、数量、顺序不同均计为单侧多出。有效时 total = matched + oneSidedExtra。改规则、编辑、导入或换列映射后立即作废旧任务与统计，只允许最新结果启用筛选和导出；错误与超时暂停统计。
4. **交互**。筛选为单排 chip（全部 / 单侧多出 / 匹配 / 有标签 / 无标签 / 已标记），再次点击取消，与搜索叠加；点击行进入侧栏编辑；`f` 标记当前行，`F` 切换“已标记”视图，`j`/`k` 上下句，`/` 聚焦搜索。分页 60 句，单句视图用于逐条核对。所有可点击外观须有对应操作，禁用态与 `aria-pressed` 同步。

## 问题行导出（phrase-review/2）

“导出问题行”转发全表标签差异与人工标记的并集，不受搜索和分页限制。顶层字段：

| 字段 | 含义 |
|---|---|
| `format` | `phrase-review/2` |
| `offsets` | `UTF-16 [start,end)` |
| `regex` / `engine` | 导出时所测表达式与引擎（`Java Pattern` 或 `JavaScript`） |
| `total` / `matched` / `oneSidedExtra` | 全量统计 |
| `issueCount` / `flaggedCount` | 导出行数与人工标记数 |
| `diagnosis` | 按行类型计数：`missing` / `extra` / `mismatch` / `order` / `same` / `flagged` |
| `tokens.missingInTarget` / `tokens.extraInTarget` | 令牌 → 出现次数，供先看令牌面再看行 |
| `issues[]` | 最多 400 行，超出记入 `omitted` |

每行 `issues[]` 含 `key`、`location`、`columns`、`flagged`、`sequenceMismatch`、`diagnosis`、`missing[]`、`extra[]`、`tags`（两侧按出现顺序的命中文本数组）与 `source`/`target`。`source`/`target` 各含原文 `text` 与 `segments`；`type` 为 `PhraseTag` 的片段带命中 `value`、UTF-16 左闭右开区间和位置差异 `different`；普通文本 `type` 为 `text`。按序拼接 `value` 恢复原文，输入中的同名标记一律按普通数据处理。

`missing` 表示原文有、译文无的令牌（译文丢标或规则漏配）；`extra` 表示译文有、原文无（误匹配或译者新增）；两者皆空而序列不同为 `order`。

## Agent 收到报告后的处理

1. 先读 `engine`。若为 `JavaScript`，说明导出时用的是编辑过的试用规则，不是 Java 已校验的交付表达式：先复核再据此改稿。
2. 再看 `diagnosis` 与 `tokens`。某个令牌在 `missingInTarget` 集中出现，通常是规则缺口；集中在 `extraInTarget`，通常是过宽分支。个案噪声才逐行读。
3. 逐行给结论：翻译缺漏（报告，不改规则）、合理调序（不改）、规则误识别（收窄）、规则缺口（补边界明确的替代项）、待确认（`manual_review`）。禁止以减少差异数为目标缩减保护范围。
4. `check-location-or-edited-text` 表示网页定位格式或文本已改：按 Key 重新取证与提取，不要沿用旧偏移。
5. 每次改动都要以新目录重跑 `finish_review.py`（带 `--issues`），比较 `regression.json` 的变更序列，而不是比较差异总数；陈旧 `location` 视为失效证据。
6. 完整回归需要原始批次、规则与说明；只有问题行时只能诊断，不能宣称整体通过。

## 验收

执行 `tests/reviewer_browser.py`，覆盖双空、完全一致、两侧分别缺失、等量不同内容、顺序不同、正则刷新、chip 切换与取消、连续导入、空结果、非法正则、键盘与主题、导出字段（`diagnosis`/`tokens`/`omitted`/段拼接一致性）及分页 60。另用实际 Java 报告验证导出后再次 `finish_review.py --issues`，核对原始行号与新旧结果。全部断言通过后再打包。
