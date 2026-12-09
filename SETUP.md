# Setup and usage guide

Prompt Optimizer turns a rough idea into a well-built prompt for the AI tool you plan to
paste it into (Claude, ChatGPT, Gemini, Llama, Mistral, Copilot, or any model). It follows
the advice in each vendor's official prompting guide, so a prompt for ChatGPT is
structured the way OpenAI recommends, a prompt for Claude the way Anthropic recommends,
and so on.

**Pick the path that fits you:**

| You use... | Go to | Needs |
|---|---|---|
| Claude Code (terminal, desktop app or IDE) | [Path A](#path-a-claude-code) | Nothing extra: Claude does the rewriting |
| claude.ai or the Claude desktop/mobile app | [Path B](#path-b-claudeai-and-the-claude-apps) | A Claude plan with code execution turned on |
| No Claude, or you want a standalone app | [Path C](#path-c-standalone-web-app-or-command-line) | Python 3 and one model: an API key or a local model |

---

## Path A: Claude Code

### Install (takes one minute)

In Claude Code, type these two commands:

```
/plugin marketplace add Veerdixit/prompt-optimizer-skill
/plugin install prompt-optimizer@prompt-optimizer-marketplace
```

Restart Claude Code if it asks you to.

<details>
<summary>Prefer not to use plugins? Install it as a personal skill instead</summary>

```bash
git clone https://github.com/Veerdixit/prompt-optimizer-skill.git ~/prompt-optimizer-skill
mkdir -p ~/.claude/skills
ln -s ~/prompt-optimizer-skill/skills/prompt-optimizer ~/.claude/skills/prompt-optimizer
```

On Windows, copy the `skills/prompt-optimizer` folder into
`%USERPROFILE%\.claude\skills\` instead of using `ln -s`.
</details>

### Use it

Just ask in plain words:

```
Optimize this prompt for ChatGPT: write a cold email to CTOs about our data tool, keep it short
```

or call it directly:

```
/prompt-optimizer:prompt-optimizer make a Gemini prompt to plan a 2-day team offsite
```

(Installed as a personal skill, the command is `/prompt-optimizer`.)

Claude uses your normal Claude Code usage. No API key is needed.

### Optional: better, model-specific advice

The skill ships with a condensed guide that works well on its own. To also use the full
official guides (for example the separate pages for Claude Opus 5.5 or GPT-5), run this
once in a terminal:

```bash
python3 ~/.claude/plugins/marketplaces/Veerdixit-prompt-optimizer-skill/skills/prompt-optimizer/scripts/fetch_guides.py
```

If that path doesn't exist on your machine, just ask Claude: *"run the prompt optimizer's
fetch_guides.py script"*. The guides are saved in `~/.prompt-optimizer/guides` and used
automatically from then on.

---

## Path B: claude.ai and the Claude apps

### Install

1. Download **`prompt-optimizer.zip`** from this repository's
   [Releases page](https://github.com/Veerdixit/prompt-optimizer-skill/releases/latest).
   Don't unzip it.
2. In Claude, open **Settings > Capabilities** and turn on code execution
   (shown as "Code execution and file creation" or "Create and edit files").
3. Open **Customize > Skills**, click **+**, choose **Create skill > Upload a skill**, and
   pick the zip.
4. Make sure the skill's toggle is on.

On Team and Enterprise plans an owner may need to allow skills first.

### Use it

Start a new chat and ask, for example:

```
Use the prompt optimizer: turn "summarize this report for my boss" into a good Claude prompt
```

---

## Path C: standalone web app or command line

Use this when you want the optimizer outside Claude, or with a different model.

### 1. Get the code

```bash
git clone https://github.com/Veerdixit/prompt-optimizer-skill.git
cd prompt-optimizer-skill
```

(Or click **Code > Download ZIP** on GitHub and unzip it.) You need Python 3.9 or newer;
there is nothing else to install.

### 2. Connect a model

Choose **one** of these. The app finds it automatically.

**A. Your Claude subscription (no key).** Install [Claude Code](https://code.claude.com)
and sign in once by running `claude`. The optimizer then uses it in the background.

**B. Claude API key.** Get a key at [platform.claude.com](https://platform.claude.com),
then:

```bash
cp .env.example .env
```

Open `.env` in any text editor and set `ANTHROPIC_API_KEY=sk-ant-...`.

**C. OpenAI or another OpenAI-compatible service.** In `.env` set `OPENAI_API_KEY=...`.
For OpenRouter, Groq, Together, a company gateway and the like, also set `OPENAI_BASE_URL`
(for example `https://openrouter.ai/api/v1`) and `PO_OPENAI_MODEL` to a model that
service offers.

**D. A free local model (nothing leaves your computer).**
Install [Ollama](https://ollama.com), then pull a chat model:

```bash
ollama pull qwen3:14b
```

Smaller machines can use `llama3.1` (8B); larger models follow the guides more faithfully.
[LM Studio](https://lmstudio.ai) works too: load a model and start its local server.

Check what the optimizer can see:

```bash
python3 skills/prompt-optimizer/scripts/optimize.py --list-backends
```

If several are available, the first one listed is used. To force one, set
`PO_BACKEND` in `.env` to `anthropic`, `claude-cli`, `openai`, `ollama` or `lmstudio`.

### 3. Run it

**Web app** (opens http://127.0.0.1:8765 in your browser):

```bash
./run.sh
```

Type your rough prompt, click the AI tool it's for, optionally add preferences
("make it concise"), pick the model in the menu, and press **Optimize**. Copy the result
with the **Copy** button. Stop the app with Ctrl+C in the terminal.

On Windows, run `python skills\prompt-optimizer\scripts\server.py` and open
http://127.0.0.1:8765 yourself.

**Command line:**

```bash
cd skills/prompt-optimizer/scripts
python3 optimize.py --target gpt-5 "write a cold email to CTOs about our data tool"
python3 optimize.py --target gemini --extra "make it concise" "plan a team offsite"
python3 optimize.py --target claude-opus-5-5 - < my-rough-prompt.txt
python3 optimize.py --list-targets
```

### 4. Optional: download the full guides

```bash
python3 skills/prompt-optimizer/scripts/fetch_guides.py
```

---

## Getting good results

- **Say which tool the prompt is for.** Each model gets a different structure: XML tags
  for Claude, Identity/Instructions/Context sections for ChatGPT, Persona/Task/Context/Format
  for Gemini, and so on. If you don't say, you'll be asked.
- **Fill in the placeholders.** Details only you know come back as `[LIKE THIS]`, for
  example `[AUDIENCE]` or `[PASTE DOCUMENT HERE]`. The optimizer never makes them up.
  Replace them before you use the prompt.
- **Read "What changed".** Each bullet says what was improved and which guide passage it
  came from, so you learn the techniques as you go.
- **Add preferences** such as "keep it under 100 words", "add a JSON output format" or
  "make it friendlier".

Supported targets: Claude Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2, other Claude versions,
ChatGPT / GPT-5, other OpenAI models, Gemini (app and API), Gemini in Google Workspace,
Llama, Mistral / Le Chat, Microsoft Copilot / Azure OpenAI, and "any model".

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Claude doesn't use the skill | Mention it by name ("use the prompt optimizer"). In Claude Code, run `/plugin` and check it's installed and enabled. On claude.ai, check the skill's toggle and that code execution is on. |
| "No model backend found" | Connect a model (Path C, step 2), then run `--list-backends` again. |
| "Could not reach http://127.0.0.1:11434" | Ollama isn't running: open the Ollama app or run `ollama serve`. |
| HTTP 401 from an API | The key in `.env` is wrong or expired. |
| The rewrite invents details or ignores the format | Use a larger model. Small local models (around 8B) are the usual cause. |
| Port 8765 is in use | `PORT=8800 ./run.sh` |
| PDF guides are skipped by fetch_guides.py | Optional. Install `pdftotext` (`brew install poppler`) or `pip install pypdf`, then run it again. |

## Privacy

Inside Claude, your prompt goes only to Claude. In the standalone app it goes only to the
backend you choose; with Ollama or LM Studio it never leaves your computer. API keys stay
in your local `.env` file, which git ignores.
