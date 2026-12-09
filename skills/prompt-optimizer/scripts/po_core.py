"""Prompt Optimizer core: guide retrieval, prompt building and pluggable LLM backends.

Standard library only. Used by optimize.py (command line) and server.py (web app).

Backends (pick with PO_BACKEND, or leave it on "auto"):
  anthropic   Claude API         ANTHROPIC_API_KEY (or ANTHROPIC_AUTH_TOKEN), PO_ANTHROPIC_MODEL
  claude-cli  Claude Code CLI    uses your Claude subscription via `claude -p`, PO_CLAUDE_CLI_MODEL
  openai      OpenAI-compatible  OPENAI_API_KEY, OPENAI_BASE_URL, PO_OPENAI_MODEL
  ollama      local Ollama       OLLAMA_URL (default http://127.0.0.1:11434)
  lmstudio    local LM Studio    LMSTUDIO_URL (default http://127.0.0.1:1234)
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REFERENCES_DIR = SKILL_DIR / "references"
USER_DIR = Path(os.environ.get("PO_HOME", Path.home() / ".prompt-optimizer"))
GUIDES_DIR = Path(os.environ.get("PO_GUIDES_DIR", USER_DIR / "guides"))
CACHE_DIR = USER_DIR / "cache"


def load_env_file():
    """Read KEY=VALUE lines from a .env file (repo root or ~/.prompt-optimizer) into os.environ."""
    for path in (SKILL_DIR.parent.parent / ".env", USER_DIR / ".env"):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip().removeprefix("export ").strip()
            os.environ.setdefault(key, value.strip().strip('"').strip("'"))


load_env_file()

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
LMSTUDIO_URL = os.environ.get("LMSTUDIO_URL", "http://127.0.0.1:1234").rstrip("/")
NUM_CTX = int(os.environ.get("NUM_CTX", "16384"))

# --------------------------------------------------------------------------- targets
# vendor: which guides to favour. hint: filename fragment of a model-specific guide.
TARGETS = [
    {"id": "claude-opus-5-5", "label": "Claude Opus 5.5", "group": "Anthropic", "vendor": "anthropic", "hint": "opus-5-5"},
    {"id": "claude-sonnet-5-5", "label": "Claude Sonnet 5.5", "group": "Anthropic", "vendor": "anthropic", "hint": "sonnet-5-5"},
    {"id": "claude-haiku-5-5", "label": "Claude Haiku 5.5", "group": "Anthropic", "vendor": "anthropic", "hint": "haiku-5-5"},
    {"id": "claude-fable-5-2", "label": "Claude Fable 5.2", "group": "Anthropic", "vendor": "anthropic", "hint": "fable-5-2"},
    {"id": "claude", "label": "Claude (other versions)", "group": "Anthropic", "vendor": "anthropic", "hint": "best-practices"},
    {"id": "gpt-5", "label": "ChatGPT / GPT-5", "group": "OpenAI", "vendor": "openai", "hint": "gpt-5"},
    {"id": "openai", "label": "OpenAI (other GPT models)", "group": "OpenAI", "vendor": "openai", "hint": "prompt-engineering"},
    {"id": "gemini", "label": "Gemini (app / API)", "group": "Google", "vendor": "google", "hint": "gemini-api"},
    {"id": "gemini-workspace", "label": "Gemini in Google Workspace", "group": "Google", "vendor": "google", "hint": "workspace"},
    {"id": "llama", "label": "Llama", "group": "Meta", "vendor": "meta", "hint": "llama"},
    {"id": "mistral", "label": "Mistral / Le Chat", "group": "Mistral", "vendor": "mistral", "hint": "mistral"},
    {"id": "copilot", "label": "Microsoft Copilot / Azure OpenAI", "group": "Microsoft", "vendor": "microsoft", "hint": "azure"},
    {"id": "general", "label": "Any model (general)", "group": "General", "vendor": "general", "hint": ""},
]
TARGET_BY_ID = {t["id"]: t for t in TARGETS}

# House style per vendor (same text as references/rewrite-method.md).
STYLE = {
    "anthropic": "Structure the prompt with descriptive XML tags (for example <context>, <instructions>, <output_format>, and <document> for pasted material). Briefly explain the reason behind important rules. Ask explicitly for anything beyond the bare task.",
    "openai": "Order the prompt as Identity, Instructions, Examples, Context, using Markdown headings (# Identity, # Instructions, ...) and XML tags around pasted material. Avoid contradictory instructions. State the goal and the expected output precisely.",
    "google": "Follow Persona, Task, Context, Format: who the model should act as, the task with a clear verb, the background, and the output format. Use natural, complete sentences and consistent delimiters; put long pasted context first and the request last.",
    "meta": "Use an explicit role, clear rules and restrictions, one explicit instruction, and a short example of the output. Be explicit rather than open-ended and specify perspective and tone.",
    "microsoft": "Separate instructions, primary content and supporting content with --- separators and UPPERCASE headings. Repeat the key instruction at the end, and end with a cue that starts the expected output.",
    "mistral": "Start with 'You are a <role>, your task is to <task>.' then use hierarchical Markdown sections. Write for a reader with zero context; avoid vague words and contradictions.",
    "general": "Use a clear role, the task with its goal, the context, step-by-step instructions where useful, and an explicit output format, separated into labelled sections.",
}
# Headings of the per-vendor notes in the combined guide (section 15).
VENDOR_NAMES = {
    "anthropic": "Anthropic (Claude)", "openai": "OpenAI (GPT)", "google": "Google (Gemini)",
    "meta": "Meta (Llama)", "microsoft": "Microsoft (Azure OpenAI", "mistral": "Mistral",
}

# Words in a rough prompt that reveal the target.
DETECT = [
    (r"\bopus\b", "claude-opus-5-5"), (r"\bsonnet\b", "claude-sonnet-5-5"), (r"\bhaiku\b", "claude-haiku-5-5"),
    (r"\bfable\b", "claude-fable-5-2"), (r"\bclaude\b", "claude"), (r"\b(chat ?gpt|gpt[- ]?5|gpt)\b", "gpt-5"),
    (r"\b(google docs|gmail|google sheets|workspace)\b", "gemini-workspace"), (r"\bgemini\b", "gemini"),
    (r"\bllama\b", "llama"), (r"\b(mistral|le chat)\b", "mistral"), (r"\b(copilot|azure)\b", "copilot"),
]


def detect_target(text):
    low = text.lower()
    for pattern, tid in DETECT:
        if re.search(pattern, low):
            return tid
    return None


# --------------------------------------------------------------------------- knowledge base
def vendor_of(name):
    n = name.lower()
    for v in ("anthropic", "openai", "google", "meta", "microsoft", "mistral"):
        if n.startswith(v):
            return v
    return "general"


def is_combined(chunk):
    return chunk["file"].startswith("combined-guide")


TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-]+")
STOP = set("""a an the and or of to in on for with is are be by as at it this that from you your can
should will not use using when what how which into more than about their they them its if then
we our was were has have had do does also may but so such these those there here all any each""".split())


def tokenize(text):
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOP and len(t) > 1]


def clean(text):
    text = re.sub(r"^> For the complete documentation index.*$", "", text, flags=re.M)
    text = re.sub(r"^> This recipe is archived.*$", "", text, flags=re.M)
    text = re.sub(r"(?:\. ){4,}\.?\s*\d*", " ", text)  # table-of-contents dot leaders
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_long(body, limit=1600):
    """Split text into pieces under `limit` characters, on paragraph boundaries."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    out, cur = [], ""
    for p in paras:
        if len(p) > limit:  # very long paragraph: wrap on sentences
            for s in re.split(r"(?<=[.!?])\s+", p):
                if len(cur) + len(s) > limit and cur:
                    out.append(cur)
                    cur = ""
                cur += (" " if cur else "") + s
            continue
        if len(cur) + len(p) > limit and cur:
            out.append(cur)
            cur = ""
        cur += ("\n\n" if cur else "") + p
    if cur:
        out.append(cur)
    return out


