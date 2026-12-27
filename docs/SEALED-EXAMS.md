# Zeddy101 — Design an independent sealed exam

A lesson is a question and answer used to change the weights. A sealed exam checks an already saved brain without learning. Test a skill with new examples, not the exact prompt from the lesson. You may use the same answer, but not the same question. An exam is not a lesson pack.

## Make, import, generate
1. In either app open Sealed exams. Choose Add one exam question for the simple form. Enter a subject, an unseen question and the correct answer. Preview, save the private draft, then add another question. You can edit the full draft before sealing.
2. For bulk entry use one line per item: subject, prompt, expected answer separated by tabs. Import JSON instead if you need exact whitespace or multiline text.
3. JSON format (illustrative only; replace with genuinely unseen questions):

```json
{
  "title": "Addition transfer",
  "items": [
    {"subject": "Arithmetic", "prompt": "17 + 23 =", "answer": "40"},
    {"subject": "Arithmetic", "prompt": "11 + 19 =", "answer": "30"}
  ]
}
```

4. RNG + rules: enter name, count (1–250), optional numeric seed, rule (addition, subtraction, mixed, or exact copy) and integer min/max (0–100000). Exact copy uses your candidate prompts, one per line. A blank seed selects a random seed; a fixed seed reproduces the same selection against the same reserved prompts. Review the generated content for relevance and fairness. You can edit before saving, but then the manual edit is not an unchanged RNG result.
5. Review every expected answer and all prompts. The app rejects duplicate prompts and exact collisions against existing exams, lesson history, queued/draft lessons and accepted answers. Similar phrasing or conceptual leakage needs human judgment.

## Seal and assign
Save the private draft, then choose Review private draft / seal. Confirm the content digest and immutable seal. Sealing is allowed before the first lesson release, or after a fully committed and verified idle set boundary; until then you can keep a draft. It does not start training. Workshop > Queue > Choose sealed exam assigns the chosen file to a set. Every completed 100-lesson set requires a scheduled exam under the current engine policy. Users can choose the exam; the suggested starter exam is not mandatory. Each Sleep boundary evaluates scheduled exams against the committed brain; older scheduled exams are retained for retention checks. No optimizer updates occur during exam administration. Current pass threshold is 65% full autonomous accuracy per subject, not a promise of learning. A failed exam may be manually accepted as risk before releasing the next set.

## Privacy and evidence
The raw draft is available only through the local exam UI. Once sealed the library shows count, subject and SHA-256, not the items. Reports and Observatory expose aggregate results only; no exam prompts/answers are exposed to the optional assistant. The seal is a protocol and digest, not encryption; the device owner and private backups can access such data. Never upload your private backup or test answers to an assistant if you want an independent assessment. To replace an exam, author a new one; a sealed file is never silently edited.
