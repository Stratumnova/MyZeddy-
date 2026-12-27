# Zeddy lesson pack v1

Use a UTF-8 Markdown file (maximum 64 KiB). Exactly one fenced JSON block with the following schema. Each row is [skill, question, answer]; 1–100 rows, up to the remaining draft capacity. Use "manual" for open question/answer, or an appropriate built-in copy/count lesson kind. Do not add an emoji STOP or an EOS marker to answers: the engine adds its learned EOS target. Preserve literal whitespace and Unicode. Example only; not a released or verified lesson set.

```json
{
  "schema": "zeddy-lessons-v1",
  "rows": [
    ["manual", "example question", "example answer"]
  ]
}
```

The Workshop previews and checks files against active plans, approved built materials and every sealed exam. Repeated identical Q/A is allowed by engine policy; conflicting answers require the existing accepted-answer approval. Importing only changes a draft. Generation uses the local approved character inventory and skips previously built, drafted and sealed questions; review actual generated rows before adding. The engine still independently validates any future release.
