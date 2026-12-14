import { mkdir } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { BACKGROUND_CONTEXT } from "@earendil-works/chord/context";
import { AssistantEntry, } from "@earendil-works/pi-durable";
import { NodeExecutionEnv } from "@earendil-works/pi-durable/env/node";
import { createCliStyle } from "./cli-colors.js";
import { acquireLock } from "./lock.js";
import { createTerminalInput } from "./terminal-input.js";
export const ctx = BACKGROUND_CONTEXT;
function extractText(content) {
    if (typeof content === "string")
        return content;
    if (!Array.isArray(content))
        return "";
    return content
        .filter((block) => block.type === "text" && typeof block.text === "string")
        .map((block) => block.text)
        .join("");
}
function extractToolCalls(content) {
    if (!Array.isArray(content))
        return [];
    return content.filter((block) => block.type === "toolCall");
}
/**
 * Shared terminal UI, data directory, PID lock, execution environments,
 * live tool-call streaming, and graceful resource cleanup.
 */
export async function createChatSupport(dataName) {
    const style = createCliStyle();
    const errorStyle = createCliStyle({ stream: process.stderr });
    const dataDirectory = `${dataName}${process.env.LLAMA_BASE_URL ? "-llama" : ""}`;
    const baseDir = dirname(fileURLToPath(import.meta.url));
    const directory = resolve(process.env.CHAT_DATA_DIR ?? join(baseDir, "..", "data", dataDirectory));
    await mkdir(directory, { recursive: true });
    const releaseLock = await acquireLock(join(directory, "runner.lock"));
    const databasePath = join(directory, "chat.sqlite");
    const environments = new Map();
    let model;
    let terminal;
    let commitObservation;
    let visibleConversation;
    let scheduled;
    const output = [];
    function flushToolCalls() {
        if (scheduled !== undefined) {
            clearImmediate(scheduled);
            scheduled = undefined;
        }
        for (const [role, text] of output.splice(0)) {
            console.log(style(role, text));
        }
    }
    return {
        databasePath,
        get terminal() {
            return terminal;
        },
        environmentFor(cwd = process.cwd()) {
            let env = environments.get(cwd);
            if (!env) {
                env = new NodeExecutionEnv({ cwd });
                environments.set(cwd, env);
            }
            return env;
        },
        reportError(report) {
            const err = report.error;
            const message = err instanceof Error ? err.message : String(err);
            console.error(errorStyle("error", `[${report.kind}] ${message}`));
        },
        attach(harness, configuration) {
            model = configuration.model;
            terminal = createTerminalInput({
                prompt: style("prompt", "you>"),
                onInterrupt: () => harness.close(ctx),
            });
            // Observe committed assistant tool calls without blocking the synchronous commit callback.
            commitObservation = harness.observeCommits({
                advance(publication) {
                    for (const change of publication.changes) {
                        if (change.type !== "entry" || change.value.conversationId !== visibleConversation) {
                            continue;
                        }
                        const messages = (change.value.model ?? []);
                        for (const message of messages) {
                            if (message.role !== "assistant")
                                continue;
                            const calls = extractToolCalls(message.content);
                            if (calls.length === 0)
                                continue;
                            const text = extractText(message.content);
                            if (text)
                                output.push(["agent", `agent> ${text}`]);
                            for (const call of calls) {
                                output.push(["workflow", `tool> ${call.name ?? "unknown"} ${JSON.stringify(call.arguments ?? {})}`]);
                            }
                        }
                    }
                    if (output.length > 0 && scheduled === undefined) {
                        scheduled = setImmediate(flushToolCalls);
                    }
                },
                end() {
                    flushToolCalls();
                },
            });
        },
        async printSetup(chat, description) {
            const agent = await chat.agent(ctx);
            if (model && agent.model && agent.model.provider !== model.provider) {
                throw new Error(`Saved chat uses ${agent.model.provider}, but ${model.provider} is configured. Restart with the saved provider or set a fresh CHAT_DATA_DIR.`);
            }
            visibleConversation = chat.id;
            const modelLabel = agent.model ? `${agent.model.provider}/${agent.model.modelId}` : "unconfigured";
            console.log(style("heading", `Conversation #${chat.id} · ${modelLabel}`));
            console.log(style("workflow", `Tools: ${agent.tools.map((t) => t.name).join(", ") || "(none)"} · cwd: ${agent.cwd ?? process.cwd()}`));
            console.log(style("storage", `SQLite: ${databasePath}`));
            console.log(style("muted", description));
            console.log(style("warning", "WARNING: tools run with your user permissions. This is NOT a sandbox."));
            console.log(style("muted", "Type a message, or /quit (or exit). Ctrl+C closes gracefully."));
        },
        async printAnswer(chat, result) {
            flushToolCalls();
            if (result.status === "done" && result.type === "input") {
                const answer = await chat.commit((tx) => tx.entry(AssistantEntry, result.answer), ctx);
                const messages = (answer?.model ?? []);
                const text = messages.map((m) => extractText(m.content)).join("");
                console.log(style("agent", "agent>"), text || "(no text)");
            }
            else if (result.status === "unanswered") {
                const detail = result.detail !== undefined ? String(result.detail) : "";
                console.log(style("error", "agent> No answer:"), result.reason, detail);
            }
            else {
                console.log(style("error", "agent> Unexpected submission result:"), result.status);
            }
        },
        async close({ harness, storage }) {
            terminal?.close();
            try {
                if (harness) {
                    await harness.close(ctx);
                }
                else if (storage) {
                    await storage.close(ctx);
                }
            }
            finally {
                commitObservation?.detach();
                flushToolCalls();
                try {
                    await Promise.all([...environments.values()].map((env) => env.cleanup(ctx)));
                }
                finally {
                    await releaseLock();
                }
            }
        },
    };
}
//# sourceMappingURL=chat-support.js.map