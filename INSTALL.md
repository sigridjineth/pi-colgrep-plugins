# Installation Guide

This repository is an offline-installable monorepo for the Pi ColGREP extension and the ColGREP semantic search CLI. The recommended path is the offline build because it uses the vendored Rust crates and checked-in npm lock file already present in this repository.

## What gets installed

The offline installer builds and installs:

- `~/.local/bin/colgrep` — ColGREP CLI (`colgrep 1.2.0` in this tree)
- `~/.pi/agent/extensions/colgrep.js` — Pi extension
- `~/.pi/agent/skills/colgrep-*` — Pi skill guidance for semantic search

ColGREP stores its indexes under `~/.local/share/colgrep/` unless `XDG_DATA_HOME` is set, and its configuration under `~/.config/colgrep/` unless `XDG_CONFIG_HOME` is set.

## Prerequisites

For the offline monorepo build:

- Git
- Bash-compatible shell
- Rust toolchain with Cargo
- Node.js 20 or newer and npm
- A C/C++ build toolchain for Rust native dependencies
- Pi coding agent installed and configured, if you want the Pi extension

Platform notes:

- **Linux:** install your distribution's `build-essential`/`base-devel` equivalent plus `pkg-config` if your environment needs it.
- **macOS:** install Xcode Command Line Tools with `xcode-select --install`.
- **Windows:** WSL 2 is the recommended offline path. Native Windows can use the online ColGREP PowerShell installer, or manually build with Rust/MSVC and copy the Pi extension files as shown below.

## Offline installation (recommended)

Use this path when you have a complete checkout that includes `next-plaid/` and `next-plaid/vendor/`.

```bash
git clone https://github.com/lightonai/pi-mono-colgrep
cd pi-mono-colgrep

./scripts/build-offline.sh
```

The script performs:

1. `cargo build --release --offline` in `next-plaid/`
2. `npm run build` for the TypeScript Pi extension
3. Copy of the ColGREP binary to `~/.local/bin/colgrep`
4. Copy of the Pi extension and skills into `~/.pi/agent/`

Add the CLI install directory to your shell path if needed:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Persist it by adding that line to `~/.bashrc`, `~/.zshrc`, or your shell's equivalent startup file.

Verify the install:

```bash
colgrep --version
colgrep status
colgrep "semantic code search" extensions/
```

The first search may take longer because ColGREP builds or updates the local index. Later searches should be much faster.

## Linux

### Offline Linux install

```bash
git clone https://github.com/lightonai/pi-mono-colgrep
cd pi-mono-colgrep
./scripts/build-offline.sh
```

If `colgrep` is not found after installation:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

### Online Linux CLI install

If you only need the ColGREP CLI and have network access:

```bash
curl --proto '=https' --tlsv1.2 -LsSf \
  https://github.com/lightonai/next-plaid/releases/latest/download/colgrep-installer.sh | sh
```

Then install the Pi package from this repository or npm:

```bash
pi install npm:@lightonai/pi-colgrep
```

## macOS

### Offline macOS install

```bash
xcode-select --install
git clone https://github.com/lightonai/pi-mono-colgrep
cd pi-mono-colgrep
./scripts/build-offline.sh
```

For Apple Silicon and Intel Macs, the online ColGREP release binaries are the easiest way to get platform-optimized CLI builds. The offline path still works when the required Rust and native toolchains are present.

### Online macOS CLI install

Homebrew:

```bash
brew install lightonai/tap/colgrep
```

Shell installer:

```bash
curl --proto '=https' --tlsv1.2 -LsSf \
  https://github.com/lightonai/next-plaid/releases/latest/download/colgrep-installer.sh | sh
```

Then install the Pi package:

```bash
pi install npm:@lightonai/pi-colgrep
```

## Windows

### Recommended: WSL 2 offline install

Use Ubuntu or another Linux distribution inside WSL 2, then follow the Linux offline instructions:

```bash
git clone https://github.com/lightonai/pi-mono-colgrep
cd pi-mono-colgrep
./scripts/build-offline.sh
```

