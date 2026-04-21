"use strict";
/**
 * ColGREP Semantic Code Search Extension for Pi
 *
 * Provides semantic and hybrid code search using ColGREP with late-interaction
 * ColBERT embeddings. Prefer this over grep/glob for code discovery.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = colgrepExtension;
const pi_coding_agent_1 = require("@mariozechner/pi-coding-agent");
const pi_tui_1 = require("@mariozechner/pi-tui");
const typebox_1 = require("@sinclair/typebox");
const node_child_process_1 = require("node:child_process");
const node_fs_1 = require("node:fs");
const node_os_1 = require("node:os");
const node_path_1 = require("node:path");
const REINDEX_DEBOUNCE_MS = 4000;
const STATUS_KEY = "colgrep";
const WATCH_IGNORE = [".git", "node_modules", ".pi", ".idea", ".vscode", "dist", "build"];
let modelConfigured = false;
// LateOn-Code-edge: LightOn AI's ColBERT model optimized for code search
// - 17M parameters, runs efficiently on CPU
// - Better out-of-domain generalization than dense embeddings (+3.55 NDCG on decontaminated BEIR)
// - Multi-vector late-interaction architecture for precise token-level matching
const LATEON_MODEL = "lightonai/LateOn-Code-edge";
const colgrepSchema = typebox_1.Type.Object({
    query: typebox_1.Type.Optional(typebox_1.Type.String({ description: "Semantic search query (natural language intent)" })),
    regex: typebox_1.Type.Optional(typebox_1.Type.String({ description: "Optional regex pre-filter applied before semantic ranking" })),
    pattern: typebox_1.Type.Optional(typebox_1.Type.String({ description: "Legacy alias for grep-style calls; maps to query or regex automatically" })),
    path: typebox_1.Type.Optional(typebox_1.Type.String({ description: "Directory or file to search" })),
    glob: typebox_1.Type.Optional(typebox_1.Type.String({ description: "File glob pattern (e.g. '*.ts')" })),
    ignoreCase: typebox_1.Type.Optional(typebox_1.Type.Boolean({ description: "Case-insensitive matching for regex pre-filter" })),
    literal: typebox_1.Type.Optional(typebox_1.Type.Boolean({ description: "Treat regex pre-filter as fixed string" })),
    context: typebox_1.Type.Optional(typebox_1.Type.Number({ description: "Number of context lines to show" })),
    limit: typebox_1.Type.Optional(typebox_1.Type.Number({ description: "Maximum number of results" })),
});
async function ensureLateOnModel() {
    if (modelConfigured)
        return;
    try {
        const settings = (0, node_child_process_1.execFileSync)("colgrep", ["settings"], { encoding: "utf-8", stdio: "pipe" });
        if (!settings.includes("LateOn-Code-edge")) {
            console.log("[ColGREP] Configuring LateOn-Code-edge model for optimal code search...");
            (0, node_child_process_1.execFileSync)("colgrep", ["set-model", LATEON_MODEL], { stdio: "pipe" });
            console.log("[ColGREP] LateOn model configured successfully.");
        }
        modelConfigured = true;
    }
    catch {
        // If settings check fails, do not block the tool; ColGREP will surface runtime errors on search.
        modelConfigured = true;
    }
}
function looksLikeRegex(pattern) {
    return /[.*+?^${}()|[\]\\]/.test(pattern);
}
function shouldIgnorePath(filename) {
    if (!filename)
        return false;
    const normalized = filename.replaceAll("\\", "/");
    return WATCH_IGNORE.some((part) => normalized.includes(`/${part}/`) || normalized.startsWith(`${part}/`));
}
function displayPath(file, cwd) {
    if (file === "(unknown file)")
        return file;
    const absoluteFile = (0, node_path_1.isAbsolute)(file) ? file : (0, node_path_1.resolve)(cwd, file);
    const relativeFile = (0, node_path_1.relative)(cwd, absoluteFile);
    if (relativeFile && !relativeFile.startsWith("..") && !(0, node_path_1.isAbsolute)(relativeFile))
        return relativeFile;
    return file;
}
function formatJsonResults(raw, cwd) {
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed) || parsed.length === 0)
        return { text: "No matches found.", hitCount: 0 };
    const lines = [];
    for (const hit of parsed) {
        const unit = hit.unit ?? {};
        const file = unit.file ?? hit.file ?? "(unknown file)";
        const line = unit.line ?? hit.line ?? 1;
        const endLine = unit.end_line ?? hit.end_line ?? line;
        const score = typeof hit.score === "number" ? hit.score.toFixed(3) : "?";
        lines.push(`${displayPath(file, cwd)}:${line}-${endLine} [score=${score}]`);
    }
    return { text: lines.join("\n"), hitCount: parsed.length };
}
function quoteArg(arg) {
    return /\s/.test(arg) ? JSON.stringify(arg) : arg;
}
function colgrepExtension(pi) {
    let colgrepAvailable = false;
    let watcher = null;
    let reindexTimer = null;
    let reindexInFlight = false;
    let pendingReindex = false;
    let setFooterStatus = () => { };
    let clearFooterStatus = () => { };
    async function runReindex(cwd, reason) {
        if (!colgrepAvailable)
            return false;
        if (reindexInFlight) {
            pendingReindex = true;
            setFooterStatus("indexing… (queued updates)");
            return false;
        }
        reindexInFlight = true;
        setFooterStatus(`indexing… (${reason})`);
        await ensureLateOnModel();
        const result = await pi.exec("colgrep", ["init", "-y", "."], {
            cwd,
            timeout: 5 * 60 * 1000,
        });
        reindexInFlight = false;
        const shouldRunPending = pendingReindex;
        pendingReindex = false;
        if (result.code !== 0) {
            setFooterStatus("indexing failed");
            console.error(`[colgrep-extension] reindex failed (${reason}): ${result.stderr || result.stdout}`);
            if (shouldRunPending)
                void runReindex(cwd, "pending");
            return false;
        }
        if (shouldRunPending) {
            void runReindex(cwd, "pending");
            return true;
        }
        clearFooterStatus();
        return true;
    }
    function scheduleReindex(cwd, reason) {
        if (!colgrepAvailable)
            return;
        setFooterStatus("index queued…");
        if (reindexTimer)
            clearTimeout(reindexTimer);
        reindexTimer = setTimeout(() => {
            reindexTimer = null;
            void runReindex(cwd, reason);
        }, REINDEX_DEBOUNCE_MS);
    }
    pi.on("session_start", async (_event, ctx) => {
        setFooterStatus = (text) => ctx.ui.setStatus(STATUS_KEY, `colgrep: ${text}`);
        clearFooterStatus = () => ctx.ui.setStatus(STATUS_KEY, undefined);
        const check = await pi.exec("colgrep", ["--version"], { cwd: ctx.cwd, timeout: 10_000 });
        colgrepAvailable = check.code === 0;
        if (!colgrepAvailable) {
            clearFooterStatus();
            ctx.ui.notify("colgrep not found in PATH. colgrep tool is inactive.", "warning");
            return;
        }
        await ensureLateOnModel();
        const activeTools = pi.getActiveTools();
        const nextTools = activeTools.filter((name) => name !== "grep");
        if (!nextTools.includes("colgrep"))
            nextTools.push("colgrep");
        pi.setActiveTools(nextTools);
        // Warm index once per session and keep it fresh thereafter.
        scheduleReindex(ctx.cwd, "session_start");
        try {
            watcher = (0, node_fs_1.watch)(ctx.cwd, { recursive: true }, (_eventType, filename) => {
                if (shouldIgnorePath(filename))
                    return;
                scheduleReindex(ctx.cwd, "fs_watch");
            });
        }
        catch {
            // Recursive watch isn't available on all platforms/filesystems; tool_result hooks still refresh writes/edits.
        }
    });
    pi.on("session_shutdown", async () => {
        if (reindexTimer)
            clearTimeout(reindexTimer);
        reindexTimer = null;
        if (watcher)
            watcher.close();
        watcher = null;
        clearFooterStatus();
    });
    pi.on("tool_result", async (event, ctx) => {
        if (!colgrepAvailable || event.isError)
            return;
        if (event.toolName === "write" || event.toolName === "edit") {
            scheduleReindex(ctx.cwd, `tool:${event.toolName}`);
        }
    });
    pi.registerCommand("colgrep-reindex", {
        description: "Force a ColGrep index refresh",
        handler: async (_args, ctx) => {
            if (!colgrepAvailable) {
                ctx.ui.notify("colgrep is not available.", "error");
                return;
            }
            const refreshed = await runReindex(ctx.cwd, "manual_command");
            ctx.ui.notify(refreshed ? "ColGrep index refreshed." : "ColGrep index refresh did not complete.", refreshed ? "info" : "warning");
        },
    });
    pi.registerTool({
        name: "colgrep",
        label: "colgrep",
        description: `Semantic/hybrid code search with ColGREP. Use natural-language intent in query, optionally add a regex pre-filter. Output truncated to ${pi_coding_agent_1.DEFAULT_MAX_LINES} lines or ${(0, pi_coding_agent_1.formatSize)(pi_coding_agent_1.DEFAULT_MAX_BYTES)}.`,
        promptSnippet: "Semantic + hybrid code search (prefer this over grep).",
        promptGuidelines: [
            "Prefer colgrep instead of grep/glob for code discovery.",
            "Use query for semantic intent, and regex only when you need lexical constraints.",
        ],
        parameters: colgrepSchema,
        renderCall(args, theme) {
            const query = typeof args.query === "string" ? args.query.trim() : "";
            const regex = typeof args.regex === "string" ? args.regex.trim() : "";
            const legacyPattern = !query && !regex && typeof args.pattern === "string" ? args.pattern.trim() : "";
            const shownPattern = regex || legacyPattern || query;
            const shownPath = args.path || ".";
            const shownLimit = args.limit ?? "default";
            let text = theme.fg("toolTitle", theme.bold("colgrep"));
            if (shownPattern)
                text += ` ${theme.fg("accent", `/${shownPattern}/`)}`;
            text += theme.fg("muted", ` in ${shownPath} limit ${shownLimit}`);
            return new pi_tui_1.Text(text, 0, 0);
        },
        renderResult(result, { expanded, isPartial }, theme) {
            if (isPartial)
                return new pi_tui_1.Text(theme.fg("warning", "Searching..."), 0, 0);
            const details = result.details;
            const hitCount = typeof details?.hitCount === "number" ? details.hitCount : undefined;
            const headline = hitCount === 0 ? "No matches found" : hitCount ? `${hitCount} matches` : "colgrep complete";
            if (!expanded) {
                return new pi_tui_1.Text(`${theme.fg(hitCount && hitCount > 0 ? "success" : "muted", headline)} ${theme.fg("dim", "(ctrl+o to expand)")}`, 0, 0);
            }
            let text = theme.fg(hitCount && hitCount > 0 ? "success" : "muted", headline);
            if (details?.commandLine)
                text += `\n${theme.fg("dim", details.commandLine)}`;
            if (result.content?.[0]?.type === "text")
                text += `\n${theme.fg("muted", result.content[0].text)}`;
            return new pi_tui_1.Text(text, 0, 0);
        },
        async execute(_toolCallId, params, signal, _onUpdate, ctx) {
            if (!colgrepAvailable) {
                throw new Error("colgrep is not available in PATH. Install it first: https://github.com/lightonai/next-plaid/tree/main/colgrep");
            }
            await ensureLateOnModel();
            const searchPath = params.path ? ((0, node_path_1.isAbsolute)(params.path) ? params.path : (0, node_path_1.resolve)(ctx.cwd, params.path)) : ctx.cwd;
            const args = ["--json"];
            if (params.limit && params.limit > 0)
                args.push("-k", String(params.limit));
            if (params.context !== undefined && params.context >= 0)
                args.push("-n", String(params.context));
            if (params.glob)
                args.push("--include", params.glob);
            let query = (params.query ?? "").trim();
            let regex = (params.regex ?? "").trim();
            if (!query && typeof params.pattern === "string") {
                const pattern = params.pattern.trim();
                if (params.literal || params.ignoreCase || looksLikeRegex(pattern))
                    regex = pattern;
                else
                    query = pattern;
            }
            if (!query && !regex) {
                throw new Error("colgrep requires at least one of: query, regex, or pattern");
            }
            if (regex && params.ignoreCase && !params.literal) {
                regex = `(?i:${regex})`;
            }
            if (regex) {
                args.push("-e", regex);
                if (params.literal)
                    args.push("-F");
            }
            if (query)
                args.push(query);
            args.push(searchPath);
            const commandLine = `colgrep ${args.map(quoteArg).join(" ")}`;
            const result = await pi.exec("colgrep", args, {
                signal,
                cwd: ctx.cwd,
                timeout: 2 * 60 * 1000,
            });
            if (result.code !== 0) {
                throw new Error(result.stderr || result.stdout || "colgrep command failed");
            }
            let outputText;
            let hitCount = 0;
            try {
                const formatted = formatJsonResults(result.stdout, ctx.cwd);
                outputText = formatted.text;
                hitCount = formatted.hitCount;
            }
            catch {
                outputText = result.stdout.trim() || "No matches found.";
            }
            const truncation = (0, pi_coding_agent_1.truncateHead)(outputText, {
                maxLines: pi_coding_agent_1.DEFAULT_MAX_LINES,
                maxBytes: pi_coding_agent_1.DEFAULT_MAX_BYTES,
            });
            let text = truncation.content;
            let fullOutputPath;
            if (truncation.truncated) {
                const tempDir = (0, node_fs_1.mkdtempSync)((0, node_path_1.join)((0, node_os_1.tmpdir)(), "pi-colgrep-"));
                fullOutputPath = (0, node_path_1.join)(tempDir, "colgrep-output.txt");
                (0, node_fs_1.writeFileSync)(fullOutputPath, outputText, "utf-8");
                text += `\n\n[Output truncated: ${truncation.outputLines}/${truncation.totalLines} lines (${(0, pi_coding_agent_1.formatSize)(truncation.outputBytes)}/${(0, pi_coding_agent_1.formatSize)(truncation.totalBytes)}). Full output: ${fullOutputPath}]`;
            }
            return {
                content: [{ type: "text", text }],
                details: {
                    truncation,
                    fullOutputPath,
                    backend: "colgrep",
                    hitCount,
                    commandLine,
                    path: searchPath,
                    query,
                    regex,
                },
            };
        },
    });
}
