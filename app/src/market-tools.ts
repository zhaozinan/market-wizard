import { execFile } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { promisify } from "node:util";
import { defineExtension, defineTool } from "@earendil-works/pi-durable";
import { num, obj, opt, str } from "@earendil-works/pi-schema";

const execFileAsync = promisify(execFile);

const projectRoot = path.resolve(process.cwd(), "..");
const venvPython = path.join(projectRoot, ".venv", "bin", "python");
const pythonBin = process.env.PYTHON_BIN ?? (fs.existsSync(venvPython) ? venvPython : "python3");
const marketCliScript = path.join(projectRoot, "src", "market", "cli.py");

async function runMarketCli(cliArgs: string[]): Promise<string> {
  const { stdout } = await execFileAsync(pythonBin, [marketCliScript, ...cliArgs], {
    cwd: projectRoot,
    maxBuffer: 10 * 1024 * 1024,
  });
  return stdout.trim();
}

function formatError(prefix: string, error: unknown): string {
  const err = error as { stderr?: string; message?: string };
  return `${prefix}: ${err.stderr?.trim() || err.message || String(error)}`;
}

export const ingestStockData = defineTool({
  name: "ingest_stock_data",
  description: "Fetch historical OHLCV stock price data from yfinance and cache it in the local SQLite market database.",
  parameters: obj({
    symbol: str({ description: "Ticker symbol (e.g. AAPL, SPY, NVDA, BTC-USD)" }),
    period: opt(str({ description: "Lookback period for yfinance (default: 1y; e.g. 6mo, 1y, 2y, 5y)" })),
    interval: opt(str({ description: "Bar interval (default: 1d; e.g. 1d, 1wk, 1h)" })),
  }),
  execute: async (args) => {
    try {
      const cliArgs = ["ingest", "--symbol", args.symbol];
      if (args.period) cliArgs.push("--period", args.period);
      if (args.interval) cliArgs.push("--interval", args.interval);
      const stdout = await runMarketCli(cliArgs);
      return { output: [{ type: "text", text: stdout }] };
    } catch (error) {
      return { output: [{ type: "text", text: formatError("Failed to ingest stock data", error) }], isError: true };
    }
  },
});

export const analyzeElliottImpulse = defineTool({
  name: "analyze_elliott_impulse",
  description:
    "Run an Elliott Wave 1-2-3-4-5 impulse study with cardinal rule validation and Fibonacci retracement/extension checks on cached stock data.",
  parameters: obj({
    symbol: str({ description: "Ticker symbol (must be ingested first)" }),
    interval: opt(str({ description: "Bar interval (default: 1d)" })),
    threshold_pct: opt(num({ description: "ZigZag reversal threshold in percent (default: 5.0)" })),
    limit: opt(num({ description: "Max recent bars to analyze (default: 250)" })),
  }),
  execute: async (args) => {
    try {
      const cliArgs = ["elliott", "--symbol", args.symbol];
      if (args.interval) cliArgs.push("--interval", args.interval);
      if (args.threshold_pct !== undefined) cliArgs.push("--threshold", String(args.threshold_pct));
      if (args.limit !== undefined) cliArgs.push("--limit", String(Math.trunc(args.limit)));
      const stdout = await runMarketCli(cliArgs);
      return { output: [{ type: "text", text: stdout }] };
    } catch (error) {
      return {
        output: [{ type: "text", text: formatError("Elliott Wave analysis failed", error) }],
        isError: true,
      };
    }
  },
});

export const generateElliottChart = defineTool({
  name: "generate_elliott_chart",
  description:
    "Generate a candlestick PNG chart overlaid with ZigZag pivots, Elliott Wave (0)-(5) impulse labels, and Fibonacci extension targets.",
  parameters: obj({
    symbol: str({ description: "Ticker symbol (must be ingested first)" }),
    interval: opt(str({ description: "Bar interval (default: 1d)" })),
    threshold_pct: opt(num({ description: "ZigZag reversal threshold in percent (default: 5.0)" })),
    limit: opt(num({ description: "Max recent bars to plot (default: 250)" })),
    output_path: opt(str({ description: "Optional custom PNG output path" })),
  }),
  execute: async (args) => {
    try {
      const cliArgs = ["chart", "--symbol", args.symbol];
      if (args.interval) cliArgs.push("--interval", args.interval);
      if (args.threshold_pct !== undefined) cliArgs.push("--threshold", String(args.threshold_pct));
      if (args.limit !== undefined) cliArgs.push("--limit", String(Math.trunc(args.limit)));
      if (args.output_path) cliArgs.push("--output", args.output_path);
      const stdout = await runMarketCli(cliArgs);
      return { output: [{ type: "text", text: stdout }] };
    } catch (error) {
      return {
        output: [{ type: "text", text: formatError("Chart generation failed", error) }],
        isError: true,
      };
    }
  },
});

export const MarketExtension = defineExtension({
  name: "market_tools",
  tools: [ingestStockData, analyzeElliottImpulse, generateElliottChart],
});
