# Semantic decision standard

## Evidence hierarchy

Use all available evidence; no single clue is sufficient by itself.

1. **Project identifier specification and localization instructions**: stated purpose, allowed syntax, branch behavior, examples, protected/editable portions and target-language constraints.
2. **Source text plus stable Key and surrounding context**: identify how the structure is used in an actual string.
3. **Chinese original, Chinese notes and machine-translation reference**: compare Chinese-to-source correspondence to determine which visible words are content and which are syntax/lookup values.
4. **Existing target translation**: observe what translators previously localized or preserved. Treat it as evidence, not as an authority; legacy translations may be wrong or incomplete.
5. **Rich-text run colors, screenshots and comments**: use when project instructions assign meaning to red/green or other formatting. Preserve exact run boundaries and color metadata. If color information is missing or ambiguous, request clarification or mark `manual_review`.
6. **Previously approved rules from the same project and specification version**: reuse only after checking file/spec fingerprints and new variants.

If evidence conflicts, keep the conflict visible in the report. Do not average conflicting evidence or infer a verdict from majority frequency.

## Decision matrix

| Action | Meaning | Production regex behavior |
|---|---|---|
| `match_whole` | Entire expression is immutable runtime/config/database content | Match the entire expression as one Phrase tag |
| `match_wrapper` | Only markup boundaries are structural; inner wording is translatable | Match opening/closing wrapper spans only |
| `match_span` | A precisely identified substring inside mixed content is immutable | Match only that exact span; leave adjacent content editable |
| `leave_visible` | The full syntax is needed for translators to understand/edit branches or conditional wording | Do not match the full expression or any substring within it |
| `ignore` | Ordinary visible content/punctuation, not a tag or placeholder | Generate no rule |
| `manual_review` | Insufficient evidence, conflicting semantics or unsafe regex boundary | Generate no production rule until resolved |

## Critical distinction: immutable code vs editable branch expression

A runtime expression whose arguments are fixed lookup/config values is normally a `match_whole` candidate when the spec confirms it. A branch expression containing alternative wording is not automatically an immutable placeholder. If translators need to translate or adapt the alternatives, classify it `leave_visible` and ensure no generic child-token rule matches inside it.

Examples:

- `<device=Tap@@Click@@Press>`: keep the complete literal expression visible when its alternatives are device-dependent action labels.
- `<plurality={0}@@one@@few@@many>`: keep the complete expression visible when its alternatives are target-language plural forms. A generic `{0}` rule must not match inside it.
- `${gameDataDb('h72','uni-titania','79/Some Lookup Key','zh-CN')}`: protect the whole function expression when the project note says both the lookup text and parameters are immutable. A Chinese string inside a function argument can be a database key, not translatable UI text.

## Mixed-content and color-coded spans

For a structure such as `<ask>RED_TEXT@FIXED_GREEN_TEXT</ask>`, follow the actual project note. If it explicitly says red text is translatable and green text is immutable, classify only the green substring as `match_span`. Do not protect the red text, `<ask>` wrapper or `@` delimiter unless the specification separately says so.

Do not infer that green always means immutable or red always means translatable across projects. Color semantics are project-specific. Read Excel rich-text runs, comments, attached screenshots and localization notes. A cell fill color is not necessarily a character-level font color. If the file conversion loses run-level colors, preserve a screenshot or ask for a color-preserving source.

## Rich-text wrappers

For `<color=#...>Text</color>`, match the opening and closing formatting tags only if confirmed as pure formatting. For a social-topic structure such as `<a socialHot=464>#Topic Name#</a>`, the boundary hashes may be part of the wrapper; protect them with the wrapper only when the project evidence confirms that behavior, leaving only `Topic Name` editable.

Do not match an entire `<a>...</a>` block just because it looks like HTML. Do not match every angle-bracket structure just because it uses `<...>` syntax.

## Exhaustive classification

- Every candidate family discovered in the complete corpus must be classified or explicitly marked `manual_review`/`ignore`.
- The examples in notes are starting evidence, not an exhaustive list of all placeholders in the workbook.
- Search the entire corpus for all documented and undocumented forms, including variables, runtime tags, resource IDs, formatting codes, function calls, printf placeholders, line breaks, escape sequences and custom markup.
- If a family has multiple semantic uses, split it by exact form, context, Key, sheet, language or documented scope. Do not force one action onto a mixed family.
- Keep source/target asymmetries and missing tags in the audit; do not silently edit the translation file.
