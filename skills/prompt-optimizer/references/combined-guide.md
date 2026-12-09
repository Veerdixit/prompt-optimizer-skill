---
title: Prompt Engineering - Combined Guide
---

# Prompt Engineering: Combined Guide

*A synthesis of the official prompting guides from Anthropic, OpenAI, Google, Meta, Microsoft and Mistral, compiled December 2026.*

The four PDFs were converted to text with Microsoft's `markitdown`, then read together with the eleven Anthropic pages, the two OpenAI web guides, and the Gemini API, Microsoft and Mistral pages. This document pulls out what they agree on and where they differ, then gives provider-specific notes, templates and a checklist. Each point is tagged with the guides it comes from.

---

## Contents

1. [Sources](#1-sources)
2. [What every guide agrees on](#2-what-every-guide-agrees-on)
3. [Anatomy of a good prompt](#3-anatomy-of-a-good-prompt)
4. [Core techniques](#4-core-techniques)
5. [Structure and formatting](#5-structure-and-formatting)
6. [Context, long documents and grounding](#6-context-long-documents-and-grounding)
7. [Reasoning and thinking](#7-reasoning-and-thinking)
8. [Controlling the output](#8-controlling-the-output)
9. [Sampling parameters](#9-sampling-parameters)
10. [Agents and tool use](#10-agents-and-tool-use)
11. [Guardrails and safety](#11-guardrails-and-safety)
12. [Iteration, evaluation and prompt management](#12-iteration-evaluation-and-prompt-management)
13. [Anti-patterns](#13-anti-patterns)
14. [Where the guides disagree](#14-where-the-guides-disagree)
15. [Provider-specific notes](#15-provider-specific-notes)
16. [Reusable templates](#16-reusable-templates)
17. [Prompt checklist](#17-prompt-checklist)

---

## 1. Sources

| Provider | Guide | Format in folder | Focus |
|---|---|---|---|
| Anthropic | Prompt engineering overview | .md | When and how to prompt engineer |
| Anthropic | Prompting best practices | .md | The main Claude reference: clarity, examples, XML, thinking, agents |
| Anthropic | Model pages (Fable 5 / 5.1 / 5.2, Opus 4.8 / 5 / 5.5, Sonnet 5 / 5.5, Haiku 5.5) | .md ×9 | How each model behaves differently and what to change |
| Anthropic | Prompt engineering interactive tutorial | .zip (notebooks) | 9-chapter hands-on course plus appendix on chaining, tools and retrieval |
| OpenAI | Prompt engineering guide | .md | Message roles, Markdown and XML, few-shot, reasoning vs GPT models |
| OpenAI | GPT-5 prompting guide (archived) | .md | Agentic eagerness, tool preambles, reasoning effort, contradictions, metaprompting |
| OpenAI | A practical guide to building agents | .pdf | Agent design, orchestration patterns, guardrails |
| Google | Gemini API prompt design strategies | .md | Inputs, few-shot, components, parameters, Gemini 3 and agent templates |
| Google | Gemini for Workspace prompting guide 101 | .pdf | Business-user prompting: Persona, Task, Context, Format |
| Google | Prompt Engineering whitepaper (Lee Boonstra, Feb 2025) | .pdf | Techniques catalogue, sampling settings, best practices |
| Meta | Llama prompt engineering guide | .pdf | Basics, CoT, self-consistency, RAG, PAL, hallucinations |
| Microsoft | Azure OpenAI (Foundry) prompt engineering techniques | .md | Prompt components, cues, recency bias, grounding, token efficiency |
| Mistral | Prompting guide | .md | Structure, formatting, what to avoid, classification and evaluation examples |

---

## 2. What every guide agrees on

These points come up in nearly every source and can be treated as settled practice.

| Principle | What it means | Sources |
|---|---|---|
| **Be clear, specific and direct** | State exactly what you want, including format, length and audience. Vague prompts get generic answers. | All |
| **Give context and the reason behind it** | Supply the information the model needs and explain *why* a rule exists. The model generalises from the reason. | Anthropic, Google (all three), Meta, Microsoft, Mistral |
| **Show examples (few-shot)** | Examples are the most reliable way to fix format, tone and labels. | All |
| **Separate parts of the prompt clearly** | Use Markdown headings, XML tags or delimiters so instructions, context, examples and input don't blur together. | Anthropic, OpenAI, Google API, Microsoft, Mistral |
| **Assign a role or purpose** | One sentence such as "You are a ..." focuses tone and domain. | Anthropic, OpenAI, Google (all three), Meta, Mistral |
| **Break complex work into steps** | Split into sub-tasks, chain prompts, or ask for step-by-step reasoning. | All |
| **Specify the output format** | Ask for JSON, a table, bullets or a fixed schema. Use structured-output features where available. | All |
| **Ground answers in supplied data** | Provide documents or retrieved data (RAG), and ask the model to cite or quote them to reduce hallucination. | Anthropic, OpenAI, Google API, Meta, Microsoft |
| **Give the model a way out** | Tell it what to say when the answer isn't available ("say you don't know", "respond 'not found'"). | Meta, Microsoft, Google API |
| **Iterate and test** | Prompting is empirical. Change one thing at a time and measure against evals. | All |
| **Re-test when the model changes** | Prompts tuned for one model or version can degrade on the next. | Anthropic, OpenAI, Google whitepaper, Mistral |

> **Anthropic's key test:** show your prompt to a colleague with no context on the task. If they would be confused, the model will be too. Mistral says the same: write for someone with no prior context.

---

## 3. Anatomy of a good prompt

The guides use different names for the same building blocks:

| Block | Anthropic | OpenAI | Google Workspace | Google API / whitepaper | Microsoft | Mistral |
|---|---|---|---|---|---|---|
| Who the model is | Role (system prompt) | Identity | Persona | System / role prompt | Instructions (system message) | Purpose ("You are a <role>, your task is <task>") |
| What to do | Clear, direct instructions | Instructions | **Task** (always include a verb) | Instructions and constraints | Instructions | Structured instructions |
| Background | Context and motivation | Context | Context | Context | Supporting content | Context |
| Demonstrations | Examples in `<example>` tags | Examples | (not covered) | Few-shot examples | Examples | Few-shot |
| Shape of the answer | Format instructions or XML indicators | (in Instructions) | Format | Output format or schema | Cue or output structure | Response format or structured outputs |
| The thing to process | Documents or inputs (XML) | User message | Your files (@-mention) | Input (question, task, entity, completion) | Primary content | User prompt |

**Recommended order** (OpenAI, Google API, Anthropic):

1. Identity or role
2. Instructions and rules
3. Examples
4. Context or reference material
5. The actual input or question

For **long inputs (about 20k tokens or more)**, Anthropic and Google both say to put the documents *first* and the question *last*. Anthropic measured up to 30% better answers this way.

OpenAI adds a cost point: keep the reusable parts (instructions, examples) at the start so the shared prefix can be **prompt-cached**, and put the changing user input last.

---

## 4. Core techniques

| Technique | What it is | When to use | Sources |
|---|---|---|---|
| **Zero-shot** | Task description only | Simple, well-known tasks | Google whitepaper, Meta, Google API |
| **One-shot / few-shot** | 1 to several input→output examples | To fix format, labels, tone or style | All |
| **System prompting** | Overall rules and output requirements | Every production app | Google whitepaper, OpenAI, Mistral |
| **Role prompting** | Give the model a persona | To set tone, expertise or audience | All |
| **Contextual prompting** | Add task-specific background | When the answer depends on facts it may not know | Google whitepaper, Google API |
| **Step-back prompting** | Ask a general question first, then feed that answer into the specific task | Creative or knowledge-heavy tasks | Google whitepaper |
| **Chain of thought (CoT)** | Ask the model to reason step by step before answering | Maths, logic, multi-step problems, on non-reasoning models | Google whitepaper, Meta, Microsoft, Anthropic |
| **Self-consistency** | Sample several CoT answers at higher temperature, take the majority | High-stakes single-answer tasks where extra cost is acceptable | Google whitepaper, Meta |
| **Tree of thoughts** | Explore several reasoning branches | Complex exploratory problems | Google whitepaper |
| **ReAct** | Interleave reasoning with tool actions | Agents, search, tool use | Google whitepaper, Microsoft ("affordances") |
| **Program-aided (PAL)** | Have the model write code to compute the answer | Arithmetic and counting | Meta, Google API (code execution tool) |
| **Prompt chaining** | Output of one prompt feeds the next | Pipelines where you need to inspect intermediate steps | Anthropic, Google API, Microsoft |
| **Aggregation** | Process data parts in parallel, then combine | Large inputs | Google API |
| **Completion / cue / priming** | Start the answer for the model ("Here's a bulleted list:\n- ") | Forcing a format on older or base models | Microsoft, Google API (see section 14 for Claude) |
| **Automatic prompt engineering / metaprompting** | Ask a model to write or improve prompts | Drafting and debugging prompts | Google whitepaper, OpenAI GPT-5, Anthropic (ask Claude to generate examples) |

### Few-shot details

- **How many:** Anthropic suggests 3–5. The Google whitepaper suggests starting with about 6 for classification. Google API warns that too many can cause overfitting.
- **Make them diverse and relevant:** cover edge cases so the model doesn't copy unintended patterns (Anthropic, OpenAI, Google).
- **Keep formatting identical** across examples: tags, whitespace, newlines and separators (Google API).
- **Mix up the classes** in classification examples so the model doesn't learn their order (Google whitepaper).
- **Wrap them** in `<example>` / `<examples>` tags so they aren't mistaken for instructions (Anthropic).
- Google API goes furthest: "always include few-shot examples". Clear enough examples can even replace instructions.

---

## 5. Structure and formatting

- **Markdown and XML are the standard delimiters.** Models have seen huge amounts of both in training (Microsoft, Mistral). Use Markdown headings for sections and XML tags for content blocks (OpenAI).
- **Pick one style and use it consistently** within a prompt (Google API, Anthropic).
- **Use descriptive tag names and nest them** for hierarchy, for example `<documents><document><source>…</source><document_content>…</document_content></document></documents>` (Anthropic).
- **XML attributes** can carry metadata your instructions refer to (OpenAI).
- **Separators** such as `---` can also act as stop sequences (Microsoft).
- **Turn complicated rules into a decision tree** of ordered if/otherwise steps rather than loose rules that can conflict (Mistral).
- **Your prompt's style shapes the output's style.** Less Markdown in the prompt gives less Markdown in the answer (Anthropic).

---

## 6. Context, long documents and grounding

- **Supply the facts.** Don't assume the model knows proprietary, recent or niche information (all). Meta and OpenAI describe this as RAG: retrieve and insert the data.
- **Grounding data is the most reliable fix for accuracy.** The closer the source is to the final answer, the less the model has to infer (Microsoft).
- **Ask for quotes or citations first.** For long documents, have the model pull relevant quotes before answering (Anthropic). Requiring citations means a hallucination needs two errors, not one (Microsoft).
- **Ask for verifiable structure,** for example (entity, relationship, entity) triples instead of compound sentences (Microsoft).
- **Strict grounding clause:** Google provides a system-instruction block that limits the model to the supplied context and makes it say when information is missing (see section 16).
- **Anchor long context:** after a big block of data, use a bridge such as "Based on the information above…" (Google API).
- **Use tools for facts and maths:** enable search grounding for recent facts and code execution for any calculation (Google API, Meta PAL).
- **Repeat key instructions after the content.** Models can have recency bias (Microsoft).
- **Mind the context window and token cost.** Tables are cheaper than JSON for input data, and watch stray whitespace (Microsoft). Models read tokens faster than they write them, so only generate what's needed (Mistral).
- **Use JSON Schemas for input,** not just output, to show the model the data's structure (Google whitepaper).

---

## 7. Reasoning and thinking

The biggest shift across the newer guides is **reasoning models**, which think internally before answering.

| Guidance | Sources |
|---|---|
| Reasoning models do better with **high-level goals**. Non-reasoning GPT models need **precise, explicit steps**. ("Senior co-worker vs junior co-worker.") | OpenAI |
| Prefer general instructions ("think thoroughly") over a hand-written step-by-step plan. The model's own reasoning often beats yours. | Anthropic |
| With built-in thinking, you usually don't need to ask the model to show its plan in the answer. For hard problems, "think very hard before answering" helps. | Google API (Gemini 3/4) |
| Classic **manual CoT** ("think step by step, then answer in `<answer>` tags") is now a **fallback** for when thinking is off. | Anthropic, Microsoft (non-reasoning models only) |
| **Don't ask current models to write out their reasoning in the reply.** Recent Claude models may refuse (`reasoning_extraction`), and Microsoft says extracting reasoning other than through the summary parameter may break its Acceptable Use Policy. | Anthropic (Fable 5.x), Microsoft |
| Control depth with an **effort / reasoning_effort** setting, not with prompt tricks. Lower it for speed and cost, raise it for hard or long tasks. | Anthropic, OpenAI GPT-5 |
| Put the **answer after the reasoning**, and make it extractable. | Google whitepaper |
| **Ask for a self-check:** "Before you finish, verify your answer against [criteria]." Exception: Claude Opus 5 already self-verifies, so extra checks cause over-verification. | Anthropic |
| Examples still help with thinking. Show the problem, the method and the expected answer. | Anthropic |

---

## 8. Controlling the output

- **Say what to do, not what not to do.** "Write in flowing prose paragraphs" works better than "don't use Markdown" (Anthropic). The Google whitepaper agrees: prefer **instructions over constraints**, and keep constraints for safety, strict formats or hard requirements.
- **Length:** request it explicitly ("3 paragraphs", "tweet length"). A max-token limit only truncates the output. It doesn't make the writing more concise (Google whitepaper). On reasoning models, effort barely changes reply length, so use the prompt for that (Anthropic Fable 5.2).
- **Verbosity:** OpenAI GPT-5 has a `verbosity` parameter and also follows natural-language overrides. For example, Cursor set low verbosity overall but asked for verbose code.
- **Structured output:** for extraction, classification, parsing and ranking, ask for JSON. It gives consistent style, data types, sorting and fewer hallucinations (Google whitepaper). Use the provider's structured-output or schema feature for anything complex (OpenAI, Google API, Mistral, Anthropic). Use a JSON-repair library for truncated output (Google whitepaper).
- **No preamble:** say "Respond directly without preamble" (Anthropic), or combine a role, rules, an example and a format (Meta's "robot that only outputs JSON").
- **Ratings:** use **worded scales** (Very Low … Very Good) rather than 1–5 numbers, and convert afterwards (Mistral).
- **Don't make the model count words.** Pass character counts in as data instead (Mistral).
- **Markdown in APIs:** GPT-5 doesn't format in Markdown by default. Ask for it, and repeat the instruction every 3–5 user turns in long chats (OpenAI).
- **Tone and style:** name it (formal, casual, technical) and the audience (Google Workspace, Meta).

---

## 9. Sampling parameters

| Parameter | Effect | Starting points (Google whitepaper) |
|---|---|---|
| Temperature | Randomness. 0 is close to deterministic. | Balanced: 0.2 · Creative: 0.9 · Factual: 0.1 · Single right answer: 0 |
| Top-P (nucleus) | Keep tokens up to cumulative probability P | Balanced 0.95 · Creative 0.99 · Factual 0.9 |
| Top-K | Keep the K most likely tokens | Balanced 30 · Creative 40 · Factual 20 |
| Max output tokens | Hard cap. It truncates rather than shortens. | Set to fit the task |
| Stop sequences | End generation at a marker | Pick a string that won't appear in normal output |

**Important caveats:**

- **Gemini 4 and Gemini 3.6+ ignore temperature, top-p and top-k** and will eventually reject them. For earlier Gemini 3 models, leave them at defaults (Google API).
- On reasoning models, **effort** largely replaces sampling settings as the main control (Anthropic, OpenAI).
- Extreme settings cancel each other out: temperature 0 or top-K 1 makes the others irrelevant (Google whitepaper).
- A **repetition loop** (filler text repeated until the limit) can happen at both very low and very high temperature (Google whitepaper).
- For CoT on non-reasoning models, the whitepaper recommends temperature 0. Microsoft suggests adjusting temperature *or* top-p, not both.

---

## 10. Agents and tool use

### Designing an agent (OpenAI's agents guide)

- **An agent is a model, tools and instructions** running in a loop until an exit condition is met: a final-output tool, a reply with no tool call, an error, or a turn limit.
- **Use agents where rules break down:** nuanced judgement, rule sets too complex to maintain, or heavy unstructured data. Otherwise a deterministic workflow may be enough.
- **Choosing a model:** build the prototype on the most capable model, set up evals, then swap in smaller models where accuracy holds.
- **Tool types:** data (read), action (write), and orchestration (other agents as tools). Give tools clear names, parameters and descriptions.
- **Start with one agent** and add tools. Split into several agents only when prompts are full of if/else branches or the tools overlap and get confused. Some setups handle 15+ distinct tools fine, while others struggle with under 10 overlapping ones.
- **Two orchestration patterns:** *Manager* (a central agent calls specialist agents as tools) and *Decentralised* (agents hand off control to each other).
- **Prompt templates with variables** instead of many separate prompts.
- **Write agent instructions from existing SOPs or help articles:** break them into steps, make each step a concrete action, and cover edge cases. You can have a model convert the documents for you.

### Prompting agents (Anthropic, OpenAI GPT-5, Google API)

- **Calibrate eagerness.** To get *less*: lower effort, define clear search criteria, set tool-call budgets, and give an escape hatch ("proceed even if not fully certain"). To get *more*: raise effort and add persistence instructions ("keep going until the task is fully resolved") (OpenAI).
- **State stop conditions and risk levels per tool.** Payment or delete tools need a low threshold for asking the user, while search needs a high one (OpenAI, Google "risk assessment", Anthropic "balancing autonomy and safety").
- **Tool preambles and progress updates.** Ask the model to state its plan before acting and to give short updates during long runs. This matters most when a person is watching (OpenAI, Anthropic Fable 5.x, Sonnet 5.5, Opus 5.5).
- **Be explicit about action vs suggestion.** "Can you suggest changes" gets suggestions. "Change this function to…" gets edits (Anthropic).
- **Don't over-prompt newer models.** Language like "CRITICAL: you MUST use this tool" written for older models now causes over-triggering. Soften it (Anthropic, and Cursor's experience in OpenAI's GPT-5 guide).
- **Parallel tool calls:** independent reads and searches can run at once, and this is promptable (Anthropic, OpenAI).
- **Finish the whole task.** Newer models sometimes stop early, especially at low effort. Add explicit "finish everything" instructions and say how to handle ordinary obstacles (Anthropic Fable 5.2, Haiku 5.5, OpenAI GPT-5).
- **Long-horizon state:** keep progress notes, structured test or status files (JSON) and git history, and use a different first prompt to set up the framework (Anthropic).
- **Subagents:** current models delegate on their own. Describe the subagent's cost and when delegation is worthwhile, so it isn't overused (Anthropic).
- **Reasoning persistence:** pass reasoning back between tool calls (OpenAI's Responses API `previous_response_id`; Anthropic's append-only history with thinking blocks unchanged).
- **Gemini's agent dimensions** to set explicitly: logical decomposition, problem diagnosis, information exhaustiveness, adaptability, persistence, risk assessment, ambiguity handling, verbosity and precision (Google API).
- **Clean out stale cautions.** Old "never retry"-style notes in memory make capable models over-cautious. Name the routine steps that need no approval, and write "ask before deleting files" rather than "never delete files" (Anthropic Fable 5.2).
- **Coding agents:** tell them to verify changes, avoid hard-coding to pass tests, keep changes in scope, match codebase conventions, and say who owns the code (Anthropic, OpenAI).

---

## 11. Guardrails and safety

From OpenAI's agents guide, with support from Anthropic and Microsoft:

- **Layer guardrails.** No single one is enough. Combine relevance classifiers, safety (jailbreak or injection) classifiers, PII filters, moderation, rule-based checks (blocklists, regex, length limits) and output validation.
- **Rate each tool's risk** (read vs write, reversible or not, permissions, financial impact) and require checks or human approval for high-risk calls.
- **Plan for humans:** escalate after repeated failures and before high-risk actions such as refunds, cancellations or payments.
- **Separate data from instructions.** Mark user or pasted content clearly as data, not commands (Google API's XML example, Anthropic's guidance on marking pasted text, and tutorial chapter 4).
- **Guardrails need real security behind them:** authentication, access controls and standard software security (OpenAI).
- Anthropic provides ready-made system-prompt blocks for payments or financial records and for medication dosing, to be used word for word.

---

## 12. Iteration, evaluation and prompt management

- **Define success criteria and evals before you tune** (Anthropic overview, OpenAI).
- **Pin model snapshots in production,** and re-run evals when you upgrade (OpenAI, Google whitepaper).
- **Keep prompts in code:** typed inputs, code review, tests, feature flags and staged rollouts (OpenAI). Store prompts in separate files from code (Google whitepaper).
- **Log every attempt:** name, version, goal, model, temperature, top-K, top-P, token limit, prompt, output and result (OK / not OK / sometimes OK). The whitepaper provides a table template.
- **Iterate one change at a time:** rephrase, switch to an analogous task (for example, multiple choice), or reorder the content (Google API).
- **Use the model to improve prompts:** ask it what to add or remove to get a behaviour (OpenAI metaprompting), use the prompt optimiser tools, or have it check your examples (Anthropic).
- **Hunt for contradictions.** Precise models spend reasoning trying to reconcile conflicting rules. Review long, shared prompts for conflicts (OpenAI GPT-5, Mistral).
- **Gather user feedback** and get several people to attempt a prompt (Meta, Google whitepaper).
- **Conversational iteration** for business users: refine with follow-ups, and ask "What questions do you have for me that would help you provide the best output?" (Google Workspace).

---

## 13. Anti-patterns

| Don't | Do instead | Source |
|---|---|---|
| Use vague words ("interesting", "better", "too long", "many") | Give concrete criteria and numbers | Mistral |
| Leave contradictory rules in long prompts | Resolve them, or use a decision tree with priorities | Mistral, OpenAI |
| Shout ("CRITICAL", "MUST") at modern models | State the rule plainly with its reason | Anthropic, OpenAI (Cursor) |
| Stack "don't" constraints | State the desired behaviour positively | Anthropic, Google whitepaper |
| Ask the model to count words or characters | Supply the counts as input | Mistral |
| Generate more tokens than needed | Output only the delta or decision | Mistral, Google whitepaper |
| Use numeric 1–5 ratings | Use a worded scale | Mistral |
| Ask reasoning models to print their chain of thought | Use thinking summaries or effort settings | Anthropic, Microsoft |
| Rely on prefill on current Claude models | Use instructions, structured outputs or XML tags | Anthropic |
| Carry old prompts over to a new model unchanged | Re-test and remove outdated workarounds | Anthropic, OpenAI, Google |
| Pack several unrelated tasks into one prompt | Split them into separate prompts or a chain | Google Workspace, Google API |
| Let the model do maths in its head | Ask for code, or enable code execution | Meta, Google API |
| Use jargon or overly complex language | Use plain, complete sentences | Meta, Google Workspace, Google whitepaper |

---

## 14. Where the guides disagree

| Topic | View A | View B | Practical take |
|---|---|---|---|
| **Prefill / cues** | Microsoft and Google API: start the answer for the model ("cue", "completion strategy") | Anthropic: prefill on the last assistant turn returns an error from Claude 4.6 onwards | Use cues on models that support them. On current Claude, use instructions or structured outputs. |
| **Manual chain of thought** | Google whitepaper and Meta: a core technique | OpenAI, Anthropic, Microsoft and Google API: reasoning models think internally, so manual CoT is a fallback, and printing reasoning may be refused | Use it on non-reasoning models only |
| **Temperature for reasoning** | Google whitepaper: set 0 for CoT | Google API: Gemini 3.6+ ignores temperature. Anthropic and OpenAI steer with effort. | Tune temperature only on models that still honour it |
| **Instruction placement** | Microsoft: put the task at the start, and possibly repeat it at the end | Anthropic and Google: with long context, put documents first and the question last | Put the role and rules first, long data in the middle, and the specific question last |
| **How many examples** | Google API: always include them, and they can replace instructions | Anthropic: 3–5. Google whitepaper: start at about 6. Google API: too many can overfit. | Start with 3–6 diverse examples and measure |
| **Constraints** | Google Workspace: use both instructions and constraints | Google whitepaper and Anthropic: prefer positive instructions, and keep constraints for safety and format | Lead with positive instructions and add a few precise constraints |
| **Thoroughness prompting** | Older practice: "be thorough, always use tool X" | Anthropic and OpenAI: newer models over-trigger with this | Remove anti-laziness prompts after upgrading |

---

## 15. Provider-specific notes

### Anthropic (Claude)
- XML tags are the native way to structure prompts. Use descriptive, nested tags.
- Explain the *why* behind rules. Claude generalises from reasons.
- Current models follow instructions literally and closely. If you want extra effort or features, ask for them explicitly ("include as many relevant features as possible").
- Use adaptive thinking and the `effort` parameter (`low`/`medium`/`high`/`xhigh`/`max`). `budget_tokens` is retired on 4.7+ models. On Fable 5.2, start at `high` and test `medium`.
- Prefill is no longer supported from 4.6 onwards. Use structured outputs, instructions or tags instead.
- Keep conversation history append-only and pass thinking blocks back unchanged.
- Model-specific quirks are on each model page. For example, Opus 5 writes long by default, Fable 5.x gives few progress updates, and Fable 5.2 changes behaviour depending on who it's told owns the code.
- The interactive tutorial covers basic structure, clarity, roles, separating data from instructions, output formatting, thinking step by step, examples, avoiding hallucinations, complex prompts, chaining, tool use and retrieval.

### OpenAI (GPT)
- Message roles: `developer` (rules, like a function definition) > `user` (inputs, like arguments) > `assistant`.
- Developer message order: Identity → Instructions → Examples → Context.
- Reasoning models need goals. GPT (non-reasoning) models need explicit steps.
- GPT-5 controls are `reasoning_effort` (including `minimal`) and `verbosity`. Use the Responses API so reasoning persists between tool calls.
- GPT-5 is very precise, so contradictions are costly. Use the prompt optimiser.
- Use `apply_patch` for code edits, to match the training distribution.
- For frontend work, the recommended stack is Next.js/React, Tailwind, shadcn/ui and Radix, with Lucide or Heroicons and Motion.

### Google (Gemini)
- For Workspace users: **Persona · Task · Context · Format**. Always include a verb. Write in natural, complete sentences, keep it concise, and refine with follow-up prompts.
- For Gemini 3+: be precise and direct, use consistent delimiters, define ambiguous terms, put critical rules in the system instruction, put long context first and the question last, and ask for detail if you want it (default answers are terse).
- Gemini 3 Flash: add current-date, knowledge-cutoff and strict-grounding clauses to the system instruction.
- Use search grounding for recent facts and code execution for any maths.
- If you get a safety "fallback response", try a higher temperature (older models).
- The whitepaper is the most complete catalogue of techniques (zero/few-shot, system, role, contextual, step-back, CoT, self-consistency, ToT, ReAct, automatic prompt engineering, code prompting).

### Meta (Llama)
- Explicit instructions beat open-ended prompts. Use stylisation, formatting and restrictions ("only cite sources from 2020 onwards").
- Combine role, rules, an explicit instruction and an example to remove filler tokens.
- Self-consistency and program-aided language are recommended for accuracy and arithmetic.
- To reduce hallucination, add context, ask for sources, and specify perspective and tone.

### Microsoft (Azure OpenAI / Foundry)
- Prompt components: instructions, primary content, examples, cue, supporting content.
- Watch for recency bias: repeat instructions at the end.
- Prime the output with a cue, and use clear syntax (`---` separators, UPPERCASE headings).
- Use affordances (search calls) and paste the results back in.
- Ask for citations and structured facts to reduce fabrication.
- Be token-efficient: use tables over JSON for input, and watch whitespace.
- These techniques are aimed at non-reasoning GPT models, not GPT-5 or o-series.

### Mistral
- Start with "You are a <role>, your task is to <task>."
- Use hierarchical Markdown sections. Write for a reader with zero context.
- For classification, either ask for a single compound label or JSON. Enforce categories with structured outputs.
- Avoid blurry words, contradictions, word counting, excess generation and numeric scales.
- If you can't set a system prompt, concatenate it into the user message.

---

## 16. Reusable templates

### A. General-purpose system prompt (merged from OpenAI, Google and Mistral structures)

```markdown
# Identity
You are a [role] helping [audience] to [goal]. [One line on tone and style.]

# Instructions
1. [Step or rule, stated positively, with the reason if it isn't obvious]
2. [...]
- If [edge case], then [action].
- If the answer is not in the provided context, say "I don't know" rather than guessing.

# Output format
[Exact format: JSON schema / table columns / number of paragraphs / length]

# Examples
<example>
Input: [...]
Output: [...]
</example>
<example>
Input: [different case]
Output: [...]
</example>
```

User turn:

```xml
<context>
[Documents, data or background. Put long material here, before the question.]
</context>
<task>
Based on the context above, [specific request].
</task>
```

### B. Business-user prompt (Google Workspace formula)

> **You are** a [persona]. **[Verb]** a [deliverable] **for** [audience] **based on** [context or @file]. **Format:** [bullets / table / under 150 words]. **Tone:** [formal / friendly].

### C. Classification (Mistral pattern)

```markdown
You are a [domain] classifier. Your task is to assign the input to exactly one category.

# Categories
- category_a: [definition]
- category_b: [definition]
- other: anything not covered above

# Response format
{"category": "<category>"}

# Examples
Input: [...]
Output: {"category": "category_a"}
```

### D. Strict grounding clause (Google, for RAG)

```text
You are a strictly grounded assistant limited to the information provided in the
User Context. Rely only on facts directly stated in that context. Do not use outside
knowledge or infer beyond what is written. If the answer is not explicitly in the
context, say that the information is not available.
```

### E. Agent system prompt skeleton (Anthropic, OpenAI and Google combined)

```markdown
# Role
You are an agent that [goal] using the tools provided.

# Workflow
- Plan briefly before the first tool call and tell the user what you're about to do.
- Run independent reads and searches in parallel.
- Keep going until the whole task is done. Treat ordinary errors and timeouts as
  problems to diagnose and work around, not reasons to stop.
- Give a one-line progress update after each notable step.

# Risk and approvals
- Read-only actions (search, read, list): proceed without asking.
- Ask the user before: [irreversible or external actions, e.g. sending messages,
  payments, deleting data].

# Stopping
Stop when [success criteria]. If blocked after [N] attempts, explain what you tried
and hand back to the user.

# Final report
Write for a reader who hasn't seen your tool calls: the outcome first, then what
changed and anything left to check.
```

### F. Metaprompt for fixing a prompt (OpenAI)

```text
Here is a prompt: [PROMPT]
The desired behaviour is [X], but the prompt produces [Y].
While keeping as much of the existing prompt intact as possible, what minimal edits
or additions would you make so the model consistently produces the desired behaviour?
```

### G. Prompt log entry (Google whitepaper)

| Field | Value |
|---|---|
| Name / version | |
| Goal | |
| Model and version | |
| Temperature / Top-K / Top-P / token limit | |
| Prompt (full text) | |
| Output | |
| Result (OK / not OK / sometimes OK) and notes | |

---

## 17. Prompt checklist

**Before writing**
- [ ] Success criteria and a small eval set are defined
- [ ] The right model is chosen (reasoning vs fast) and the effort or temperature is set

**The prompt**
- [ ] Role or purpose in one sentence
- [ ] Clear task with an action verb
- [ ] Context and the *reason* behind non-obvious rules
- [ ] Sections separated with Markdown or XML, in one consistent style
- [ ] 3–6 diverse, consistently formatted examples (where format matters)
- [ ] Output format specified, using structured outputs or a schema where possible
- [ ] Instructions stated positively, with few constraints and no contradictions
- [ ] A way out for missing information ("say you don't know")
- [ ] Long documents first, question last, with an anchor phrase between them
- [ ] User-supplied content marked as data

**For agents**
- [ ] Tools have clear names, parameters and descriptions, without overlap
- [ ] Stop conditions, risk levels and approval rules are stated
- [ ] Progress updates and a final report format are requested
- [ ] Old "be thorough / MUST use tool" language from earlier models is removed

**After writing**
- [ ] Tested against the eval set, changing one thing at a time
- [ ] Each attempt is logged with its settings
- [ ] The model snapshot is pinned in production, and evals are re-run on every model upgrade

---

*Source files for every point above are in the same folder ("prompt guide"). The markitdown conversions of the four PDFs are in the `markitdown` subfolder.*
