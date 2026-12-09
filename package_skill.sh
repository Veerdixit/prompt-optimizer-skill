#!/bin/sh
# Build dist/prompt-optimizer.zip for uploading to claude.ai (Customize > Skills).
cd "$(dirname "$0")" || exit 1
mkdir -p dist
rm -f dist/prompt-optimizer.zip
(cd skills && zip -rq ../dist/prompt-optimizer.zip prompt-optimizer -x '*__pycache__*' '*.pyc' '*.DS_Store')
echo "Built dist/prompt-optimizer.zip"
