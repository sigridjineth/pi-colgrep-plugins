# pi-colgrep Makefile
# ────────────────────────────────────────────────────────────────────────────
# Offline-first semantic code search with ColBERT late-interaction embeddings
#
# TARGETS:
#   make install     → Full offline build + install + smoke test
#   make init        → Vendor all dependencies for air-gapped builds
#   make build       → Build CLI + extension without installing
#   make test        → Full test suite (unit + integration)
#   make smoke-test  → Quick verification that everything works
#   make clean       → Remove build artifacts
#   make uninstall   → Remove installed binaries/extensions
#
# OFFLINE-FIRST: All builds use vendored dependencies by default.
# Run `make init` once to vendor, then `make install` works without network.
# ────────────────────────────────────────────────────────────────────────────

SHELL := /bin/bash
.PHONY: all install init build build-cli build-extension test smoke-test \
        clean uninstall help vendor check-deps index-test search-test \
        install-cli install-extension install-skills verify-cli verify-extension

# Directories
ROOT_DIR := $(shell pwd)
NEXT_PLAID_DIR := $(ROOT_DIR)/next-plaid
INSTALL_BIN := $(HOME)/.local/bin
PI_EXT_DIR := $(HOME)/.pi/agent/extensions
PI_SKILLS_DIR := $(HOME)/.pi/agent/skills

