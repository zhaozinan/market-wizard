import { type Conversation, type Harness, type ModelRef, type Report, type SettledSubmissionRecord, type Storage } from "@earendil-works/pi-durable";
import { NodeExecutionEnv } from "@earendil-works/pi-durable/env/node";
import { type TerminalInput } from "./terminal-input.js";
export declare const ctx: import("@earendil-works/chord/context").Context;
export interface ChatSupport {
    readonly databasePath: string;
    readonly terminal: TerminalInput | undefined;
    environmentFor(cwd?: string): NodeExecutionEnv;
    reportError(report: Report): void;
    attach(harness: Harness, configuration: {
        model: ModelRef;
    }): void;
    printSetup(chat: Conversation, description: string): Promise<void>;
    printAnswer(chat: Conversation, result: SettledSubmissionRecord): Promise<void>;
    close(resources: {
        harness?: Harness;
        storage?: Storage;
    }): Promise<void>;
}
/**
 * Shared terminal UI, data directory, PID lock, execution environments,
 * live tool-call streaming, and graceful resource cleanup.
 */
export declare function createChatSupport(dataName: string): Promise<ChatSupport>;
