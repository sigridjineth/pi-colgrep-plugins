# pi-colgrep-plugins Makefile
# Semantic code search extension for pi coding agent

.PHONY: all build clean install uninstall init test help check deps

# Configuration
PI_EXTENSIONS_DIR := $(HOME)/.pi/agent/extensions
PI_SKILLS_DIR := $(HOME)/.pi/agent/skills
LOCAL_BIN := $(HOME)/.local/bin

# Default target
all: build

#───────────────────────────────────────────────────────────────────────────────
# Help
#───────────────────────────────────────────────────────────────────────────────
help:
	@echo "pi-colgrep-plugins"
	@echo "══════════════════════════════════════════════════════════════════"
	@echo ""
	@echo "Build & Install:"
	@echo "  make deps      Install npm dependencies"
	@echo "  make build     Build TypeScript extension"
	@echo "  make install   Install extension + skills to ~/.pi/agent/"
	@echo "  make uninstall Remove extension + skills from ~/.pi/agent/"
	@echo "  make clean     Remove build artifacts"
	@echo ""
	@echo "Indexing:"
	@echo "  make init      Build colgrep index for current directory"
	@echo "  make init PATH=/path/to/repo"
	@echo "               Build index for specific path"
	@echo ""
	@echo "Testing:"
	@echo "  make test      Run semantic search test on this repo"
	@echo "  make check     Verify colgrep CLI is installed"
	@echo ""
	@echo "All-in-one:"
	@echo "  make all       Build only (default)"
	@echo "  make setup     deps + build + install + init"
	@echo ""

#───────────────────────────────────────────────────────────────────────────────
# Dependencies
#───────────────────────────────────────────────────────────────────────────────
deps:
	@echo "📦 Installing npm dependencies..."
	npm install

#───────────────────────────────────────────────────────────────────────────────
# Build
#───────────────────────────────────────────────────────────────────────────────
build: node_modules
	@echo "🔨 Building TypeScript extension..."
	npm run build
	@echo "✅ Build complete: dist/extensions/colgrep.js"

node_modules:
	@$(MAKE) deps

#───────────────────────────────────────────────────────────────────────────────
# Clean
#───────────────────────────────────────────────────────────────────────────────
clean:
	@echo "🧹 Cleaning build artifacts..."
	rm -rf dist
	@echo "✅ Clean complete"

#───────────────────────────────────────────────────────────────────────────────
# Install
#───────────────────────────────────────────────────────────────────────────────
install: build
	@echo "📥 Installing extension to $(PI_EXTENSIONS_DIR)..."
	@mkdir -p $(PI_EXTENSIONS_DIR)
	@mkdir -p $(PI_SKILLS_DIR)
	cp dist/extensions/colgrep.js $(PI_EXTENSIONS_DIR)/
	@if [ -f dist/extensions/colgrep.js.map ]; then \
		cp dist/extensions/colgrep.js.map $(PI_EXTENSIONS_DIR)/; \
	fi
	@echo "📥 Installing skills to $(PI_SKILLS_DIR)..."
	cp -r skills/colgrep-usage $(PI_SKILLS_DIR)/ 2>/dev/null || true
	cp -r skills/colgrep-semantic-search $(PI_SKILLS_DIR)/ 2>/dev/null || true
	@echo ""
	@echo "✅ Installation complete!"
	@echo "   Extension: $(PI_EXTENSIONS_DIR)/colgrep.js"
	@echo "   Skills:    $(PI_SKILLS_DIR)/colgrep-*"
	@echo ""
	@echo "💡 Restart pi to load the extension."

#───────────────────────────────────────────────────────────────────────────────
# Uninstall
#───────────────────────────────────────────────────────────────────────────────
uninstall:
	@echo "🗑️  Removing extension and skills..."
	rm -f $(PI_EXTENSIONS_DIR)/colgrep.js
	rm -f $(PI_EXTENSIONS_DIR)/colgrep.js.map
	rm -f $(PI_EXTENSIONS_DIR)/colgrep.d.ts
	rm -rf $(PI_SKILLS_DIR)/colgrep-usage
	rm -rf $(PI_SKILLS_DIR)/colgrep-semantic-search
	@echo "✅ Uninstall complete"

#───────────────────────────────────────────────────────────────────────────────
# Check colgrep CLI
#───────────────────────────────────────────────────────────────────────────────
check:
	@echo "🔍 Checking colgrep CLI..."
	@if command -v colgrep >/dev/null 2>&1; then \
		echo "✅ colgrep found: $$(command -v colgrep)"; \
		colgrep --version; \
	else \
		echo "❌ colgrep not found!"; \
		echo ""; \
		echo "Install colgrep CLI:"; \
		echo "  brew install lightonai/tap/colgrep"; \
		echo "  # or"; \
		echo "  curl --proto '=https' --tlsv1.2 -LsSf https://github.com/lightonai/next-plaid/releases/latest/download/colgrep-installer.sh | sh"; \
		exit 1; \
	fi

#───────────────────────────────────────────────────────────────────────────────
# Init (build index)
#───────────────────────────────────────────────────────────────────────────────
# Usage:
#   make init              # Index current directory
#   make init PATH=/path   # Index specific path

PATH_TO_INDEX ?= .

init: check
	@echo "🔍 Building colgrep index for: $(PATH_TO_INDEX)"
	@echo "   This may take a while for large repositories..."
	colgrep init -y $(PATH_TO_INDEX)
	@echo ""
	@echo "✅ Index ready! Run 'colgrep "your query"' to search."

#───────────────────────────────────────────────────────────────────────────────
# Test
#───────────────────────────────────────────────────────────────────────────────
test: check
	@echo "🧪 Testing semantic search on this repo..."
	@echo ""
	@echo "Query: 'semantic search tool registration'"
	@echo "────────────────────────────────────────────"
	colgrep "semantic search tool registration" extensions/
	@echo ""
	@echo "✅ Test complete"

#───────────────────────────────────────────────────────────────────────────────
# Setup (all-in-one)
#───────────────────────────────────────────────────────────────────────────────
setup: deps build install init
	@echo ""
	@echo "🎉 Setup complete!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Restart pi to load the extension"
	@echo "  2. Use 'colgrep "query"' for CLI search"
	@echo "  3. In pi, the model can use semantic_search tool"
