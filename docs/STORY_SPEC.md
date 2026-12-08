# Story contract

## Goal

One-minute English scientific explainer driven by an anomaly or suspense hook.

## Duration

```text
target mean:   60s
preferred:     40–120s
review band:   >120s
technical max: 300s (timeout/resource guard only)
```

## Shot structure

```text
1 hook      expected vs observed, question
2 stakes    why the anomaly matters
3 evidence  smallest credible chain
4 mechanism causal explanation
5 boundary  limitation / alternative / cost
6 payoff    what changes if true
7 close     one memorable takeaway
```

Six shots are allowed when one role is redundant. A short piece of context can
be useful, but it should serve the anomaly rather than replace it.

## Narration

- English only in V1.
- 18–28 words per shot.
- Complete sentences.
- No stage directions, camera language or "in this shot".
- No invented numbers; claims must be traceable to the abstract.

## Separation

`narration` is spoken and subtitled.  
`direction` is renderer-only and must never enter TTS or subtitles.

## Hook gate

The first shot must include:

```json
{
  "expected": "...",
  "observed": "...",
  "question": "..."
}
```

Use positive direction: open inside the tension, show what was expected, show
what happened instead, and ask the question the rest of the film answers.

A conventional sentence is allowed when it quickly turns into that tension.
Judge the structure of the opening, not a phrase blacklist. Occasional setup
language is acceptable if the anomaly is present and legible.
