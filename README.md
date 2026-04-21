# pi-mono-colgrep

[![npm](https://img.shields.io/npm/v/@lightonai/pi-colgrep)](https://www.npmjs.com/package/@lightonai/pi-colgrep)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Pi coding agent extension for **ColGREP** - semantic code search powered by ColBERT late-interaction embeddings.

## Features

- 🔍 **Semantic Code Search** - Find code by meaning, not just keywords
- 🧠 **ColBERT Embeddings** - Multi-vector late-interaction for precise matching
- 🔗 **Hybrid Search** - Combine regex patterns with semantic ranking
- ⚡ **Fast After First Query** - Index once, search instantly
- 🎯 **Native Pi Integration** - `semantic_search` tool and session hooks

## Installation

### Option 1: Offline Installation (Recommended)

This monorepo includes all dependencies vendored for offline builds:

```bash
git clone https://github.com/lightonai/pi-mono-colgrep
cd pi-mono-colgrep

# Build and install everything offline
./scripts/build-offline.sh
```

This installs:
- `~/.local/bin/colgrep` — the semantic search CLI
- `~/.pi/agent/extensions/colgrep.js` — pi extension
- `~/.pi/agent/skills/colgrep-*` — LLM guidance skills

### Option 2: Online Installation

#### Prerequisites

Install [ColGREP](https://github.com/lightonai/next-plaid/tree/main/colgrep) with Homebrew or the official shell installer:

```bash
# macOS / Linux
brew install lightonai/tap/colgrep

# Or via shell installer
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/lightonai/next-plaid/releases/latest/download/colgrep-installer.sh | sh
```

ColGREP is distributed as a CLI; do not install it with `pip`.

#### Install pi package

```bash
# From npm
pi install npm:@lightonai/pi-colgrep

# From git
pi install git:github.com/lightonai/pi-mono-colgrep
```

### Option 3: Manual Installation

```bash
npm install
npm run build
cp dist/extensions/colgrep.js ~/.pi/agent/extensions/
cp -r skills/colgrep-usage ~/.pi/agent/skills/
cp -r skills/colgrep-semantic-search ~/.pi/agent/skills/
```

## Usage

### As a Tool

The extension registers a `semantic_search` tool that the model can use:

```
User: Find code that handles database connection pooling

Assistant: I'll search for database connection pooling code.
[Uses semantic_search with query: "database connection pooling"]

Found 5 matches:
src/db/pool.rs:45: pub fn create_pool(config: &DbConfig) -> Pool<...>
...
```

### Direct CLI Usage

```bash
# Semantic search
colgrep "authentication middleware"

# Regex + semantic hybrid
colgrep -e "async fn" "error handling"

# Filter by file type
colgrep --include="*.ts" "React component"

# Search a specific directory (path is positional)
colgrep "logging setup" ./src/utils
```

## How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                    ColGREP Pipeline                          │
├─────────────────────────────────────────────────────────────┤
│  1. Tree-sitter    → Parse code into functions/classes      │
│  2. Analysis       → Extract signatures, calls, imports     │
│  3. LateOn-Code    → Generate multi-vector embeddings       │
│  4. PLAID Index    → Quantized, memory-mapped storage       │
│  5. MaxSim Search  → Token-level matching + RRF fusion      │
└─────────────────────────────────────────────────────────────┘
```

### Why Late Interaction?

`pi-colgrep` is designed for code search, where every repository is effectively its own domain. This makes out-of-domain generalization more important than benchmark-only retrieval quality.

Dense embedding models compress each query and document into a single vector. That makes search fast and compact, but it also forces the model to decide up front which details matter. In unfamiliar codebases, that compression can hide important token-level signals such as API names, local conventions, error strings, identifiers, and domain-specific terminology.

Late interaction models, such as ColBERT-style architectures and LightOn's LateOn family, keep richer token-level representations and defer part of the matching step until retrieval time. Instead of comparing one query vector to one document vector, they compare query tokens against document tokens and aggregate the best matches. This preserves more fine-grained evidence during ranking.

For code search, this matters because:

- each codebase has unique naming conventions and abstractions;
- identifiers often carry important semantic meaning;
- exact or near-exact token matches can be decisive;
- queries are often short, incomplete, or phrased differently from the code;
- production search needs to work on repositories the model did not see during training.

LightOn's LateOn/DenseOn analysis reinforces this design choice: late interaction models generalize better on out-of-domain data than dense models. Since code search is inherently out-of-domain for most repositories, LateOn-style late interaction should be preferred for production `pi-colgrep` deployments.

### Model Selection Guidance

**Recommended default:**

- **Production / best quality:** use a LateOn late-interaction model.
- **Fast local experiments:** use a dense model when latency, memory, or setup simplicity is more important than recall.
- **Hybrid deployments:** use dense retrieval for broad candidate generation and LateOn reranking for final quality.

**Use LateOn when:**

- searching unfamiliar or heterogeneous codebases;
- recall matters more than minimal index size;
- users rely on natural-language queries;
- identifier-level matching quality is important;
- the repository contains domain-specific APIs, generated names, or uncommon terminology.

**Use a dense model when:**

- hardware is constrained;
- indexing/storage budget is the primary concern;
- queries and documents are highly in-domain;
- approximate results are acceptable;
- the deployment needs the simplest possible retrieval stack.

In short: dense models are a good baseline, but LateOn is the recommended production model family for `pi-colgrep` because late interaction better matches the realities of code search.

## Configuration

The extension reads ColGREP's native config at `~/.config/colgrep/config.json`.

Customize defaults:

```bash
colgrep settings --k 20           # Default result count
colgrep settings --n 10           # Context lines
colgrep settings --int8           # Faster inference
colgrep settings --relative-paths # Shorter output
```

## Troubleshooting

### `colgrep: command not found`

The offline installer copies the CLI to `~/.local/bin/colgrep`. Add that directory to your shell path and restart the shell:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Then verify:

```bash
command -v colgrep
colgrep --version
```

### First search is slow

The first query may load the model and build or update the local index. Build the index explicitly if you want to pay that cost before searching:

```bash
colgrep init /path/to/project
```

For very large projects, use `-y` to auto-confirm indexing:

```bash
colgrep init -y /path/to/project
```

### Offline build tries to access the network

Use the repository offline build script from the repo root:

```bash
./scripts/build-offline.sh
```

If Cargo still tries to fetch crates, confirm that `next-plaid/vendor/` is present and that you are building with `cargo build --release --offline` from `next-plaid/`.

### Pi does not show the `semantic_search` tool

Rebuild and reinstall the extension, then restart Pi:

```bash
npm run build
mkdir -p ~/.pi/agent/extensions ~/.pi/agent/skills
cp dist/extensions/colgrep.js ~/.pi/agent/extensions/
cp -r skills/colgrep-semantic-search ~/.pi/agent/skills/
```

Also confirm the `colgrep` CLI is installed and on `PATH`; the extension shells out to that binary.

### Search returns no results

Confirm you are searching the intended path and that ColGREP can see indexed files:

```bash
colgrep status
colgrep "error handling" extensions/
colgrep --include "*.rs" "model inference" pylate-rs/src/
```

Use `colgrep clear` followed by `colgrep init` if the index appears stale.

### More installation help

See [INSTALL.md](INSTALL.md) for platform-specific Linux, macOS, Windows/WSL, online, offline, manual, update, and uninstall instructions.

## Development

```bash
# Clone
git clone https://github.com/lightonai/pi-mono-colgrep
cd pi-mono-colgrep

# Install deps
npm install

# Build
npm run build

# Test locally
cp -r extensions/ ~/.pi/agent/extensions/
pi
```

## Architecture

This package provides:

```
pi-mono-colgrep/
├── extensions/
│   └── colgrep.ts      # Main extension (tool + commands + hooks)
├── skills/
│   └── colgrep-usage/
│       └── SKILL.md    # Usage documentation for the model
└── package.json        # Pi package manifest
```

## Related Projects

- [ColGREP](https://github.com/lightonai/next-plaid/tree/main/colgrep) - The semantic code search CLI
- [NextPlaid](https://github.com/lightonai/next-plaid) - Multi-vector search engine
- [PyLate](https://github.com/lightonai/pylate) - ColBERT training library
- [Pi Coding Agent](https://github.com/badlogic/pi-mono) - The coding agent runtime

## License

MIT