def guide_files():
    """The bundled combined guide plus every .md guide the person has downloaded."""
    files = [REFERENCES_DIR / "combined-guide.md"]
    if GUIDES_DIR.is_dir():
        files += sorted(GUIDES_DIR.glob("*.md"))
    return [f for f in files if f.is_file()]


def load_chunks():
    chunks = []
    for path in guide_files():
        raw = path.read_text(encoding="utf-8", errors="ignore")
        url, title = "", path.stem
        fm = re.match(r"^---\n(.*?)\n---\n", raw, re.S)
        if fm:
            meta = fm.group(1)
            m = re.search(r"^(?:url|canonicalUrl|source_url):\s*(.+)$", meta, re.M)
            url = m.group(1).strip() if m else ""
            m = re.search(r"^title:\s*(.+)$", meta, re.M)
            title = m.group(1).strip() if m else title
            raw = raw[fm.end():]
        raw = clean(raw)
        vendor = vendor_of(path.name)
        parts = re.split(r"(?m)^(#{1,4} .+)$", raw)
        sections = []
        if parts[0].strip():
            sections.append(("", parts[0]))
        for i in range(1, len(parts), 2):
            heading = re.sub(r"\s*\{%.*?%\}", "", parts[i].lstrip("#")).strip()
            sections.append((heading, parts[i + 1] if i + 1 < len(parts) else ""))
        for heading, body in sections:
            body = body.strip()
            if len(body) < 80:
                continue
            for piece in split_long(body):
                label = heading or piece.strip().split("\n")[0][:70]
                chunks.append({
                    "id": len(chunks), "file": path.name, "source": title, "heading": label,
                    "vendor": vendor, "url": url, "text": piece,
                })
    return chunks


