export type CliRole =
  | "storage"
  | "workflow"
  | "muted"
  | "warning"
  | "error"
  | "agent"
  | "prompt"
  | "heading";

export type CliStyler = (role: CliRole, text: string) => string;

export interface CliStyleOptions {
  stream?: NodeJS.WriteStream;
  env?: NodeJS.ProcessEnv;
}

const ANSI_CODES: Record<CliRole, string> = {
  storage: "90",
  workflow: "36",
  muted: "90",
  warning: "33",
  error: "1;31",
  agent: "1;32",
  prompt: "1;36",
  heading: "1",
};

/** Lightweight ANSI palette with NO_COLOR / FORCE_COLOR / TTY detection. */
export function createCliStyle(options: CliStyleOptions = {}): CliStyler {
  const { stream = process.stdout, env = process.env } = options;
  const enabled =
    env.NO_COLOR !== undefined || env.FORCE_COLOR === "0"
      ? false
      : env.FORCE_COLOR !== undefined
        ? true
        : Boolean(stream.isTTY) && env.TERM !== "dumb";

  return (role: CliRole, text: string): string => {
    const code = ANSI_CODES[role];
    return enabled && code ? `\x1b[${code}m${text}\x1b[0m` : text;
  };
}

