# Prompt Optimizer

A Claude Agent Skill that turns a rough prompt into a well-built prompt for the AI tool
you will paste it into: Claude, ChatGPT / GPT-5, Gemini, Gemini in Google Workspace,
Llama, Mistral, Microsoft Copilot / Azure OpenAI, or any model.

It looks up the advice that fits your target model and your task in the vendors' official
prompting guides, then rewrites the prompt in that model's house style. You get the
optimized prompt, a short list of what changed and why (with the guide passages cited),
and placeholders like `[AUDIENCE]` for details only you know.

**New here? Read [SETUP.md](SETUP.md)** for step-by-step install and usage.

**Two ways to run it:**

- **Inside Claude** (Claude Code, the Claude desktop app, claude.ai): Claude does the
  rewriting itself with your normal Claude usage. No API key, nothing to configure.
- **Standalone** (command line or a small web app): bring your own model. Use a Claude API
  key, your Claude subscription through the Claude Code CLI, an OpenAI or any
  OpenAI-compatible API key, or a local model in Ollama or LM Studio.

## Install

### Claude Code (plugin marketplace, recommended)

```
/plugin marketplace add Veerdixit/prompt-optimizer-skill
/plugin install prompt-optimizer@prompt-optimizer-marketplace
```

Updates arrive with `/plugin marketplace update prompt-optimizer-marketplace`.

### Claude Code (personal skills folder)

```bash
git clone https://github.com/Veerdixit/prompt-optimizer-skill.git ~/prompt-optimizer-skill
mkdir -p ~/.claude/skills
ln -s ~/prompt-optimizer-skill/skills/prompt-optimizer ~/.claude/skills/prompt-optimizer
```

For one project only, link it into that project's `.claude/skills/` folder instead.
`git pull` in the clone updates the skill.

### claude.ai and the Claude desktop app

1. Download `prompt-optimizer.zip` from the repository's Releases page, or build it with
   `./package_skill.sh` (it lands in `dist/`).
2. In Claude, turn on code execution: **Settings > Capabilities**.
3. Open **Customize > Skills**, choose **+ > Create skill > Upload a skill**, and pick the zip.

### Other agents

The skill follows the open Agent Skills format (a folder with `SKILL.md`), so tools that
install skills from GitHub, such as `npx skills add Veerdixit/prompt-optimizer-skill`, can
install it too.

## Use it in Claude

Just ask:

> Optimize this prompt for ChatGPT: write a cold email to CTOs about our data tool, keep it short

> Turn this into a good Gemini prompt: plan a two-day offsite for 20 engineers

If you don't say which tool the prompt is for, Claude asks. In Claude Code you can also
call it directly with `/prompt-optimizer` (or `/prompt-optimizer:prompt-optimizer` when
installed as a plugin).

## Use it standalone

Python 3.9 or newer, standard library only: nothing to `pip install`.

```bash
cd skills/prompt-optimizer/scripts
python3 optimize.py --list-backends                       # what it can use right now
python3 optimize.py --target gpt-5 "write a cold email to CTOs about our data tool"
python3 optimize.py --target claude-opus-5-5 - < rough-prompt.txt
python3 optimize.py --brief --target gemini "..."         # guidance only, no model call
```

Or start the web app (opens http://127.0.0.1:8765):

```bash
./run.sh
```

### Choosing the model that does the rewriting

Set environment variables, or put them in a `.env` file in this folder or in
`~/.prompt-optimizer/.env` (see `.env.example`). With `PO_BACKEND=auto` (the default) the
first available backend in this order is used, and the web app lists all of them.

| Backend | `PO_BACKEND` | Set up |
|---|---|---|
| Claude API | `anthropic` | `ANTHROPIC_API_KEY`; model with `PO_ANTHROPIC_MODEL` (default `claude-opus-5-5`) |
| Your Claude subscription | `claude-cli` | Install [Claude Code](https://code.claude.com) and sign in once; it runs `claude -p` with tools turned off. Optional `PO_CLAUDE_CLI_MODEL` (for example `sonnet`) |
| OpenAI or OpenAI-compatible | `openai` | `OPENAI_API_KEY`; `OPENAI_BASE_URL` for OpenRouter, Groq, Together, vLLM and others; model with `PO_OPENAI_MODEL` (default `gpt-5`) |
| Ollama | `ollama` | Running Ollama with a chat model (`ollama pull qwen3:14b`); `OLLAMA_URL` if not local |
| LM Studio | `lmstudio` | LM Studio's local server running; `LMSTUDIO_URL` if not on port 1234 |

Command-line flags `--backend` and `--model` override the variables for one run.

Larger models follow the guide advice much more faithfully than small (8B) local models,
which sometimes invent details. If you have an embedding model in Ollama or LM Studio
(for example `ollama pull nomic-embed-text`), the web app switches from keyword search to
hybrid keyword + semantic search on its own.

## The prompting guides

The repository bundles `references/combined-guide.md`, an original synthesis of the
official guides from Anthropic, OpenAI, Google, Meta, Microsoft and Mistral, plus
`references/rewrite-method.md`. That is enough for good results.

For model-specific advice (for example the separate Claude Opus 5.5 or GPT-5 pages),
download the full guides once:

```bash
python3 skills/prompt-optimizer/scripts/fetch_guides.py
```

They are saved to `~/.prompt-optimizer/guides` (change with `PO_GUIDES_DIR`) and picked up
automatically by the command line, the web app, and the skill in Claude Code. You can also
drop any other `.md` guide into that folder; start its file name with the vendor
(`anthropic-`, `openai-`, `google-`, `meta-`, `microsoft-`, `mistral-`) so it is matched
to the right targets.

The full guides are not committed here because they are the publishers' copyrighted
content, and most of them carry no license that allows redistribution. On claude.ai the
skill normally works from the bundled synthesis, because its sandbox usually cannot reach
those sites.

## Files

| Path | What it is |
|---|---|
| `skills/prompt-optimizer/SKILL.md` | The skill: when Claude uses it and the steps it follows |
| `skills/prompt-optimizer/references/` | Bundled knowledge: rewrite method and combined guide |
| `skills/prompt-optimizer/scripts/optimize.py` | Command line: `--brief` for agents, or a full rewrite with a backend |
| `skills/prompt-optimizer/scripts/server.py` | Web app |
| `skills/prompt-optimizer/scripts/po_core.py` | Retrieval, prompt building and the model backends |
| `skills/prompt-optimizer/scripts/fetch_guides.py` | Downloads the full official guides |
| `.claude-plugin/` | Plugin and marketplace manifests for Claude Code |
| `run.sh`, `package_skill.sh` | Start the web app; build the claude.ai upload zip |

## License

MIT for the code and the original text in this repository. Downloaded vendor guides stay
under their publishers' terms.
