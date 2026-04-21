---
name: colgrep-usage
description: Semantic code search using ColBERT late-interaction embeddings
tags: [search, semantic, colbert, code-search]
---

# ColGREP Semantic Code Search

Use this skill when you need to search code by **meaning** rather than exact text matches.
ColGREP uses ColBERT multi-vector embeddings to understand what code does, not just what it says.
In Pi, this package exposes ColGREP through the `semantic_search` tool; the examples below are raw CLI equivalents.

## When to Use

- Finding code by describing its behavior ("error handling in authentication")
- Searching for concepts across the codebase ("database connection pooling")
- Locating functions by what they do, not their name
- Combining regex patterns with semantic ranking

## Installation

```bash
# Homebrew
brew install lightonai/tap/colgrep

# Or use the official release installer
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/lightonai/next-plaid/releases/latest/download/colgrep-installer.sh | sh
```

ColGREP is distributed as a CLI; do not install it with `pip`.

## Commands

### Basic Semantic Search
```bash
# Search by meaning
colgrep "authentication middleware"
colgrep "error handling" ./src

# Limit results
colgrep "database queries" -k 20
```

### Regex + Semantic Hybrid
```bash
# Regex pre-filter, then semantic ranking
colgrep -e "async fn" "error handling"
colgrep -e "impl.*Display" "formatting"
colgrep -e "TODO|FIXME" "security concerns"
```

### File Filtering
```bash
# By extension
colgrep --include="*.rs" "config parsing"
colgrep --include="*.{ts,tsx}" "React component"

# Exclude patterns
colgrep --exclude="*_test.go" "database"
colgrep --exclude-dir="vendor" "import"
```

### Output Modes
```bash
# Files only (like grep -l)
colgrep -l "authentication"

# More context lines
colgrep -n 10 "error handling"

# Pure semantic (no keyword fusion)
colgrep --semantic-only "complex algorithm"
```

## Important Notes

1. **First search is slow** (30-90 seconds) - model loading + index building
2. **Subsequent searches are fast** (<5 seconds)
3. **Never run in background** - wait for results
4. **Index management**:
   - `colgrep init` - build/update index
   - `colgrep status` - check index health
   - `colgrep clear` - clear index

## Model Selection (LateOn vs DenseOn)

**Recommended: LateOn (late-interaction)** for production code search.

LightOn's BEIR analysis shows late interaction models generalize +3.55 NDCG better on out-of-domain data vs +2.01 for dense models. Since every codebase is unique, this matters.

| Model | Type | Use Case |
|-------|------|----------|
| LateOn | Multi-vector (~300 embeddings/doc) | Best quality, unfamiliar codebases |
| DenseOn | Single-vector | Faster, hardware-constrained environments |

Use LateOn when identifier-level matching and natural language queries matter.

## Comparison with grep

| Feature | grep/ripgrep | colgrep |
|---------|-------------|---------|
| Exact text | ✅ Fast | ✅ Via regex |
| Regex | ✅ Native | ✅ Pre-filter |
| Meaning | ❌ | ✅ ColBERT |
| Typos | ❌ | ✅ Semantic |
| Synonyms | ❌ | ✅ Embeddings |

## Example Workflow

```bash
# Initialize index (once per project)
colgrep init

# Search for authentication code
colgrep "user login validation"

# Find error handling in async code
colgrep -e "async" "error recovery" --include="*.rs"

# List all files with database operations
colgrep -l "database CRUD operations"
```
