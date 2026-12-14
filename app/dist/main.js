import { randomUUID } from "node:crypto";
import { setupAgent } from "./agent.js";
import { createChatSupport } from "./chat-support.js";
const EXIT_COMMANDS = new Set(["/quit", "exit", "quit"]);
async function main() {
    const ui = await createChatSupport("durable-agent");
    let storage;
    let harness;
    try {
        const agent = await setupAgent(ui);
        storage = agent.storage;
        harness = agent.harness;
        const { root, context } = agent;
        await ui.printSetup(root, "SQLite-backed durable conversation · Live tool calls enabled.");
        const terminal = ui.terminal;
        if (!terminal) {
            throw new Error("Terminal input failed to initialize.");
        }
        for await (const line of terminal) {
            const text = line.trim();
            if (EXIT_COMMANDS.has(text.toLowerCase()))
                break;
            if (!text)
                continue;
            try {
                const submission = await root.submit({ type: "input", content: text, requestId: randomUUID() }, context);
                await ui.printAnswer(root, await submission.wait(context));
            }
            catch (err) {
                if (terminal.interrupted)
                    break;
                console.error("Error during submission:", err);
            }
        }
    }
    catch (error) {
        if (!ui.terminal?.interrupted)
            throw error;
    }
    finally {
        await ui.close({ harness, storage });
    }
}
main().catch((err) => {
    console.error(err);
    process.exitCode = 1;
});
//# sourceMappingURL=main.js.map