#!/bin/bash
if ! command -v python3 >/dev/null 2>&1; then
    echo "[SETUP ERROR] Python 3 is required but was not found on PATH." >&2
    exit 2
fi
tester_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || exit 2
if [ ! -r "$tester_dir/tester.py" ]; then
    echo "[SETUP ERROR] tester.py is missing or unreadable. Keep the tester files together." >&2
    exit 2
fi
exec python3 "$tester_dir/tester.py" --interactive "$@"
