#!/usr/bin/env bash
# Checks an installed RipeLine without a disc, a drive or MakeMKV.
set -euo pipefail

fail() { echo "FAIL: $*" >&2; exit 1; }

grep -q '^ripeline [0-9]' <<< "$(ripeline --version)" || fail "no version"
grep -q 'ripeline doctor' <<< "$(ripeline help)" || fail "no help"

# Not everything is connected here, so doctor may say FIX. It must still find an encoder.
report="$(ripeline doctor || true)"
echo "$report"
grep -qE 'Converting with (x265|qsv|nvenc)' <<< "$report" || fail "no encoder"

for tool in "HandBrakeCLI --version" "ffprobe -version" "ffmpeg -version" "curl --version" "eject --version" "column --version" \
            "fuser --version" "inotifywait --help" "gio version" "rsync --version"; do
  out="$(snap run --shell ripeline -c "
    export PATH=\$SNAP/usr/bin:\$SNAP/bin:\$PATH LD_LIBRARY_PATH=\$SNAP/lib/engine:\$SNAP/usr/lib/x86_64-linux-gnu
    $tool" 2>&1 || true)"
  if grep -qiE 'command not found|: not found|cannot open shared' <<< "$out"; then echo "$out"; fail "$tool does not start"; fi
done

# GNOME finds the icon of a snap's window only through a menu entry named after the app
[ -f /snap/ripeline/current/meta/gui/gui.desktop ] || fail "the menu entry must be called gui.desktop"

# The window must stay open; 124 means it was still running when time was up.
if command -v xvfb-run > /dev/null; then
  code=0
  out="$(timeout 20 xvfb-run -a ripeline.gui 2>&1)" || code=$?
  [ "$code" = 124 ] || { echo "$out"; fail "the window closed by itself ($code)"; }
  if grep -q Traceback <<< "$out"; then echo "$out"; fail "the window has an error"; fi
fi

ripeline set quality 22
grep -qE 'quality +22' <<< "$(ripeline set)" || fail "settings are not saved"
ripeline set quality 20
ripeline start
grep -q 'watching the drive' <<< "$(ripeline)" || fail "the watcher is not running"
ripeline stop
grep -q 'not running' <<< "$(ripeline)" || fail "the watcher did not stop"
echo "Smoke test passed"
