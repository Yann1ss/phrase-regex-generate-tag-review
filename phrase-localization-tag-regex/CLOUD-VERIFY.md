# 云端验证清单 · v2.3.0

本包在交付机（Windows，无 JDK）上已完成：浏览器回归、离线管线测试。
**未完成**：Java 编译门与端到端链路 —— 需要本机 JDK 17+。请在云端跑下面四步。

环境：`python -m pip install -r requirements.txt`（Python 3.10+），JDK 17+ 且 `JAVA_HOME` 已设或 `javac`/`java` 在 PATH。

## 1. Java 编译门（核心缺口）

```bash
python scripts/java_pattern_check.py --regex-file tests/sample-phrase-regex.txt
```

期望：`PASS Java Pattern compiled: N chars`。若报 `ERROR Java toolchain unavailable`，说明 JDK 仍不可见。

## 2. 端到端链路

```bash
python scripts/extract_workbook_evidence.py --translation tests/sample-corpus.xlsx --out /tmp/phrase-evidence
python scripts/finish_review.py --rules tests/sample-rules.json --evidence /tmp/phrase-evidence --regex-file tests/sample-phrase-regex.txt --out /tmp/review-v1
```

期望：三个阶段依次通过（validate_rules → java_pattern_check → build_review），最后打印 `Deliver together: ...`。
产物 `/tmp/review-v1/` 应含 `phrase_regex.txt`、`tag-review.html`、`validation.json`。
用浏览器打开 `tag-review.html`，确认顶部显示「Java Pattern · 交付时匹配区间」且统计非空。

## 3. 问题行导出 → replay 闭环

在打开的页面里改一个译文标签制造差异 → 点「导出问题行」得到 `phrase-issues.json` → 然后：

```bash
python scripts/finish_review.py --rules tests/sample-rules.json --evidence /tmp/phrase-evidence --regex-file tests/sample-phrase-regex.txt --issues /path/to/phrase-issues.json --out /tmp/review-v2
```

期望：`regression.json` 含 `summary`（replayed / stale / changed / resolved 计数）与逐行 `reportedDiagnosis` / `currentDiagnosis`。
`stale` 应为 0；若非 0，说明 location 或文本对不上，需先查映射。

## 4. 回归测试

```bash
python tests/pipeline_offline.py      # 无需 JVM
python tests/reviewer_browser.py      # 需 Playwright + Chromium
```

## 报告方式

每步贴出完整 stdout 与退出码。任何一步失败：给出失败阶段、完整错误行、以及 `/tmp/review-v*/` 下的 `validation.json` 内容，不要自行修改 `scripts/` 或 `SKILL.md` 去迁就测试。

注意：修改正则不在本次范围内——`phrase_regex.txt` 必须保持 agent 亲自撰写，脚本只做校验。