class BM25:
    def __init__(self, docs, k1=1.4, b=0.75):
        self.k1, self.b = k1, b
        self.tfs = [Counter(d) for d in docs]
        self.lens = [len(d) for d in docs]
        self.avg = sum(self.lens) / max(1, len(docs))
        df = Counter()
        for tf in self.tfs:
            df.update(tf.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query):
        q = set(query)
        res = []
        for tf, ln in zip(self.tfs, self.lens):
            s = 0.0
            for t in q:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            res.append(s)
        return res


def normalize(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


class Retriever:
    """BM25 search over the guides; hybrid with embeddings when a local embedding model exists."""

    CORE_QUERY = ("clear direct specific instructions context examples few-shot structure delimiters tags "
                  "format output role persona tone constraints length best practices guidance")
    AGENTIC = re.compile(r"tool call|tool use|agentic|subagent|harness|multiagent|multiapp|terminal|frontend|front-end|codebase|repository|apply_patch|function call|stop_reason|refusal|thinking block|budget_tokens|prefill|reasoning_extraction|top-k|top-p|injection", re.I)
    TECH_QUERY = re.compile(r"\b(agent|agents|agentic|tool use|tool calls?|function calls?|code|coding|api|automat\w*|script|frontend|website|bug|repo|codebase)\b", re.I)

    def __init__(self):
        self.chunks = load_chunks()
        self.files = sorted({c["file"] for c in self.chunks})
        self.bm25 = BM25([tokenize(c["heading"] + " " + c["heading"] + " " + c["text"]) for c in self.chunks])
        self.vectors = None
        self.embed_model = None
        self.embed_status = "keyword (BM25) search"

    def enable_embeddings(self, runtime, model):
        """Embed every chunk once (cached on disk), then use hybrid search."""
        try:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha1("".join(c["text"] for c in self.chunks).encode()).hexdigest()[:12]
            cache = CACHE_DIR / f"emb-{re.sub(r'[^a-zA-Z0-9]+', '_', model)}-{digest}.json"
            if cache.exists():
                vectors = json.loads(cache.read_text())
            else:
                self.embed_status = f"building embeddings with {model}..."
                vectors = []
                texts = [f"{c['source']} / {c['heading']}\n{c['text']}" for c in self.chunks]
                for i in range(0, len(texts), 32):
                    vectors.extend(embed_texts(runtime, model, texts[i:i + 32]))
                cache.write_text(json.dumps(vectors))
            self.vectors = [normalize(v) for v in vectors]
            self.embed_model = (runtime, model)
            self.embed_status = f"hybrid search (BM25 + {model} embeddings)"
        except Exception as e:  # keep working with keywords
            self.embed_status = f"keyword (BM25) search; embeddings failed: {e}"

    def _rank(self, tokens, target, qtext=None, vendor_only=False, tech=True):
        t = TARGET_BY_ID.get(target, TARGET_BY_ID["general"])
        lex = self.bm25.scores(tokens)
        top = max(lex, default=0) or 1.0
        scores = [s / top for s in lex]
        if self.vectors and qtext:
            try:
                qv = normalize(embed_texts(*self.embed_model, [qtext])[0])
                scores = [0.45 * s + 0.55 * max(0.0, dot(qv, v)) for s, v in zip(scores, self.vectors)]
            except Exception:
                pass
        ranked = []
        for c, s in zip(self.chunks, scores):
            if vendor_only and t["vendor"] != "general" and c["vendor"] not in (t["vendor"], "general"):
                continue
            if is_combined(c) and any(c["heading"].startswith(n) for v, n in VENDOR_NAMES.items() if v != t["vendor"]):
                continue  # another vendor's notes in the combined guide
            if t["vendor"] == "general":
                boost = 1.3 if c["vendor"] == "general" else 1.0
            elif c["vendor"] == t["vendor"]:
                boost = 2.4 if t["hint"] and t["hint"] in c["file"].lower() else 1.8
            elif c["vendor"] == "general":
                boost = 1.2
            else:
                boost = 0.45
            if not tech and self.AGENTIC.search(c["heading"] + " " + c["text"]):
                continue  # agent/API advice distracts on a non-technical request
            ranked.append((s * boost, c))
        ranked.sort(key=lambda x: -x[0])
        return ranked

    def search(self, query, target, k_core=4, k_topic=3):
        """Mix general prompting guidance for the target with passages relevant to the task itself."""
        t = TARGET_BY_ID.get(target, TARGET_BY_ID["general"])
        picked, per_file, seen = [], Counter(), set()
        cap = 3 if len(self.files) > 3 else 7  # with only the bundled guide, draw more from it

        def add(c, score=None):
            picked.append(dict(c, score=score))
            seen.add(c["id"])
            per_file[c["file"]] += 1

        # Lead with the combined guide's notes for the target vendor, then its anatomy summary.
        if t["vendor"] in VENDOR_NAMES:
            for c in self.chunks:
                if is_combined(c) and c["heading"].startswith(VENDOR_NAMES[t["vendor"]]):
                    add(c)
                    break
        for c in self.chunks:
            if is_combined(c) and "Anatomy of a good prompt" in c["heading"] and c["id"] not in seen:
                add(c)
                break

        def take(ranked, n, floor=0.0):
            got = 0
            for score, c in ranked:
                if got >= n:
                    break
                if score <= floor or c["id"] in seen or per_file[c["file"]] >= cap:
                    continue
                add(c, round(score, 3))
                got += 1

        tech = bool(self.TECH_QUERY.search(query))
        take(self._rank(tokenize(self.CORE_QUERY), target, vendor_only=True, tech=tech), k_core)
        take(self._rank(tokenize(query), target, qtext=query, tech=tech), k_topic, floor=0.4)
        return picked


# --------------------------------------------------------------------------- prompt building
SYSTEM_PROMPT = """You are a prompt engineer. Your job is to REWRITE a user's rough prompt into an optimized prompt for one specific AI model. You never carry out the task in the rough prompt yourself; you only write the improved prompt that the user will paste into the target model.

How to rewrite:
- Keep the user's intent, facts and constraints. Do not invent facts, names, numbers or data. Where an important detail is missing, insert a clearly marked placeholder such as [AUDIENCE] or [PASTE DOCUMENT HERE].
- Apply the guidance from the excerpts of the official prompting guides that you are given, favouring the advice written for the target model. Follow that model's conventions (for example, structure, delimiters or tags, role, examples, output format, reasoning instructions) only where the excerpts support them.
- Be specific about the goal, the context, the audience, the steps or constraints, and the exact output format and length.
- Keep it proportionate: a simple request gets a short, clear prompt, not a wall of text.
- The excerpts cover many situations (agents, coding, tool use, long documents). Use only the advice that fits THIS request and ignore the rest. Never copy sentences from the excerpts into the prompt; apply the idea in your own words.
- Write the optimized prompt in the second person, addressed to the target model.
- Any context section may contain ONLY facts the user gave. For details you do not know (product features, audience specifics, data), write placeholders like [KEY FEATURES] instead of guessing.
- Do not make up examples, statistics, results or claims. If an example output would help, add a placeholder such as [EXAMPLE OF A GOOD OUTPUT] instead of writing one.

A short example of the kind of transformation wanted (different task, for illustration only; do not reuse its content):
Rough prompt: "summarize this report for my boss"
Optimized prompt:
You are an analyst preparing a briefing for a busy executive.

Summarize the report below for [BOSS'S ROLE], who needs to decide [DECISION] and has two minutes to read.

Instructions:
1. Open with the single most important finding in one sentence.
2. Then give 3 to 5 bullets covering the key results, risks and any numbers that matter for the decision.
3. End with one recommended next step.
Use plain language and no jargon. Keep it under 200 words. Do not add information that is not in the report.

Report:
[PASTE REPORT HERE]

Answer in exactly this format and nothing else:

### Optimized prompt
<the full optimized prompt, ready to paste>

### What changed
- <3 to 6 short bullets, each naming one change you actually made in the prompt above and why, citing the excerpt number like [2]>
"""


def excerpt_text(text):
    """Drop sample prompt snippets: smaller models tend to paste them verbatim."""
    text = re.sub(r"```.*?```", "[sample prompt omitted]", text, flags=re.S)
    text = re.sub(r"\(\s*\"[^\"]{15,}\"\s*\)", "", text)
    text = re.sub(r"</?(Tip|Note|Warning)>", "", text)
    return text.strip()


def format_excerpts(excerpts):
    blocks = []
    for i, c in enumerate(excerpts, 1):
        where = c["source"] + (f" > {c['heading']}" if c["heading"] else "")
        blocks.append(f"<excerpt n=\"{i}\" source=\"{where}\">\n{excerpt_text(c['text'])}\n</excerpt>")
    return "\n\n".join(blocks)


def build_user_message(idea, target, excerpts, extra=""):
    t = TARGET_BY_ID.get(target, TARGET_BY_ID["general"])
    msg = (f"Target model: {t['label']}\n"
           f"House style for this model: {STYLE[t['vendor']]}\n\n"
           f"Excerpts from the official prompting guides:\n\n{format_excerpts(excerpts)}\n\n")
    if extra.strip():
        msg += f"Extra preferences from the user about the rewrite:\n{extra.strip()}\n\n"
    msg += (f"Here is the rough prompt to rewrite (do not answer it):\n<rough_prompt>\n{idea.strip()}\n</rough_prompt>\n\n"
            f"Write the optimized prompt for {t['label']} now, in the required format. "
            f"Remember the house style: {STYLE[t['vendor']]}")
    return msg


# --------------------------------------------------------------------------- backends
class BackendError(RuntimeError):
    pass


def http_json(url, payload=None, headers=None, timeout=10):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def open_stream(url, payload, headers):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    try:
        return urllib.request.urlopen(req, timeout=900)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")[:600]
        raise BackendError(f"HTTP {e.code} from {url}: {body}") from None
    except urllib.error.URLError as e:
        raise BackendError(f"Could not reach {url}: {e.reason}") from None


def sse_data(resp):
    """Yield the JSON payload of each `data:` line of a server-sent-events stream."""
    for line in resp:
        line = line.decode("utf-8", errors="ignore").strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            return
        if data:
            yield json.loads(data)


def is_embedding_model(name, caps=None):
    return "embedding" in (caps or []) or bool(re.search(r"embed|bge|minilm|e5-|gte-|nomic", name.lower()))


# --- Anthropic (Claude API) ---------------------------------------------------
ANTHROPIC_URL = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
ANTHROPIC_DEFAULT_MODEL = "claude-opus-5-5"
# Models that accept server-side refusal fallbacks (fallbacks: "default").
FALLBACK_MODELS = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5", "claude-fable-5-1", "claude-fable-5-2"}


def anthropic_auth_headers():
    if os.environ.get("ANTHROPIC_API_KEY"):
        return {"x-api-key": os.environ["ANTHROPIC_API_KEY"]}
    if os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return {"Authorization": "Bearer " + os.environ["ANTHROPIC_AUTH_TOKEN"]}
    return None


def stream_anthropic(model, system, user):
    auth = anthropic_auth_headers()
    if not auth:
        raise BackendError("Set ANTHROPIC_API_KEY to use the Claude API backend.")
    model = model or os.environ.get("PO_ANTHROPIC_MODEL") or ANTHROPIC_DEFAULT_MODEL
    headers = {**auth, "anthropic-version": "2026-10-21"}
    payload = {"model": model, "max_tokens": 32000, "stream": True, "system": system,
               "messages": [{"role": "user", "content": user}]}
    if model in FALLBACK_MODELS and os.environ.get("PO_ANTHROPIC_FALLBACKS", "1") != "0":
        headers["anthropic-beta"] = "server-side-fallback-2026-07-01"
        payload["fallbacks"] = "default"
    with open_stream(ANTHROPIC_URL + "/v1/messages", payload, headers) as r:
        for ev in sse_data(r):
            kind = ev.get("type")
            if kind == "content_block_delta" and ev["delta"].get("type") == "text_delta":
                yield ev["delta"]["text"]
            elif kind == "message_delta" and ev.get("delta", {}).get("stop_reason") == "refusal":
                raise BackendError("Claude declined this request (stop_reason: refusal).")
            elif kind == "error":
                raise BackendError(f"Claude API error: {ev.get('error')}")


# --- Claude Code CLI (the person's Claude subscription) -----------------------
def stream_claude_cli(model, system, user):
    exe = shutil.which("claude")
    if not exe:
        raise BackendError("The `claude` command (Claude Code) is not installed or not on PATH.")
    model = model if model and model != "default" else os.environ.get("PO_CLAUDE_CLI_MODEL")
    with tempfile.TemporaryDirectory() as tmp:
        sp = Path(tmp) / "system.txt"
        sp.write_text(system, encoding="utf-8")
        cmd = [exe, "-p", "--system-prompt-file", str(sp), "--tools", "", "--disallowedTools", "mcp__*",
               "--max-turns", "1", "--no-session-persistence", "--output-format", "text"]
        if model:
            cmd += ["--model", model]
        proc = subprocess.Popen(cmd, cwd=tmp, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        proc.stdin.write(user)
        proc.stdin.close()
        while True:
            piece = proc.stdout.read(64)
            if not piece:
                break
            yield piece
        if proc.wait() != 0:
            raise BackendError("claude CLI failed: " + proc.stderr.read().strip()[:600])


# --- OpenAI-compatible (OpenAI, OpenRouter, Groq, Together, vLLM, ...) --------
OPENAI_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
OPENAI_DEFAULT_MODEL = "gpt-5"


def stream_openai_compatible(base_url, api_key, model, system, user, temperature=None):
    headers = {"Authorization": "Bearer " + api_key} if api_key else {}
    payload = {"model": model, "stream": True,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if temperature is not None:
        payload["temperature"] = temperature
    with open_stream(base_url + "/chat/completions", payload, headers) as r:
        for ev in sse_data(r):
            if ev.get("error"):
                raise BackendError(str(ev["error"]))
            choices = ev.get("choices") or []
            delta = (choices[0].get("delta") or {}).get("content") if choices else None
            if delta:
                yield delta


def stream_openai(model, system, user):
    key = os.environ.get("OPENAI_API_KEY")
    if not key and OPENAI_URL.startswith("https://api.openai.com"):
        raise BackendError("Set OPENAI_API_KEY (and OPENAI_BASE_URL for other OpenAI-compatible services).")
    model = model or os.environ.get("PO_OPENAI_MODEL") or OPENAI_DEFAULT_MODEL
    yield from stream_openai_compatible(OPENAI_URL, key, model, system, user)


# --- Local: Ollama and LM Studio ----------------------------------------------
def stream_ollama(model, system, user):
    payload = {"model": model, "stream": True,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
               "options": {"temperature": 0.3, "num_ctx": NUM_CTX}}
    with open_stream(OLLAMA_URL + "/api/chat", payload, {}) as r:
        for line in r:
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("error"):
                raise BackendError(obj["error"])
            piece = (obj.get("message") or {}).get("content", "")
            if piece:
                yield piece
            if obj.get("done"):
                return


def stream_lmstudio(model, system, user):
    yield from stream_openai_compatible(LMSTUDIO_URL + "/v1", None, model, system, user, temperature=0.3)


def embed_texts(runtime, model, texts):
    if runtime == "ollama":
        return http_json(OLLAMA_URL + "/api/embed", {"model": model, "input": texts}, timeout=600)["embeddings"]
    res = http_json(LMSTUDIO_URL + "/v1/embeddings", {"model": model, "input": texts}, timeout=600)
    return [d["embedding"] for d in res["data"]]


def local_models():
    """Chat and embedding models served by Ollama and LM Studio, if they are running."""
    chat, embed = [], []
    try:
        for m in http_json(OLLAMA_URL + "/api/tags", timeout=2).get("models", []):
            entry = {"backend": "ollama", "model": m["name"], "label": m["name"] + " (Ollama)"}
            (embed if is_embedding_model(m["name"], m.get("capabilities")) else chat).append(entry)
    except Exception:
        pass
    try:
        for m in http_json(LMSTUDIO_URL + "/v1/models", timeout=2).get("data", []):
            entry = {"backend": "lmstudio", "model": m["id"], "label": m["id"] + " (LM Studio)"}
            (embed if is_embedding_model(m["id"]) else chat).append(entry)
    except Exception:
        pass
    return chat, embed


STREAMERS = {"anthropic": stream_anthropic, "claude-cli": stream_claude_cli, "openai": stream_openai,
             "ollama": stream_ollama, "lmstudio": stream_lmstudio}
BACKENDS = list(STREAMERS)


def available_backends():
    """Every backend/model pair that is configured right now, best first, plus embedding models."""
    out = []
    if anthropic_auth_headers():
        m = os.environ.get("PO_ANTHROPIC_MODEL") or ANTHROPIC_DEFAULT_MODEL
        out.append({"backend": "anthropic", "model": m, "label": f"{m} (Claude API)"})
    if shutil.which("claude"):
        m = os.environ.get("PO_CLAUDE_CLI_MODEL") or "default"
        out.append({"backend": "claude-cli", "model": m, "label": "Claude via Claude Code subscription"
                    + ("" if m == "default" else f" ({m})")})
    if os.environ.get("OPENAI_API_KEY") or os.environ.get("OPENAI_BASE_URL"):
        m = os.environ.get("PO_OPENAI_MODEL") or OPENAI_DEFAULT_MODEL
        host = re.sub(r"^https?://([^/]+).*", r"\1", OPENAI_URL)
        out.append({"backend": "openai", "model": m, "label": f"{m} ({host})"})
    chat, embed = local_models()
    out += chat
    choice = os.environ.get("PO_BACKEND", "auto")
    if choice != "auto":
        out = [b for b in out if b["backend"] == choice] or out
    return out, embed


def resolve(backend=None, model=None):
    """Pick a backend and model from arguments, PO_BACKEND, or what is available."""
    backend = backend or os.environ.get("PO_BACKEND", "auto")
    if backend != "auto":
        if backend not in STREAMERS:
            raise BackendError(f"Unknown backend '{backend}'. Choose one of: {', '.join(BACKENDS)}")
        if not model and backend in ("ollama", "lmstudio"):
            chat, _ = local_models()
            match = [c for c in chat if c["backend"] == backend]
            if not match:
                raise BackendError(f"No chat model found in {backend}. Is it running, with a model pulled?")
            model = match[0]["model"]
        return backend, model
    options, _ = available_backends()
    if not options:
        raise BackendError(
            "No model backend found. Set ANTHROPIC_API_KEY or OPENAI_API_KEY, install Claude Code "
            "(the `claude` command), or start Ollama / LM Studio with a chat model. "
            "Inside Claude, use --brief instead and let Claude write the prompt.")
    best = options[0]
    return best["backend"], model or (None if best["model"] == "default" else best["model"])


def stream_chat(backend, model, system, user):
    yield from STREAMERS[backend](model, system, user)


_retriever = None
_lock = threading.Lock()


def get_retriever():
    global _retriever
    with _lock:
        if _retriever is None:
            _retriever = Retriever()
        return _retriever
