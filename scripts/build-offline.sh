#!/bin/bash
# Offline build script for pi-mono-colgrep monorepo
# All dependencies are vendored - no network required

set -e

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

echo "==> Building colgrep CLI (offline, vendored dependencies)"
cd next-plaid
cargo build --release --offline
cd ..

echo "==> Building TypeScript extension"
npm run build

echo "==> Installing colgrep binary"
mkdir -p ~/.local/bin
cp next-plaid/target/release/colgrep ~/.local/bin/
chmod +x ~/.local/bin/colgrep

echo "==> Installing pi extension"
mkdir -p ~/.pi/agent/extensions
cp dist/extensions/colgrep.js ~/.pi/agent/extensions/

echo "==> Installing skills"
mkdir -p ~/.pi/agent/skills
cp -r skills/colgrep-semantic-search ~/.pi/agent/skills/
cp -r skills/colgrep-usage ~/.pi/agent/skills/ 2>/dev/null || true

echo ""
echo "Installation complete!"
echo "  - colgrep CLI: ~/.local/bin/colgrep"
echo "  - pi extension: ~/.pi/agent/extensions/colgrep.js"
echo "  - skills: ~/.pi/agent/skills/colgrep-*"
echo ""
echo "Make sure ~/.local/bin is in your PATH:"
echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
