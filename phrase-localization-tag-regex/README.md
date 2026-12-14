# Phrase Localization Tag Regex

A reusable Skill for evidence-based Phrase TMS import-time tag conversion. It includes a non-semantic XLSX pre-extractor, on-demand evidence query, regex validation, Java Pattern compilation and project-specific case lessons.

**Important:** No project regex is shipped as a universal default. The included sample rules are test fixtures only. Every project must be classified against its own identifier specification and corpus.

Start with `SKILL.md`.


## Revision 2.0.5

Adds a mandatory Phrase-native final output contract: one paste-ready single-line combined Java regex per import scope, with explicit blocking behavior when project evidence or validation is insufficient.

### v2.0.6
- Added a mandatory printf-placeholder completeness gate: inventory each observed conversion type, including `%s` and `%d`, and reconcile scanner counts, decisions, rules, tests and final Phrase expression.
- Added regression tests for `%s` embedded between rich-text wrapper tags and `%d`.

### v2.0.7
- Explicitly separates Agent semantic classification from Agent final regex consolidation.
- Python extracts evidence first and validates the Agent-authored final expression afterward; Java compiles that exact file.
- `java_pattern_check.py` no longer concatenates rule fragments or writes/overwrites `phrase_regex.txt`.

## v2.1.0 · 使用方式

将整个 phrase-localization-tag-regex 文件夹放进技能目录。使用 Python 3.10+、Java 17+ 和可被 JPype 找到的 JVM。在技能根目录运行 `python -m pip install -r requirements.txt`。

向技能提供翻译工作簿、原译文列、标识符说明（表格或文字），以及需要保留给译者编辑的例外。示例请求：

> 请按随附说明检查全部工作表，输出 Phrase TMS 的单行正则、校验报告和可编辑的双语预览。把不确定的标识符单独列出。

技能按 SKILL.md 的流程生成项目规则。网页本身可独立使用，在现代 Chrome、Edge 或 Firefox 中打开 assets/tag-reviewer.html，导入 XLSX、XLS、UTF-8 CSV、TSV 或 TXT，选择工作表与列。TXT 默认每行一句，制表符分列。独立版启动时显示演示数据。预设仅用于探索。

拖动分隔线调整左右宽度，拖动文本框底边调整高度。青色显示匹配，琥珀色显示序列中对应位置有差异的标签，内容、次数和顺序均参与比较。保存副本会把全部当前句对、定位信息和规则嵌入 HTML。浏览器试算使用 JavaScript 的 Unicode 模式，修改后请重新执行 Java 校验和 Phrase 小批量导入导出检查。试算超时可缩小批次或简化表达式。

内嵌 SheetJS CE 0.18.5 来自 npm xlsx 包的 dist/xlsx.full.min.js，以 gzip + Base64 保存于 library 元素，许可见 HTML 内的 Apache-2.0 声明。

## v2.2.0 · 从预览到复核

1. 提供翻译表和已有的标识符说明。Skill 校验后一起交付单行正则和已载入本批语料的 tag-review.html。
2. 点击“匹配”或“单侧多出”筛选，再次点击取消。双空算匹配，调序也会提示。悬停或按 Tab 查看命中提示。
3. 对两侧都漏识别等情况点击“标记问题”。“导出问题行”下载全部差异和手动标记的 phrase-issues.json，包含当前规则及原始文本。
4. 将报告交回同一任务，要求 Agent 复核、补充回归样例并重新交付。若换任务，请同时提供原始翻译表、规则和已有说明。校验命令见 [SKILL.md](SKILL.md)，数据格式与验收见[审阅规范](references/reviewer.md)。
