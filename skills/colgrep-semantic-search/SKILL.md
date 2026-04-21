---
name: colgrep-semantic-search
description: Semantic code search using ColGREP with late-interaction ColBERT embeddings
triggers:
  - semantic search
  - find code by meaning
  - natural language code search
  - colgrep
---

# ColGREP Semantic Code Search

ColGREP uses late-interaction ColBERT embeddings to find code by meaning, not just text patterns.
In Pi, this package exposes ColGREP through the `semantic_search` tool; the examples below are raw CLI equivalents.

## When to Use

- **Use ColGREP** when grep/ripgrep isn't finding what you need
- **Use ColGREP** for natural language queries like "functions that handle authentication"
- **Use grep** for exact string matches, simple patterns, or when you know the exact text

## CLI Usage

```bash
# Basic semantic search
colgrep "error handling for API requests"

# With result limit
colgrep "authentication middleware" -k 5

# With regex filter (hybrid search)
colgrep "database connection" -e "pool|connect"

# Filter by file type
colgrep "test utilities" --include="*.test.ts"

# Search a specific directory (path is positional)
colgrep "logging setup" ./src/utils
```

## Important Notes

1. **First query is slow** (30-90 seconds) — model loading + index building
2. **Subsequent queries are fast** — index is cached
3. **Model**: LateOn-Code-edge (17M parameters, runs locally)
4. **No API calls** — fully offline after installation

## Model Selection

**Recommended: LateOn (late-interaction)**

LateOn models generalize better on out-of-domain data than dense models. Since every codebase is unique, this matters for production code search.

- **LateOn** — best quality, ~300 token-level embeddings per code unit, precise matching
- **DenseOn** — faster/smaller, single vector per document, acceptable when hardware is constrained

Use LateOn when:
- searching unfamiliar codebases
- identifier-level matching quality matters
- natural language queries are common

LightOn's BEIR analysis shows late interaction models gain +3.55 NDCG on decontaminated benchmarks vs +2.01 for dense — genuine generalization, not leakage.

## Installation

```bash
# Homebrew
brew install lightonai/tap/colgrep

# Or use the official release installer
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/lightonai/next-plaid/releases/latest/download/colgrep-installer.sh | sh
```

ColGREP is distributed as a CLI; do not install it with `pip`.

## Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| query | Natural language search query | "functions that parse JSON" |
| -k | Max results (default: 10) | -k 5 |
| -e | Regex pattern to filter results | -e "async.*await" |
| --include | File glob pattern | --include="*.py" |
| path | Optional positional directory to search | ./src |

## Troubleshooting

- **"Command not found"**: Install ColGREP with Homebrew or the official release installer above
- **Slow first query**: Normal — building index. Be patient.
- **No results**: Try broader query or check --include filter
