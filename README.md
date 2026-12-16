# Market Wizard - Durable Ingestion Pipeline

## Overview

**Market Wizard** is a persistent state framework application for processing and analyzing stock market trading books, performing market analysis, and generating investment recommendations. Built on top of [Pi Durable](https://github.com/earendil-works/pi-durable) with local Ollama integration for vision-based PDF processing.

## Quick Start

### Prerequisites
- Node.js >= 24.0.0 (v24 recommended via NVM)
- npm >= 8.0.0
- Python 3.9+ with venv

### Setup Steps

1. **Install Python dependencies:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Start the agent:**
   ```bash
   cd /home/hardworker/Documents/code/market-wizard/app
   npm run start
   ```

3. **Interactive session examples:**
   ```bash
   > convert pdf to images: books/sample.pdf
   > analyze image: processed_books/sample_images/page_0001.png
   > search knowledge: evaluation criteria for stocks
   ```

## Running the Project

### Option 1: Build and run (recommended)
```bash
cd /home/hardworker/Documents/code/market-wizard/app
npm run build && npm run start
```

### Option 2: Run if already built
```bash
cd /home/hardworker/Documents/code/market-wizard/app
npm run start
```

## Scripts Available

| Command | Description |
|---------|-------------|
| `npm run build` | Build TypeScript to JavaScript in dist/ |
| `npm run clean` | Remove dist/ and node_modules/ |
| `npm run start` | Start the AI agent workflow |
| `npm run test` | Run tests (requires ts-node) |
| `npm run test:connection` | Test Python activity connection |

## Project Structure

```
market-wizard/
├── app/                          # TypeScript Runtime (Pi Durable)
│   ├── node_modules/             # ✅ npm packages
│   ├── dist/                     # Build output
│   └── src/*.ts                  # TypeScript source files
├── data/                         # Data storage
│   └── knowledge/                # External SQLite knowledge database
│       └── knowledge.db          # Vision LLM extraction results
├── src/                          # Python Backend Scripts
│   ├── processors/               # PDF/image processing
│   ├── models/                   # LLM integrations
│   ├── analyzers/, charts/, reports/, services/  # Future features
├── .env/                         # ✅ Python virtual environment
│   └── bin/activate
├── requirements.txt              # Python dependencies ONLY
├── app/package.json              # NPM dependencies (pi-durable, pi-ai)
└── Documentation:
    ├── README.md                 # Project overview
    ├── WORKFLOW_DOCUMENTATION.md # Architecture docs
    └── BUG_FIXES_SUMMARY.md      # Bug tracking

```
market-wizard/
├── app/                          # TypeScript runtime application
│   ├── src/                      # Source TypeScript files
│   │   ├── agent.ts              # Agent setup with Pi Durable (model config, tool extensions)
│   │   ├── main.ts               # CLI entry point for terminal interaction
│   │   ├── tools.ts              # Vision tools: convert_pdf_to_images, analyze_image, search_knowledge
│   │   ├── chat-support.ts       # Terminal UI, lock management, conversation handling
│   │   ├── llama-provider.ts     # Llama.cpp/Ollama provider configuration
│   │   ├── cli-colors.ts         # CLI color styling helper
│   │   ├── lock.ts               # PID lock file for single-process safety
│   │   └── terminal-input.ts     # Interactive terminal input with graceful shutdown
│   ├── scripts/                  # Build/run scripts (future)
│   ├── dist/                     # Compiled JavaScript output
│   └── package.json              # NPM dependencies: pi-durable, pi-ai, chord
├── data/                         # Data storage
│   └── knowledge/                # External SQLite knowledge database
│       └── knowledge.db          # Vision LLM extraction results
├── src/                          # Python backend/scripts
│   ├── models/                   # LLM integrations (Ollama)
│   │   └── local_llm_interface.py
│   ├── processors/               # PDF/image processing
│   │   ├── pdf_to_images.py      # PDF converter to PNG images
│   │   ├── process_image_vision.py  # Image analysis with Vision LLM
│   │   ├── vision_llm_tester.py  # Vision testing & comparison (moved from root)
│   │   └── knowledge_db.py       # SQLite knowledge store operations
│   ├── analyzers/                # Stock analysis tools (Phase 2+)
│   ├── charts/                   # Chart generation (Phase 2+)
│   ├── reports/                  # Report generation (Phase 2+)
│   ├── services/                 # API endpoints (Phase 3+)
│   └── wrappers/                 # Integration helpers
├── books/                        # Input PDFs
├── processed_books/              # Converted PNG images
├── input/                        # Additional input files
├── reports/                      # Generated reports
├── charts/                       # Generated charts
├── config.yaml                   # Configuration (if needed)
├── .env                          # Environment variables
├── activate-nvm.sh              # Node v24 activation script
└── problem-definition.txt        # Project requirements & goals
```

## Available Tools

Available Tools:
----------------
1. convert_pdf_to_images - Converts PDF to individual PNG images for vision processing
2. analyze_image          - Analyzes image using Vision LLM (qwen3.5:9b) and saves to SQLite
3. search_knowledge       - Searches external knowledge database for relevant pages

Usage Examples:
---------------
# Convert PDF to images
> convert pdf to images: books/Think & Trade Like a Champion.pdf

# Analyze extracted images  
> analyze image: processed_books/think_trade_images/page_0001.png

# Search for knowledge
> search knowledge: how does Mark Minervini evaluate stocks
```

## Configuration

Edit the root `.env` file to configure:
- `OLLAMA_BASE_URL` - Your OLLAMA instance URL (default: http://localhost:11434)
- Other environment variables as needed

## Requirements Files

| File | Purpose |
|------|---------|
| `requirements.txt` | **Python dependencies only** (aiohttp, pymupdf, etc.) - NO pi-durable! |
| `requirements_phase1.txt` | ❌ Deprecated - removed in Phase 2 |
| `app/package.json` | **NPM dependencies** - includes @earendil-works/pi-durable |

### Install Steps:

```bash
# Step 1: Install Python dependencies
cd /home/hardworker/Documents/code/market-wizard
python3 -m venv .env    # Creates virtual environment
source .env/bin/activate
pip install -r requirements.txt

# Step 2: Install TypeScript/NPM packages (Pi Durable)
cd app
npm install   # Installs pi-durable, pi-ai, chord
npm run build

# Step 3: Run tests and start
cd ..
python phase_1_test.py --test-connection    # Verify Python side
cd app
npm start                                    # Start TypeScript agent
```

- The root `package.json` is minimal (only has dotenv dependency)
- All actual application code lives in `app/`
- TypeScript compilation output goes to `dist/`
- The app starts an interactive CLI agent that reads from stdin
- Use `activate-nvm.sh` to ensure consistent Node.js v24 version

## Available Models (Local Ollama)

- **qwen3.5:9b** - Vision model for document understanding and text extraction
- **muse-glimmer/glimmer** - For text-only processing
- Other models available via Ollama

## Troubleshooting

### Agent fails to answer queries
This is expected in some Pi harness versions. The agent cannot introspect about its tools directly. Provide specific commands instead of asking "what tools do you have".

### Ollama connection issues
Ensure Ollama service is running:
```bash
ollama serve
ollama list  # Verify models are installed
```

### PDF conversion errors
Check that PyMuPDF and pdf2image dependencies are installed in the Python environment.

## Phase Roadmap

- [x] **Phase 1**: Vision Proof of Concept - PDF to images + Vision LLM extraction ✓
- [ ] **Phase 2**: Batch image analysis for entire books
- [ ] **Phase 3**: Add stock analysis tools (valuation, technical indicators)
- [ ] **Phase 4**: Generate investment reports and recommendations
- [ ] **Phase 5**: Deploy as API service with web UI

## Related Documentation

- [Pi Durable Docs](https://github.com/earendil-works/pi-durable)
- [Pi AI Models](https://github.com/earendil-works/pi-ai)
- [Ollama Documentation](https://ollama.ai/)

---

*Last Updated: 2024-12-13*
