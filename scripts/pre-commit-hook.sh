#!/bin/sh
# Content quality gate — see CLAUDE.md "Content Quality Standards"
python3 scripts/content-check.py || {
  echo "content-check found errors. Fix them (see CLAUDE.md). Do not bypass with --no-verify."
  exit 1
}
