---
name: prompt-optimizer
description: Rewrites a rough prompt into an optimized prompt for a chosen AI model (Claude, ChatGPT, Gemini, Llama, Mistral, Copilot), grounded in the vendors' official prompting guides.
---

# Prompt Optimizer

Turn a person's rough prompt into a well-built prompt for the AI tool they will paste it
into. You (Claude) do the rewriting yourself: no API key or other model is needed when
this skill runs inside Claude. The scripts in `scripts/` find the guide passages that fit
the target model and the task, so the rewrite follows the vendor's own advice.

## When to use

The person asks to improve, optimize, rewrite, tighten or "make a better prompt" from a
rough prompt or idea, often for a named tool ("make this a good ChatGPT prompt",
"optimize this for Gemini", "turn this into a Claude system prompt").

## Steps

1. **Get the rough prompt and the target.** Supported targets (ids for the script):
   `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `claude-fable-5-2`,
   `claude` (other Claude versions), `gpt-5` (ChatGPT / GPT-5), `openai` (other GPT),
   `gemini`, `gemini-workspace` (Gemini in Docs, Gmail, Sheets), `llama`, `mistral`,
   `copilot` (Microsoft Copilot / Azure OpenAI), `general` (any model).
   If the person names the tool, use it. If not, and the script's `--detect` finds no
   name in the text, ask once which tool the prompt is for, offering the list above in
   plain words; if they don't care, use `general`.

2. **Retrieve the guidance.** From this skill's folder, run:

   ```bash
   python3 scripts/optimize.py --brief --target <id> "<rough prompt>"
   ```

   (Pass a long prompt on stdin instead: `... --brief --target <id> - < file.txt`.)
   It prints the target's house style and the most relevant numbered guide passages.
   Python 3 standard library only; it reads `references/combined-guide.md` plus any full
   guides the person has downloaded with `scripts/fetch_guides.py`.

   If you cannot run code, read `references/rewrite-method.md` and the target vendor's
   part of `references/combined-guide.md` (section 15 "Provider-specific notes", plus
   sections 2 to 8) instead.

3. **Rewrite** following `references/rewrite-method.md`: keep the person's intent and
   facts, invent nothing, use `[PLACEHOLDERS]` for missing details, apply only the advice
   that fits this request, follow the house style, and keep it proportionate. Apply any
   extra preferences the person gave ("make it concise", "add a JSON output").

4. **Reply** with:
   - `### Optimized prompt` in a fenced code block so it copies cleanly.
   - `### What changed`: 3 to 6 short bullets, each a change you made and why, citing
     the passage number like [2].
   - One line listing the placeholders the person should fill in, if any.
   Do not run the optimized prompt yourself.

## Standalone use (outside Claude)

`scripts/optimize.py` without `--brief` does the rewrite with another model, and
`scripts/server.py` serves a small web app. Both pick a backend from environment variables:
`ANTHROPIC_API_KEY`, the `claude` CLI (the person's Claude subscription),
`OPENAI_API_KEY` with optional `OPENAI_BASE_URL` (any OpenAI-compatible service), a local
Ollama, or LM Studio. See the repository README. Inside Claude, always use `--brief` and
write the prompt yourself.
