# Project-specific case lessons (examples, not global rules)

These cases were clarified in prior localization tasks. They are included to preserve the reasoning standard and prevent repeating earlier mistakes. **Do not apply their regexes automatically to a new project.**

## Case A: branch expressions must remain fully visible

`<device=Tap@@Click@@Press>` is not a pure placeholder when the alternatives are device-specific wording that translators need to understand and localize. The correct action is `leave_visible`: do not match the entire expression and do not match any internal fragment such as `device`, `Tap`, `@@`, `Click`, `Press`, `{0}` or a trailing control token.

The same applies to `<plurality=...>` or gender/speaker branches when their alternatives are editable target-language forms. Confirm the exact meaning and branch count from the current project's identifier specification; do not assume all tags with these names behave identically across projects.

## Case B: wrapper markup should not hide the inner label

`<a socialHot=464>#Shannon Dairy#</a>` is a rich-text/social-topic wrapper in the cited project. The required translator view is only `Shannon Dairy`. Match the opening wrapper including the first `#`, and the closing wrapper including the final `#`; do not match the topic text itself.

This is a project-specific example of `match_wrapper`, not a rule that all HTML-like anchors should be treated the same way.

## Case C: color-coded fixed text inside an ask tag

A project note gave the example:

- Full structure: `<ask>清河见闻@清河见闻</ask>`
- Red portion: translate.
- Green portion: preserve the Simplified Chinese text exactly, because game configuration/search depends on it.

The required action is `match_span` for only the green substring. The red substring, `<ask>`, `@` and `</ask>` remain ordinary editable text unless a separate specification explicitly assigns them another role.

Do not infer color from character meaning or text position in other projects. Use rich-text run metadata or a supplied screenshot/color-preserving source. If the green/red boundary cannot be recovered exactly, do not guess a regex; mark `manual_review`.

## Case D: database synchronization expression

A project note introduced:

`${gameDataDb('h72','uni-titania','79/天工地窟','zh-CN')}`

The note says this expression synchronizes terminology libraries at runtime and that neither the visible lookup text nor any parameter may be changed during localization. The required action is `match_whole` for the entire expression, including the Chinese lookup argument. Do not protect only the `${...}` delimiters or only the function name.

A regex for this expression must be based on the actual documented argument grammar and all observed variants. Do not hardcode this exact example as a universal database-function pattern.

## Case E: do not stop at the examples in the notes

In the same task, the user clarified that the two examples above were **not the complete inventory**. The agent must also scan both complete translation workbooks and identify every other documented or observed immutable variable, placeholder, runtime tag, formatting wrapper, control code, icon/resource token, escape sequence and custom markup. Each family must be classified from the identifier specification, source, Chinese notes/reference, target translation and context.

The fact that one note describes a special green span or one database function does not mean every other token should be left alone. Conversely, the existence of many angle-bracket tokens does not mean all should be converted to Phrase tags.

## Case F: project isolation

The earlier L50 EN-to-RU work used a separate identifier specification and included its own rules, such as runtime placeholders, rich-text wrappers and semantic branches. Those rules must not be merged into the ask/gameDataDb project profile without re-reading that project's own specification. Share the decision method, not the project-specific regex.
