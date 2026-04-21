# Contributing Guide

Thanks for contributing to `pi-mono-colgrep`. This repository packages the ColGREP semantic code search CLI, Pi extension, and supporting LightOn/ColBERT projects into an offline-installable monorepo.

## Repository layout

```text
pi-mono-colgrep/
├── extensions/                  # Pi TypeScript extension source
├── skills/                      # Pi skill guidance installed with the extension
├── scripts/build-offline.sh      # Offline build and user-local install script
├── next-plaid/                  # ColGREP CLI and NextPlaid Rust workspace
│   ├── colgrep/                 # ColGREP CLI crate
│   └── vendor/                  # Vendored Cargo dependencies for offline builds
├── pylate-rs/                   # Rust/Python model and inference support project
├── fast-plaid/                  # Related fast PLAID implementation
├── pylate/                      # Python PyLate project
├── package.json                 # Pi package metadata and TypeScript scripts
└── tsconfig.json                # TypeScript build configuration
```

## Development prerequisites

Install the same tools required for local installation:

- Node.js 20 or newer and npm
- Rust toolchain with Cargo
- Bash-compatible shell
- Platform native build tools (`build-essential`, Xcode Command Line Tools, or Rust/MSVC tools)
- Pi coding agent if you need to test the extension inside Pi

Do not add new dependencies unless the change explicitly requires them and the dependency can be justified for offline users.

## Offline-first workflow

This repo should continue to build without network access once it has been checked out with its vendored dependencies.

```bash
# Full offline build and user-local install
./scripts/build-offline.sh

# TypeScript-only build
npm run build

# Rust CLI-only build
cd next-plaid
cargo build --release --offline
```

When changing Rust dependencies, refresh the vendored dependencies and verify `cargo build --release --offline` still works. When changing npm dependencies, update `package-lock.json` and verify `npm install` or `npm ci` from the lockfile in the target environment.

## Extension development

The Pi extension source is `extensions/colgrep.ts`. It shells out to the `colgrep` binary and registers a `semantic_search` tool.

Typical loop:

```bash
npm run build
mkdir -p ~/.pi/agent/extensions ~/.pi/agent/skills
cp dist/extensions/colgrep.js ~/.pi/agent/extensions/
cp -r skills/colgrep-semantic-search ~/.pi/agent/skills/
pi
```

After restarting Pi, ask it to perform a semantic code search and confirm that the `semantic_search` tool is available.

## ColGREP CLI development

ColGREP lives in `next-plaid/colgrep/` and is built by the `next-plaid` Cargo workspace.

Useful commands:

```bash
cd next-plaid
cargo build --release --offline
cargo test --offline
../next-plaid/target/release/colgrep --version
../next-plaid/target/release/colgrep status
```

From the repository root, exercise representative searches:

```bash
colgrep -e "async" "error handling" extensions/
colgrep "model inference" pylate-rs/src/
```

The first query against a tree may be slower because indexing and model loading happen locally.

## Documentation standards

- Keep the primary installation path offline-first.
- Separate offline, online, and manual installation paths clearly.
- Prefer commands that match the current `scripts/build-offline.sh`, `package.json`, and `colgrep --help` output.
- Do not document ColGREP CLI installation via `pip`; ColGREP is distributed as a Rust CLI binary.
- Use positional paths for ColGREP searches, for example `colgrep "query" ./src`, not unsupported `--path` flags.
- Add troubleshooting entries when a change introduces a new user-visible failure mode.

## Verification checklist

Before handing off a change, run the checks that match the touched files:

```bash
# Always for TypeScript/package/docs changes that may affect packaging
npm run build

# Rust changes
cd next-plaid
cargo test --offline
cargo build --release --offline

# Pi extension smoke test
colgrep --version
colgrep status
colgrep -e "async" "error handling" extensions/

# Packaging smoke test when npm package contents change
npm pack --dry-run
```

Read command output before declaring success. A command that exits successfully but reports no useful results may still need investigation depending on the change.

## Pull request checklist

Include the following in a PR or handoff note:

- Summary of user-visible changes
- Files changed
- Build/test commands run and their outcomes
- Any offline-build implications
- Any known gaps or platform-specific caveats

## Release and packaging notes

- `npm run build` must produce `dist/extensions/colgrep.js`.
- `.npmignore` should keep large local artifacts such as `.omx/`, `.venv/`, `node_modules/`, vendored source trees, and generated tarballs out of npm packages unless they are intentionally part of the package.
- Run `npm pack --dry-run` before publishing-related changes.
- Keep `package.json` Pi metadata aligned with installed extension and skill paths.

## Coding guidelines

- Keep diffs small and reversible.
- Reuse existing script and extension patterns.
- Preserve offline behavior.
- Prefer clear error messages for missing `colgrep`, unavailable indexes, and command failures.
- Avoid shell interpolation with untrusted user input; use argument arrays where possible.
