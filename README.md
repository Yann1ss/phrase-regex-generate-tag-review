# Phrase 正则生成与 Tag Reviewer

将翻译文件和项目标识符说明交给技能，获取可粘贴到 Phrase TMS 的单行 Java 正则与可编辑的双语预览。

- [完整技能与安装说明](phrase-localization-tag-regex/README.md)
- [独立 Tag Reviewer](phrase-localization-tag-regex/assets/tag-reviewer.html) · 下载原始 HTML 后在浏览器打开，可直接导入表格或手动试算。
- [验证流程与样例](phrase-localization-tag-regex/tests/README.md)

项目规则由技能根据说明和语料判定。网页内的示例和预设仅供试验。

## 2.2.0 更新

正则与当前翻译文件的互动预览成套交付。按顺序比较标签，点击底部状态按钮筛选，支持手动标记和一键导出问题行。将 JSON 交回 Agent 后按原始位置复核并执行全量回归。详见[操作说明](phrase-localization-tag-regex/README.md)。

## 2.3.0 发布

[下载完整 Skill](https://raw.githubusercontent.com/Yann1ss/phrase-regex-generate-tag-review/f5a571a4dd91e99f1f49e01e745134cb3fe072ae/phrase-localization-tag-regex-v2.3.0.zip) · [独立 Tag Reviewer](https://raw.githubusercontent.com/Yann1ss/phrase-regex-generate-tag-review/f5a571a4dd91e99f1f49e01e745134cb3fe072ae/tag-reviewer.html)

本版支持单行重新匹配、按标记筛选和新版问题行报告。导出包含缺失、多出、内容差异和顺序差异的诊断，最多列出 400 行，超出数量见 omitted。网页修改译文后，需同步更新工作簿副本并重新提取证据，否则回放会将该行标为 stale。回放文件中 reportedDiagnosis 是报告时的诊断，diagnosis 是当前诊断。