This is the most reliable offline Windows workflow because the repository's offline build script is Bash-based and installs to Unix-style Pi paths.

### Native Windows online CLI install

For native Windows CLI usage with network access, use the ColGREP PowerShell installer:

```powershell
powershell -c "irm https://github.com/lightonai/next-plaid/releases/latest/download/colgrep-installer.ps1 | iex"
```

Install the Pi package with the Pi package manager if you are running Pi natively:

```powershell
pi install npm:@lightonai/pi-colgrep
```

### Native Windows manual extension install

If you build the TypeScript extension locally:

```powershell
npm install
npm run build

New-Item -ItemType Directory -Force "$env:USERPROFILE\.pi\agent\extensions"
New-Item -ItemType Directory -Force "$env:USERPROFILE\.pi\agent\skills"
Copy-Item "dist\extensions\colgrep.js" "$env:USERPROFILE\.pi\agent\extensions\"
Copy-Item "skills\colgrep-semantic-search" "$env:USERPROFILE\.pi\agent\skills\" -Recurse -Force
```

For a fully native offline CLI build, install the Rust MSVC toolchain and native build tools, then run Cargo from `next-plaid/`:

```powershell
cd next-plaid
cargo build --release --offline
```

Copy the resulting `colgrep.exe` from the release target directory into a directory on `%PATH%`.

## Manual installation from a local checkout

Use this when you already have a ColGREP binary and only need to rebuild or copy the Pi extension.

```bash
npm install
npm run build

mkdir -p ~/.pi/agent/extensions ~/.pi/agent/skills
cp dist/extensions/colgrep.js ~/.pi/agent/extensions/
cp -r skills/colgrep-semantic-search ~/.pi/agent/skills/
cp -r skills/colgrep-usage ~/.pi/agent/skills/ 2>/dev/null || true
```

Confirm ColGREP is available:

```bash
command -v colgrep
colgrep --version
```

## First-run indexing

Build or update an index explicitly:

```bash
colgrep init /path/to/project
```

Or let the first search auto-index:

```bash
colgrep "error handling for async operations" /path/to/project
```

For very large codebases, use `-y` to auto-confirm indexing:

```bash
colgrep init -y /path/to/project
```

## Configuration

View or update ColGREP defaults:

```bash
colgrep settings
colgrep settings --k 20
colgrep settings --n 10
colgrep settings --relative-paths
```

Useful runtime flags:

```bash
colgrep --force-cpu "model inference" pylate-rs/src/
colgrep --include "*.rs" "error propagation" pylate-rs/src/
colgrep -e "async" "error handling" extensions/
```

## Updating

For an offline checkout, pull or replace the repository contents, then rerun:

```bash
./scripts/build-offline.sh
```

For an online ColGREP CLI install:

```bash
colgrep update
```

Then rebuild/reinstall the Pi extension if this package changed:

```bash
npm run build
cp dist/extensions/colgrep.js ~/.pi/agent/extensions/
```

## Uninstalling

Remove the user-local artifacts:

```bash
rm -f ~/.local/bin/colgrep
rm -f ~/.pi/agent/extensions/colgrep.js
rm -rf ~/.pi/agent/skills/colgrep-semantic-search
rm -rf ~/.pi/agent/skills/colgrep-usage
```

Optionally remove ColGREP indexes and configuration:

```bash
colgrep clear --all  # if colgrep is still installed
rm -rf ~/.local/share/colgrep ~/.config/colgrep
```

## Troubleshooting

See the README troubleshooting section for quick fixes. The most common issues are:

- `colgrep: command not found`: add `~/.local/bin` to `PATH`.
- Offline Cargo build downloads from the network: confirm `next-plaid/vendor/` exists and that you are running the repository's offline build path.
- Pi does not expose `semantic_search`: rebuild with `npm run build`, copy `dist/extensions/colgrep.js`, and restart Pi.
- First query is slow: initial indexing and model loading are expected.
