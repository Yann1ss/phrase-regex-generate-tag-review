# Phrase 正则生成与 Tag Reviewer

将翻译文件和项目标识符说明交给技能，获取可粘贴到 Phrase TMS 的单行 Java 正则与可编辑的双语预览。

- [完整技能与安装说明](phrase-localization-tag-regex/README.md)
- [独立 Tag Reviewer](phrase-localization-tag-regex/assets/tag-reviewer.html) · 下载原始 HTML 后在浏览器打开，可直接导入表格或手动试算。
- [验证流程与样例](phrase-localization-tag-regex/tests/README.md)

项目规则由技能根据说明和语料判定。网页内的示例和预设仅供试验。

## 2.2.0 更新

正则与当前翻译文件的互动预览成套交付。按顺序比较标签，点击底部状态按钮筛选，支持手动标记和一键导出问题行。将 JSON 交回 Agent 后按原始位置复核并执行全量回归。详见[操作说明](phrase-localization-tag-regex/README.md)。
