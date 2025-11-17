#!/bin/bash
# GOOSE Setup Script Wrapper (Unix/macOS/Linux)

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Use python3 if available, otherwise python
if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
else
    echo "Error: Python not found. Please install Python 3.10 or earlier."
    exit 1
fi

# Run the Python setup script
"$PYTHON_CMD" "$SCRIPT_DIR/setup.py" "$@"

