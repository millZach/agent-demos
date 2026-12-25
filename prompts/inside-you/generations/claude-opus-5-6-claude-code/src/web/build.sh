#!/bin/bash
# Bundles the page into dist/ (run on the cluster in /root/work/insideyou/web)
set -e; cd "$(dirname "$0")"; mkdir -p dist
node_modules/.bin/esbuild src/main.js --bundle --minify --format=esm --target=es2022 --outfile=dist/main.js --log-level=warning
cp index.html speed.html dist/; ls -la dist | tail -3
