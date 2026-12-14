export interface TerminalInputOptions {
    prompt: string;
    onInterrupt: () => Promise<void> | void;
}
export interface TerminalInput extends AsyncIterable<string> {
    readonly interrupted: boolean;
    close(): void;
}
/**
 * Zero-dependency async-iterable terminal prompt.
 * Supports interactive TTY (with Ctrl+C / SIGTERM graceful shutdown) and piped stdin.
 */
export declare function createTerminalInput({ prompt, onInterrupt }: TerminalInputOptions): TerminalInput;
