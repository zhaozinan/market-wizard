import { createInterface, type Interface } from "node:readline/promises";

export interface TerminalInputOptions {
  prompt: string;
  onInterrupt: () => Promise<void> | void;
}

export interface TerminalInput extends AsyncIterable<string> {
  readonly interrupted: boolean;
  close(): void;
}

function isAbortOrCloseError(error: unknown): boolean {
  if (!(error instanceof Error)) return false;
  const code = (error as NodeJS.ErrnoException).code;
  return error.name === "AbortError" || code === "ABORT_ERR" || code === "ERR_USE_AFTER_CLOSE";
}

/**
 * Zero-dependency async-iterable terminal prompt.
 * Supports interactive TTY (with Ctrl+C / SIGTERM graceful shutdown) and piped stdin.
 */
export function createTerminalInput({ prompt, onInterrupt }: TerminalInputOptions): TerminalInput {
  const controller = new AbortController();
  let rl: Interface | undefined;
  let interrupted = false;
  let closed = false;
  let shutdown: Promise<void> | undefined;

  function interrupt(): void {
    if (interrupted) return;
    interrupted = true;
    controller.abort();
    rl?.close();
    shutdown = Promise.resolve()
      .then(() => onInterrupt())
      .catch((error: unknown) => {
        console.error(error instanceof Error ? error.message : String(error));
      });
  }

  function close(): void {
    if (closed) return;
    closed = true;
    process.removeListener("SIGINT", interrupt);
    process.removeListener("SIGTERM", interrupt);
    controller.abort();
    rl?.close();
  }

  process.once("SIGINT", interrupt);
  process.once("SIGTERM", interrupt);

  return {
    get interrupted(): boolean {
      return interrupted;
    },
    close,
    async *[Symbol.asyncIterator](): AsyncGenerator<string, void, undefined> {
      const isTTY = Boolean(process.stdin.isTTY && process.stdout.isTTY);
      try {
        if (isTTY) {
          rl = createInterface({ input: process.stdin, output: process.stdout, terminal: true });
          rl.once("SIGINT", interrupt);
          let eof = false;
          rl.once("close", () => {
            eof = true;
          });

          while (!interrupted && !closed && !eof) {
            const line = await rl.question(`${prompt} `, { signal: controller.signal });
            yield line;
          }
        } else {
          rl = createInterface({ input: process.stdin, terminal: false });
          process.stdout.write(`${prompt} `);
          for await (const line of rl) {
            if (interrupted || closed) break;
            yield line;
            process.stdout.write(`${prompt} `);
          }
        }
      } catch (error) {
        if (!interrupted && !isAbortOrCloseError(error)) {
          throw error;
        }
      } finally {
        close();
        await shutdown;
      }
    },
  };
}
