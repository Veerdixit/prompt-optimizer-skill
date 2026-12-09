#!/usr/bin/env python3
"""Download the official prompting guides into ~/.prompt-optimizer/guides (or PO_GUIDES_DIR).

The repository bundles only its own synthesis (references/combined-guide.md). The vendors'
full guides are copyrighted by their publishers, so each person downloads them for their
own use with this script. With them, retrieval gets model-specific advice (for example the
separate Claude Opus 5.5 or GPT-5 pages).

  python3 fetch_guides.py            download everything that is missing
  python3 fetch_guides.py --force    download again
  python3 fetch_guides.py --list     show the sources

PDF guides are converted only if `markitdown` or `pdftotext` is installed, or the Python
package `pypdf` is importable; otherwise they are skipped with a note.
"""
import argparse
import datetime
import html
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from po_core import GUIDES_DIR  # noqa: E402

A = "https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/"
# (file name, title, url, kind). File names start with the vendor so retrieval can group them.
SOURCES = [
    ("anthropic-01-overview.md", "Prompt engineering overview", A + "overview.md", "md"),
    ("anthropic-02-best-practices.md", "Prompting best practices", A + "claude-prompting-best-practices.md", "md"),
    ("anthropic-03-fable-5.md", "Prompting Claude Fable 5", A + "prompting-claude-fable-5.md", "md"),
    ("anthropic-04-fable-5-1.md", "Prompting Claude Fable 5.1", A + "prompting-claude-fable-5-1.md", "md"),
    ("anthropic-05-fable-5-2.md", "Prompting Claude Fable 5.2", A + "prompting-claude-fable-5-2.md", "md"),
    ("anthropic-06-haiku-5-5.md", "Prompting Claude Haiku 5.5", A + "prompting-claude-haiku-5-5.md", "md"),
    ("anthropic-07-opus-4-8.md", "Prompting Claude Opus 4.8", A + "prompting-claude-opus-4-8.md", "md"),
    ("anthropic-08-opus-5.md", "Prompting Claude Opus 5", A + "prompting-claude-opus-5.md", "md"),
    ("anthropic-09-opus-5-5.md", "Prompting Claude Opus 5.5", A + "prompting-claude-opus-5-5.md", "md"),
    ("anthropic-10-sonnet-5.md", "Prompting Claude Sonnet 5", A + "prompting-claude-sonnet-5.md", "md"),
    ("anthropic-11-sonnet-5-5.md", "Prompting Claude Sonnet 5.5", A + "prompting-claude-sonnet-5-5.md", "md"),
    ("openai-prompt-engineering.md", "OpenAI prompt engineering guide",
     "https://developers.openai.com/api/docs/guides/prompt-engineering.md", "md"),
    ("openai-gpt-5-prompting-guide.md", "GPT-5 prompting guide",
     "https://developers.openai.com/cookbook/examples/gpt-5/gpt-5_prompting_guide.md", "md"),
    ("openai-building-agents.md", "A practical guide to building agents",
     "https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf", "pdf"),
    ("google-gemini-api-prompt-design.md", "Gemini API prompt design strategies",
     "https://ai.google.dev/gemini-api/docs/prompting-strategies.md", "md"),
    ("microsoft-azure-openai-prompt-engineering.md", "Azure OpenAI (Foundry) prompt engineering techniques",
     "https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/prompt-engineering?accept=text/markdown", "md"),
    ("mistral-prompting.md", "Mistral prompting guide", "https://docs.mistral.ai/inference/prompting.md", "md"),
    ("meta-llama-prompting.md", "Llama prompt engineering guide",
     "https://www.llama.com/docs/how-to-guides/prompting/", "html"),
]
UA = "prompt-optimizer-skill/1.0 (guide fetcher)"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/markdown, text/plain, */*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def html_to_text(raw):
    text = raw.decode("utf-8", errors="ignore")
    m = re.search(r"<(main|article)\b.*?</\1>", text, re.S | re.I)
    text = m.group(0) if m else text
    text = re.sub(r"<(script|style|svg|nav|footer|header)\b.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<h([1-4])[^>]*>(.*?)</h\1>", lambda m: "\n\n" + "#" * int(m.group(1)) + " " + m.group(2) + "\n\n",
                  text, flags=re.S | re.I)
    text = re.sub(r"<(p|li|br|div|pre|tr)\b[^>]*>", "\n", text, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n\s*(\n\s*)+", "\n\n", text).strip()


def pdf_to_text(raw):
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "guide.pdf"
        pdf.write_bytes(raw)
        if shutil.which("markitdown"):
            return subprocess.run(["markitdown", str(pdf)], capture_output=True, text=True, check=True).stdout
        if shutil.which("pdftotext"):
            return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
        try:
            import pypdf
        except ImportError:
            return None
        return "\n\n".join(page.extract_text() or "" for page in pypdf.PdfReader(str(pdf)).pages)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="download again even if present")
    ap.add_argument("--list", action="store_true", help="list the sources and exit")
    a = ap.parse_args()
    if a.list:
        for name, title, url, kind in SOURCES:
            print(f"{title}\n  {url}")
        return 0

    GUIDES_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Saving guides to {GUIDES_DIR}")
    ok = skipped = failed = 0
    for name, title, url, kind in SOURCES:
        dest = GUIDES_DIR / name
        if dest.exists() and not a.force:
            skipped += 1
            continue
        try:
            raw = get(url)
            if kind == "md":
                text = raw.decode("utf-8", errors="ignore")
                if text.lstrip().lower().startswith(("<!doctype", "<html")):
                    text = html_to_text(raw)
            elif kind == "html":
                text = html_to_text(raw)
            else:
                text = pdf_to_text(raw)
                if text is None:
                    print(f"  skipped  {title}: PDF; install markitdown or pdftotext (or pip install pypdf) to convert it")
                    failed += 1
                    continue
            text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.S)  # drop the page's own front matter
            stamp = datetime.date.today().isoformat()
            dest.write_text(f"---\ntitle: {title}\nurl: {url}\nfetched: {stamp}\n---\n\n{text.strip()}\n", encoding="utf-8")
            print(f"  saved    {title} ({len(text) // 1024} KB)")
            ok += 1
        except Exception as e:
            print(f"  failed   {title}: {e}")
            failed += 1
    print(f"\nDone: {ok} downloaded, {skipped} already present, {failed} not saved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
