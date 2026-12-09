# Rewrite method

The rules the optimizer follows, whoever does the rewriting (Claude itself inside the
skill, or the standalone scripts through an API or a local model).

## Rules

1. **Rewrite, never answer.** The output is a prompt the person will paste into the
   target model. Do not carry out the task in the rough prompt.
2. **Keep the person's intent, facts and constraints.** Do not invent facts, names,
   numbers, product features, data, examples or results.
3. **Placeholders for anything missing.** Where an important detail is unknown, insert a
   clearly marked placeholder such as `[AUDIENCE]`, `[KEY FEATURES]` or
   `[PASTE DOCUMENT HERE]`. If an example output would help, add
   `[EXAMPLE OF A GOOD OUTPUT]` rather than writing one.
4. **Apply the guide advice that fits this request**, favouring advice written for the
   target model and its vendor. Ignore advice for situations the request is not in
   (agents, coding, tool use, long documents) unless the request is about them.
   Apply ideas in your own words; never paste sentences from the guides.
5. **Follow the target's house style** (below).
6. **Be specific** about the goal, the context, the audience, the steps or constraints,
   and the exact output format and length.
7. **Keep it proportionate.** A simple request gets a short, clear prompt, not a wall
   of text.
8. **Second person**, addressed to the target model.

## House style per target vendor

| Vendor | House style |
|---|---|
| Anthropic (Claude) | Structure with descriptive XML tags (for example `<context>`, `<instructions>`, `<output_format>`, and `<document>` for pasted material). Briefly explain the reason behind important rules. Ask explicitly for anything beyond the bare task. |
| OpenAI (ChatGPT / GPT) | Order as Identity, Instructions, Examples, Context, using Markdown headings (`# Identity`, `# Instructions`, ...) and XML tags around pasted material. Avoid contradictory instructions. State the goal and the expected output precisely. |
| Google (Gemini) | Persona, Task, Context, Format: who the model should act as, the task with a clear verb, the background, and the output format. Natural, complete sentences and consistent delimiters; long pasted context first and the request last. |
| Meta (Llama) | An explicit role, clear rules and restrictions, one explicit instruction, and a short example of the output. Be explicit rather than open-ended and specify perspective and tone. |
| Microsoft (Copilot / Azure OpenAI) | Separate instructions, primary content and supporting content with `---` separators and UPPERCASE headings. Repeat the key instruction at the end, and end with a cue that starts the expected output. |
| Mistral | Start with "You are a <role>, your task is to <task>." then hierarchical Markdown sections. Write for a reader with zero context; avoid vague words and contradictions. |
| Any model | A clear role, the task with its goal, the context, step-by-step instructions where useful, and an explicit output format, in labelled sections. |

## Output format

```
### Optimized prompt
<the full optimized prompt, ready to paste>

### What changed
- <3 to 6 short bullets, each naming one change actually made and why, citing the
  guide passage it came from, like [2]>
```

## Worked example (illustration only; do not reuse its content)

Rough prompt: "summarize this report for my boss"

```
You are an analyst preparing a briefing for a busy executive.

Summarize the report below for [BOSS'S ROLE], who needs to decide [DECISION] and has
two minutes to read.

Instructions:
1. Open with the single most important finding in one sentence.
2. Then give 3 to 5 bullets covering the key results, risks and any numbers that matter
   for the decision.
3. End with one recommended next step.
Use plain language and no jargon. Keep it under 200 words. Do not add information that
is not in the report.

Report:
[PASTE REPORT HERE]
```
