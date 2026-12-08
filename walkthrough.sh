#!/bin/bash
exec python3 "$(dirname "$0")/tester.py" --interactive "$@"
