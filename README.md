# Market Wizard - Durable Ingestion Pipeline

## Quick Start

### Prerequisites
- Node.js >= 24.0.0
- npm >= 8.0.0

### Running the Project

The actual TypeScript code is in the `app/` subdirectory.

**Option 1: Run if already built (if `dist/` exists):**
```bash
cd /home/hardworker/Documents/code/market-wizard/app
npm run start
```

**Option 2: Build first, then run:**
```bash
cd /home/hardworker/Documents/code/market-wizard/app
npm run build        # Compiles TypeScript to JavaScript in dist/
npm run start        # Runs the compiled app
```

**Option 3: One-command setup:**
```bash
cd /home/hardworker/Documents/code/market-wizard/app
npm run build && npm run start
```

## Scripts Available

| Command | Description |
|---------|-------------|
| `npm run build` | Build TypeScript to JavaScript |
| `npm run clean` | Remove dist/ and node_modules/ |
| `npm run start` | Start the AI agent workflow |
| `npm run test` | Run tests (requires ts-node) |
| `npm run test:connection` | Test Python activity connection |

## Project Structure

```
market-wizard/
├── app/                 # Main TypeScript application
│   ├── src/            # Source TypeScript files
│   │   ├── agent.ts    # Agent setup and logic
│   │   ├── main.ts     # Entry point
│   │   └── tools.ts    # Available tools
│   ├── dist/           # Compiled JavaScript (after build)
│   ├── tsconfig.json   # TypeScript configuration
│   └── package.json    # App dependencies
├── src/                 # Python wrappers/scripts
├── .env                # Environment variables
└── node_modules/       # Dependencies
```

## Configuration

Edit the root `.env` file to configure:
- `OLLAMA_BASE_URL` - Your OLLAMA instance URL
- Other environment variables as needed

## Notes

- The root `package.json` is minimal (only has dotenv dependency)
- All actual application code lives in `app/`
- TypeScript compilation output goes to `dist/`
- The app starts an interactive CLI agent that reads from stdin
