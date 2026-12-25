#!/bin/sh
# Moonveil Bunny: stops the bot cleanly
cd "$(dirname "$0")" || exit 1
exec node tools/run.js --stop
