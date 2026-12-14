#!/bin/bash
# Build script using Node.js v24 from NVM

set -e

echo "=== Market Wizard Phase 2 Build Script ==="

# Run TypeScript build directly with node (no bash needed)
SCRIPT_DIR="$(dirname "$0")"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"
npm run build:actual
