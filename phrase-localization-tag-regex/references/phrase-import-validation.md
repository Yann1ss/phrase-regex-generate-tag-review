# Phrase TMS import and regex validation

## Scope

This Skill targets Phrase TMS import-time **Convert to Phrase TMS tags**. Do not confuse it with Phrase Strings `[NOTRANSLATE]`, Web Editor regex search, or a general HTML parser.

## Regex authoring

- Target the Java regular-expression engine used by Phrase TMS import conversion.
- Use exact, bounded patterns and explicit alternatives. Avoid broad catch-alls that consume translatable text.
- Avoid nested quantified constructs and unnecessarily complex patterns; Phrase may reject some high-complexity expressions.
- Prefer readable individual rules in the registry, then combine approved alternatives with `|` for the final import field when needed.
- Escape literal punctuation correctly and test Unicode, quotes, braces, parentheses, slashes and line breaks.
- **Printf completeness gate:** inventory each observed conversion form separately (`%s`, `%d`, `%1$s`, `%02d`, `%.2f`, and so on). If the project evidence confirms these are immutable placeholders, every approved observed form must appear in the rule registry and final combined expression. Never stop after adding `%d` when `%s` also occurs. Do not replace the inventory with an unrestricted `%[A-Za-z]` pattern unless the project specification explicitly authorizes it and full-corpus negative tests prove it safe.
- Do not assume every regex feature is accepted by Phrase merely because Python accepts it. Compile the combined expression with Java `Pattern` and run a Phrase pilot.
- Do not assume lookbehind, backtracking behavior, alternation order or greedy boundaries are safe without Java and corpus tests.

## User-facing paste-ready output contract

For a request to generate regex for Phrase import, deliver the exact production expression as a **single-line Java Pattern string** in a plain fenced code block. The block contains only the regex—no labels, comments, filenames, JSON, quotes, numbered rules, or line wrapping. For one import scope, combine approved alternatives with literal `|` and make this exact string the content of `phrase_regex.txt`. Never substitute a rule table or a set of separate examples for the combined import value.

If multiple scopes are incompatible, give one single-line expression per scope and explain the boundary outside each code block. If the identifier specification is missing or validation fails, do not fabricate a production regex: report the blocker and request the missing evidence. Clearly label any scanner pattern or draft as non-production.

The output must be suitable for direct pasting into Phrase TMS **Import settings → Convert to Phrase TMS tags**. Do not escape `|` as `\|`.

## Required local checks

1. Compile each rule and the combined expression with Java `Pattern`.
2. Run positive and negative tests for every rule.
3. Test the combined expression against every source and target cell in the corpus.
4. Reject zero-length matches and unintended overlaps between rules.
5. Check that every `leave_visible` expression has zero matched intersections, including nested `{0}`, `%s`, `#z` or other candidate substrings.
6. Check that `match_wrapper` exposes the full translatable inner text and protects only the intended boundaries.
7. Check that `match_span` protects only the exact approved span and leaves adjacent red/translatable text untouched.
8. Check that `match_whole` protects the entire immutable function/placeholder, including all parameters and lookup strings.
9. Compare source/target token counts and ordering as review signals; do not assume they must always be identical when wording or grammar is translatable.
10. Reconcile every printf conversion type discovered by the scanner against the decisions, rule registry, tests and final expression. Add explicit positive tests for each approved type, including `%s` and `%d` whenever they occur; fail delivery if an observed approved type is missing.
10. List every candidate family that remains unclassified or manually reviewed.

## Phrase pilot

Before a large import, create a small test Job using the same file type, selected columns, filters, HTML settings, segmentation settings and target-language configuration as production. Verify:

- the translator sees the intended editable wording;
- pure placeholders become complete tags;
- semantic branches remain fully visible as ordinary text;
- wrapper tags do not hide inner text;
- protected mixed-content spans are protected exactly;
- existing target segments and Key mapping remain intact;
- tag QA, export and round-trip behavior are correct.

Local Python tests and Java compilation do not prove Phrase server acceptance or the exact editor rendering.

## Official references

- Regex (TMS): https://support.phrase.com/hc/en-us/articles/5709636670364-Regex-TMS
- Spreadsheets - MS Excel based (TMS): https://support.phrase.com/hc/en-us/articles/5709604373532-Spreadsheets-MS-Excel-based-TMS
- TMS Limits: https://support.phrase.com/hc/en-us/articles/5784117234972-Phrase-TMS-Limits

Check the current documentation and the actual organization import UI before each production workflow; product behavior and supported combinations can change.
