export type CliRole = "storage" | "workflow" | "muted" | "warning" | "error" | "agent" | "prompt" | "heading";
export type CliStyler = (role: CliRole, text: string) => string;
export interface CliStyleOptions {
    stream?: NodeJS.WriteStream;
    env?: NodeJS.ProcessEnv;
}
/** Lightweight ANSI palette with NO_COLOR / FORCE_COLOR / TTY detection. */
export declare function createCliStyle(options?: CliStyleOptions): CliStyler;
