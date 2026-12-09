#!/bin/sh
# Start the Prompt Optimizer web app and open it in the browser.
cd "$(dirname "$0")/skills/prompt-optimizer/scripts" || exit 1
PORT="${PORT:-8765}"
if command -v ollama >/dev/null 2>&1 && ! curl -s -o /dev/null http://127.0.0.1:11434/api/tags; then
  (ollama serve >/dev/null 2>&1 &) ; sleep 2
fi
( sleep 1.5; open "http://127.0.0.1:$PORT" 2>/dev/null || xdg-open "http://127.0.0.1:$PORT" 2>/dev/null ) &
PORT="$PORT" exec python3 server.py
