#!/bin/bash
# GOOSE Setup Script Wrapper (Unix/macOS/Linux)

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Run the Python setup script
python3 "$SCRIPT_DIR/setup.py" "$@"

