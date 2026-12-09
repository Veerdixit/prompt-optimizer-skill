#!/usr/bin/env python3
"""Optimize a rough prompt for a target AI model from the command line.

  optimize.py --brief --target gpt-5 "write a cold email for my bakery"
      Print the guidance (house style + guide passages) for Claude or another agent
      to do the rewrite itself. Needs no model and no key.

  optimize.py --target gemini "summarize this report for my boss"
      Do the rewrite with a model backend (see --list-backends).

  echo "long prompt..." | optimize.py --target claude -     (read the prompt from stdin)
"""
import argparse
import json
import sys

import po_core as po


def main():
    ap = argparse.ArgumentParser(description="Rewrite a rough prompt for a specific AI model.")
    ap.add_argument("prompt", nargs="?", help="the rough prompt, or - to read it from stdin")
    ap.add_argument("-t", "--target", help="target model id (see --list-targets); detected from the text if omitted")
    ap.add_argument("-x", "--extra", default="", help="extra preferences, e.g. 'make it concise'")
    ap.add_argument("--brief", action="store_true", help="print guidance for an agent to rewrite with; call no model")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("-b", "--backend", choices=["auto"] + po.BACKENDS, help="model backend (default: PO_BACKEND or auto)")
    ap.add_argument("-m", "--model", help="model name for the backend")
    ap.add_argument("--detect", action="store_true", help="only print the target detected in the prompt")
    ap.add_argument("--list-targets", action="store_true")
    ap.add_argument("--list-backends", action="store_true")
    a = ap.parse_args()

    if a.list_targets:
        for t in po.TARGETS:
            print(f"{t['id']:20} {t['label']}")
        return 0
    if a.list_backends:
        options, embed = po.available_backends()
        print("Available now (first one is used on auto):" if options else "No backend configured.")
        for o in options:
            print(f"  {o['backend']:11} {o['label']}")
        if embed:
            print("Embedding model for hybrid search: " + embed[0]["model"])
        r = po.get_retriever()
        print(f"Guides: {len(r.files)} files, {len(r.chunks)} passages ({po.GUIDES_DIR})")
        return 0

    idea = sys.stdin.read() if a.prompt in (None, "-") else a.prompt
    idea = (idea or "").strip()
    if not idea:
        ap.error("give a rough prompt (or - and pipe it on stdin)")

    detected = po.detect_target(idea)
    if a.detect:
        print(detected or "none")
        return 0
    target = a.target or detected
    if not target:
        print("Which AI tool is this prompt for? Pass --target, one of:\n  "
              + ", ".join(t["id"] for t in po.TARGETS), file=sys.stderr)
        return 2
    if target not in po.TARGET_BY_ID:
        print(f"Unknown target '{target}'. Use --list-targets.", file=sys.stderr)
        return 2
    t = po.TARGET_BY_ID[target]
    excerpts = po.get_retriever().search(idea, target)

    if a.brief:
        if a.json:
            print(json.dumps({"target": t, "house_style": po.STYLE[t["vendor"]], "excerpts": [
                {k: c[k] for k in ("source", "heading", "url", "text")} for c in excerpts]}, indent=2))
            return 0
        print(f"# Brief for rewriting a prompt for {t['label']}\n")
        print(f"## House style\n{po.STYLE[t['vendor']]}\n")
        print("## Guide passages (cite as [n])\n")
        print(po.format_excerpts(excerpts))
        print("\n## Rules\nFollow references/rewrite-method.md: rewrite, never answer; keep intent and facts; "
              "invent nothing; [PLACEHOLDERS] for missing details; only advice that fits; proportionate; "
              "output '### Optimized prompt' then '### What changed' with [n] citations.")
        if a.extra.strip():
            print(f"\n## Extra preferences from the person\n{a.extra.strip()}")
        return 0

    try:
        backend, model = po.resolve(a.backend, a.model)
        print(f"[{t['label']} · {backend}{' · ' + model if model else ''} · {len(excerpts)} guide passages]\n",
              file=sys.stderr)
        user = po.build_user_message(idea, target, excerpts, a.extra)
        out = []
        for piece in po.stream_chat(backend, model, po.SYSTEM_PROMPT, user):
            out.append(piece)
            if not a.json:
                sys.stdout.write(piece)
                sys.stdout.flush()
        if a.json:
            print(json.dumps({"target": target, "backend": backend, "model": model, "output": "".join(out),
                              "sources": [{k: c[k] for k in ("source", "heading", "url")} for c in excerpts]}, indent=2))
        else:
            print()
    except po.BackendError as e:
        print(f"\nError: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
