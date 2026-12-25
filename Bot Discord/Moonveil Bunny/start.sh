#!/bin/sh
# Moonveil Bunny on Linux or macOS: sh start.sh  (needs Node.js 20 or newer; runtime/node.exe is for Windows only)
# Keeps running in this terminal. To keep it running after you log out, see the systemd part of the Thai guide.
cd "$(dirname "$0")" || exit 1
if ! command -v node >/dev/null 2>&1; then
  echo "Node.js was not found. Install Node.js 20 or newer (https://nodejs.org), then run: sh start.sh"
  exit 1
fi
exec node tools/run.js "$@"