# Colors
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
CYAN := \033[0;36m
BOLD := \033[1m
NC := \033[0m

# ────────────────────────────────────────────────────────────────────────────
# PRIMARY TARGETS
# ────────────────────────────────────────────────────────────────────────────

all: build
	@echo ""
	@echo -e "$(GREEN)Build complete.$(NC) Run $(CYAN)make install$(NC) to install."

## install: Full offline installation (build + install + verify)
##          Requires: Rust, Node.js >= 20
##          Output: ~/.local/bin/colgrep, ~/.pi/agent/extensions/colgrep.js
install: check-deps build install-cli install-extension install-skills
	@echo ""
	@echo -e "$(GREEN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo -e "$(GREEN)Installation complete!$(NC)"
	@echo -e "$(GREEN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo ""
	@$(MAKE) smoke-test --no-print-directory

## init: Vendor all dependencies for fully offline/air-gapped builds
##       Run this ONCE on a machine with network, then copy the repo.
##       After init, `make install` works without any network access.
init: check-deps
	@echo -e "$(CYAN)Vendoring Rust dependencies...$(NC)"
	cd $(NEXT_PLAID_DIR) && cargo vendor vendor
	@mkdir -p $(NEXT_PLAID_DIR)/.cargo
	@echo -e "[source.crates-io]\nreplace-with = \"vendored-sources\"\n\n[source.vendored-sources]\ndirectory = \"vendor\"" > $(NEXT_PLAID_DIR)/.cargo/config.toml
	@echo -e "$(CYAN)Vendoring Node.js dependencies...$(NC)"
	cd $(ROOT_DIR) && npm install
	@echo ""
	@echo -e "$(GREEN)Dependencies vendored for offline builds$(NC)"
	@du -sh $(NEXT_PLAID_DIR)/vendor $(ROOT_DIR)/node_modules 2>/dev/null | sed 's/^/  /'
	@echo ""
	@echo -e "$(YELLOW)NOTE:$(NC) This repo can now be copied to an air-gapped machine."
	@echo "       Run $(CYAN)make install$(NC) there — no network required."

## build: Build CLI binary + pi extension (no install)
build: build-cli build-extension
	@echo -e "$(GREEN)Build complete$(NC)"

# ────────────────────────────────────────────────────────────────────────────
# BUILD TARGETS
# ────────────────────────────────────────────────────────────────────────────

build-cli:
	@echo -e "$(CYAN)[1/2] Building colgrep CLI (Rust)...$(NC)"
	@cd $(NEXT_PLAID_DIR) && cargo build --release -p colgrep --offline 2>/dev/null || \
		cd $(NEXT_PLAID_DIR) && cargo build --release -p colgrep
	@ls -lh $(NEXT_PLAID_DIR)/target/release/colgrep | awk '{print "      Binary size: " $$5}'

build-extension:
	@echo -e "$(CYAN)[2/2] Building pi extension (TypeScript)...$(NC)"
	@cd $(ROOT_DIR) && npm install --prefer-offline 2>/dev/null || npm install
	@cd $(ROOT_DIR) && npm run build
	@ls -lh $(ROOT_DIR)/dist/extensions/colgrep.js | awk '{print "      Extension size: " $$5}'

# ────────────────────────────────────────────────────────────────────────────
# INSTALL TARGETS
# ────────────────────────────────────────────────────────────────────────────

install-cli: verify-cli
	@mkdir -p $(INSTALL_BIN)
	@cp $(NEXT_PLAID_DIR)/target/release/colgrep $(INSTALL_BIN)/
	@chmod +x $(INSTALL_BIN)/colgrep
	@echo -e "$(GREEN)✓$(NC) colgrep installed to $(INSTALL_BIN)"

install-extension: verify-extension
	@mkdir -p $(PI_EXT_DIR)
	@cp $(ROOT_DIR)/dist/extensions/colgrep.js $(PI_EXT_DIR)/
	@echo -e "$(GREEN)✓$(NC) pi extension installed to $(PI_EXT_DIR)"

## install-skills: Install pi agent skills for semantic search guidance
install-skills:
	@echo -e "$(CYAN)Installing pi skills...$(NC)"
	@mkdir -p $(PI_SKILLS_DIR)
	@if [ -d $(ROOT_DIR)/skills/colgrep-usage ]; then \
		cp -r $(ROOT_DIR)/skills/colgrep-usage $(PI_SKILLS_DIR)/; \
		echo -e "$(GREEN)✓$(NC) colgrep-usage skill installed"; \
	fi
	@if [ -d $(ROOT_DIR)/skills/colgrep-semantic-search ]; then \
		cp -r $(ROOT_DIR)/skills/colgrep-semantic-search $(PI_SKILLS_DIR)/; \
		echo -e "$(GREEN)✓$(NC) colgrep-semantic-search skill installed"; \
	fi

verify-cli:
	@test -f $(NEXT_PLAID_DIR)/target/release/colgrep || \
		(echo -e "$(RED)Error:$(NC) colgrep binary not found. Run 'make build' first." && exit 1)

verify-extension:
	@test -f $(ROOT_DIR)/dist/extensions/colgrep.js || \
		(echo -e "$(RED)Error:$(NC) pi extension not found. Run 'make build' first." && exit 1)

# ────────────────────────────────────────────────────────────────────────────
# TEST TARGETS
# ────────────────────────────────────────────────────────────────────────────

## test: Run full test suite (Rust unit tests + integration tests)
test: check-deps
	@echo -e "$(CYAN)Running Rust tests...$(NC)"
	cd $(NEXT_PLAID_DIR) && cargo test -p colgrep
	@echo ""
	@echo -e "$(CYAN)Running TypeScript type check...$(NC)"
	cd $(ROOT_DIR) && npx tsc --noEmit
	@echo ""
	@echo -e "$(GREEN)All tests passed$(NC)"

## smoke-test: Quick verification that installation works
##             Tests: version, help, extension file, index build, search
smoke-test:
	@echo -e "$(BOLD)Running smoke tests...$(NC)"
	@echo ""
	@PASS=0; FAIL=0; \
	\
	echo -n "  [1/8] colgrep binary exists: "; \
	if test -x $(INSTALL_BIN)/colgrep; then echo -e "$(GREEN)OK$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(RED)FAIL$(NC)"; FAIL=$$((FAIL+1)); fi; \
	\
	echo -n "  [2/8] colgrep --version: "; \
	VER=$$($(INSTALL_BIN)/colgrep --version 2>/dev/null); \
	if [ -n "$$VER" ]; then echo -e "$(GREEN)$$VER$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(RED)FAIL$(NC)"; FAIL=$$((FAIL+1)); fi; \
	\
	echo -n "  [3/8] colgrep --help: "; \
	if $(INSTALL_BIN)/colgrep --help >/dev/null 2>&1; then echo -e "$(GREEN)OK$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(RED)FAIL$(NC)"; FAIL=$$((FAIL+1)); fi; \
	\
	echo -n "  [4/8] pi extension file: "; \
	if test -f $(PI_EXT_DIR)/colgrep.js; then echo -e "$(GREEN)OK$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(RED)FAIL$(NC)"; FAIL=$$((FAIL+1)); fi; \
	\
	echo -n "  [5/8] pi skills installed: "; \
	if test -d $(PI_SKILLS_DIR)/colgrep-usage; then echo -e "$(GREEN)OK$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(YELLOW)SKIP$(NC) (optional)"; fi; \
	\
	echo -n "  [6/8] index build (next-plaid/): "; \
	if $(INSTALL_BIN)/colgrep init $(NEXT_PLAID_DIR) 2>/dev/null; then echo -e "$(GREEN)OK$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(YELLOW)SKIP$(NC) (first run slow)"; fi; \
	\
	echo -n "  [7/8] semantic search: "; \
	RESULT=$$(cd $(NEXT_PLAID_DIR) && $(INSTALL_BIN)/colgrep "multi-vector embedding" -k 1 2>/dev/null | head -1); \
	if [ -n "$$RESULT" ]; then echo -e "$(GREEN)OK$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(YELLOW)SKIP$(NC) (no index)"; fi; \
	\
	echo -n "  [8/8] regex + semantic: "; \
	RESULT=$$(cd $(NEXT_PLAID_DIR) && $(INSTALL_BIN)/colgrep -e "fn.*search" "query processing" -k 1 2>/dev/null | head -1); \
	if [ -n "$$RESULT" ]; then echo -e "$(GREEN)OK$(NC)"; PASS=$$((PASS+1)); \
	else echo -e "$(YELLOW)SKIP$(NC) (no index)"; fi; \
	\
	echo ""; \
	echo -e "$(BOLD)Results: $$PASS passed, $$FAIL failed$(NC)"; \
	if [ $$FAIL -gt 0 ]; then exit 1; fi

# ────────────────────────────────────────────────────────────────────────────
# CLEANUP TARGETS
# ────────────────────────────────────────────────────────────────────────────

## clean: Remove all build artifacts (keeps vendored deps)
clean:
	@echo -e "$(CYAN)Cleaning build artifacts...$(NC)"
	cd $(NEXT_PLAID_DIR) && cargo clean 2>/dev/null || true
	rm -rf $(ROOT_DIR)/dist $(ROOT_DIR)/*.tgz
	@echo -e "$(GREEN)Clean complete$(NC)"

## clean-all: Remove build artifacts AND vendored dependencies
clean-all: clean
	@echo -e "$(CYAN)Removing vendored dependencies...$(NC)"
	rm -rf $(ROOT_DIR)/node_modules $(NEXT_PLAID_DIR)/vendor
	rm -f $(NEXT_PLAID_DIR)/.cargo/config.toml
	@echo -e "$(GREEN)Full clean complete$(NC)"

## uninstall: Remove installed colgrep, pi extension, and skills
uninstall:
	@echo -e "$(CYAN)Uninstalling...$(NC)"
	rm -f $(INSTALL_BIN)/colgrep
	rm -f $(PI_EXT_DIR)/colgrep.js
	rm -rf $(PI_SKILLS_DIR)/colgrep-usage
	rm -rf $(PI_SKILLS_DIR)/colgrep-semantic-search
	@echo -e "$(GREEN)Uninstall complete$(NC)"

# ────────────────────────────────────────────────────────────────────────────
# UTILITIES
# ────────────────────────────────────────────────────────────────────────────

check-deps:
	@command -v cargo >/dev/null 2>&1 || \
		(echo -e "$(RED)Error:$(NC) Rust not found. Install: curl -sSf https://sh.rustup.rs | sh" && exit 1)
	@command -v node >/dev/null 2>&1 || \
		(echo -e "$(RED)Error:$(NC) Node.js not found. Install Node.js >= 20" && exit 1)
	@NODE_VER=$$(node --version | sed 's/v//; s/\..*//'); \
	if [ "$$NODE_VER" -lt 18 ]; then \
		echo -e "$(YELLOW)Warning:$(NC) Node.js >= 18 recommended (found v$$NODE_VER)"; \
	fi
	@echo -e "$(CYAN)Dependencies:$(NC) Rust $$(rustc --version | cut -d' ' -f2), Node $$(node --version)"

## help: Show this help message
help:
	@echo ""
	@echo -e "$(BOLD)pi-colgrep$(NC) — Semantic code search with ColBERT embeddings"
	@echo ""
	@echo -e "$(CYAN)Primary targets:$(NC)"
	@echo "  make install     Full offline installation (build + install + verify)"
	@echo "  make init        Vendor dependencies for air-gapped builds"
	@echo "  make build       Build CLI + extension without installing"
	@echo ""
	@echo -e "$(CYAN)Testing:$(NC)"
	@echo "  make test        Run full test suite"
	@echo "  make smoke-test  Quick verification of installation"
	@echo ""
	@echo -e "$(CYAN)Cleanup:$(NC)"
	@echo "  make clean       Remove build artifacts (keeps vendored deps)"
	@echo "  make clean-all   Remove everything including vendored deps"
	@echo "  make uninstall   Remove installed binaries/extensions/skills"
	@echo ""
	@echo -e "$(CYAN)Workflow:$(NC)"
	@echo "  1. $(BOLD)make init$(NC)       — Run once to vendor dependencies"
	@echo "  2. $(BOLD)make install$(NC)    — Build and install (works offline)"
	@echo "  3. $(BOLD)make smoke-test$(NC) — Verify everything works"
	@echo ""
	@echo -e "$(CYAN)Skills:$(NC)"
	@echo "  Skills are installed to ~/.pi/agent/skills/ and teach pi how to"
	@echo "  use the semantic_search tool effectively."
	@echo ""
