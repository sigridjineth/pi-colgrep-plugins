"use strict";
/**
 * ColGREP Semantic Code Search Extension for Pi
 *
 * Provides semantic code search using ColGREP with late-interaction ColBERT embeddings.
 * Use this when grep/ripgrep pattern matching isn't finding what you need.
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = colGrepExtension;
const pi_ai_1 = require("@mariozechner/pi-ai");
const pi_coding_agent_1 = require("@mariozechner/pi-coding-agent");
// Track index status
let indexReady = false;
let indexCheckDone = false;
async function checkColGrepInstalled() {
    try {
        const { execSync } = await import("child_process");
        execSync("which colgrep", { stdio: "pipe" });
        return true;
    }
    catch {
        return false;
    }
}
async function checkIndexStatus(cwd) {
    try {
        const { execSync } = await import("child_process");
        const result = execSync("colgrep status", { cwd, encoding: "utf-8", stdio: "pipe" });
        if (result.includes("Index:") || result.includes("Functions indexed") || result.includes("indexed")) {
            return { ready: true, message: "Index is ready" };
        }
        return { ready: false, message: "Index not built yet. First query will take 30-90s to build." };
    }
    catch {
        return { ready: false, message: "Index status unknown. First query may take 30-90s." };
    }
}
async function runColGrep(params, cwd) {
    const { execFileSync } = await import("child_process");
    const args = [];
    if (params.limit) {
        args.push("-k", String(params.limit));
    }
    if (params.pattern) {
        args.push("-e", params.pattern);
    }
    if (params.include) {
        args.push("--include", params.include);
    }
    args.push(params.query);
    if (params.path) {
        args.push(params.path);
    }
    try {
        const output = execFileSync("colgrep", args, {
            cwd,
            encoding: "utf-8",
            timeout: 120000,
            maxBuffer: 10 * 1024 * 1024,
        });
        indexReady = true;
        return output;
    }
    catch (error) {
        const err = error;
        if (err.status === 1 && err.stdout) {
            return err.stdout;
        }
        throw new Error(`ColGREP failed: ${err.message || 'Unknown error'}`);
    }
}
// Use type assertion to bypass TypeBox version mismatch
const semanticSearchTool = (0, pi_coding_agent_1.defineTool)({
    name: "semantic_search",
    label: "Semantic Search",
    description: `Semantic code search using ColGREP with late-interaction ColBERT embeddings.

Use this when:
- You need to find code by meaning, not just text patterns
- grep/ripgrep isn't finding what you need
- You want to search for "functions that handle authentication" or "error handling for network requests"

Note: First query takes 30-90s to load the model and build the index. Subsequent queries are fast.`,
    parameters: pi_ai_1.Type.Object({
        query: pi_ai_1.Type.String({ description: "Natural language query for semantic code search" }),
        pattern: pi_ai_1.Type.Optional(pi_ai_1.Type.String({ description: "Regex pattern to filter results (optional)" })),
        path: pi_ai_1.Type.Optional(pi_ai_1.Type.String({ description: "Directory to search in (default: current working directory)" })),
        include: pi_ai_1.Type.Optional(pi_ai_1.Type.String({ description: "File glob pattern to include (e.g., '*.ts', '*.py')" })),
        limit: pi_ai_1.Type.Optional(pi_ai_1.Type.Number({ description: "Maximum number of results to return (default: 10)", default: 10 })),
    }), // Type assertion to bypass TypeBox [Kind] symbol mismatch
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
        const input = params;
        const installed = await checkColGrepInstalled();
        if (!installed) {
            return {
                content: [{ type: "text", text: "ColGREP is not installed. Install with Homebrew (`brew install lightonai/tap/colgrep`) or the official shell installer from the LightOn AI ColGREP releases." }],
                details: { query: input.query, indexReady: false, installed: false },
            };
        }
        const cwd = process.cwd();
        if (!indexCheckDone) {
            const status = await checkIndexStatus(cwd);
            indexCheckDone = true;
            indexReady = status.ready;
            if (!status.ready) {
                console.log(`[ColGREP] ${status.message}`);
            }
        }
        const output = await runColGrep(input, cwd);
        return {
            content: [{ type: "text", text: output }],
            details: { query: input.query, indexReady },
        };
    },
});
function colGrepExtension(api) {
    api.registerTool(semanticSearchTool);
    api.on("tool_call", async (event) => {
        if (event.toolName === "grep") {
            const grepEvent = event;
            const query = grepEvent.input?.pattern || "";
            if (query.length > 20 || query.includes(" ")) {
                console.log(`[ColGREP] Tip: For natural language queries like "${query.slice(0, 30)}...", try semantic_search tool instead.`);
            }
        }
    });
    api.on("session_start", async () => {
        const installed = await checkColGrepInstalled();
        if (installed) {
            const status = await checkIndexStatus(process.cwd());
            console.log(`[ColGREP] Semantic search available. ${status.message}`);
        }
    });
}
