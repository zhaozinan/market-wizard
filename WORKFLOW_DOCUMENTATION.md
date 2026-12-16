# Market Wizard Workflow Documentation

## 📋 Overview

**Market Wizard** is a persistent state framework application for processing and analyzing stock market trading books, performing market analysis, and generating investment recommendations. Built on top of [Pi Durable](https://github.com/earendil-works/pi-durable) with local Ollama integration for vision-based PDF processing.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Market Wizard                            │
│  ┌─────────────────┬─────────────────┬───────────────────┐   │
│  │   Phase 1:      │   Phase 2:      │     Phase 3+:     │   │
│  │ Vision PoC      │ Ingestion       │    Analysis API   │   │
│  └─────────────────┴─────────────────┴───────────────────┘   │
│         ▲              ▲              ▲                        │
│         │              │              │                        │
│  ┌──────┴──────────────┴──────────────┴──────────────────┐    │
│  │                      Persistence Layer                  │    │
│  │           MemoryStorage (Pi Durable)                    │    │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘

Project Structure:
market-wizard/
├── app/                          # TypeScript runtime application
│   ├── src/
│   │   ├── agent.ts             # Agent setup with Pi Durable
│   │   ├── main.ts              # CLI entry point
│   │   ├── tools.ts             # Vision tools definition
│   │   └── workflows/           # Workflow definitions (future)
│   ├── scripts/                 # Build scripts
│   ├── dist/                    # Built TypeScript output
│   └── package.json             # NPM dependencies
├── data/                         # Data storage
│   └── knowledge/               # External SQLite knowledge database
│       └── knowledge.db         # Vision LLM extraction results
├── src/                         # Python backend scripts
│   ├── models/                  # LLM integrations (Ollama)
│   │   └── local_llm_interface.py
│   ├── processors/              # PDF/image processing
│   │   ├── pdf_to_images.py     # PDF converter
│   │   ├── process_image_vision.py  # Image analysis
│   │   ├── vision_llm_tester.py # Vision testing & comparison
│   │   └── knowledge_db.py      # SQLite knowledge store
│   ├── analyzers/               # Stock analysis (Phase 2+)
│   ├── charts/                  # Chart generation (Phase 2+)
│   ├── reports/                 # Report generation (Phase 2+)
│   ├── services/                # API endpoints (Phase 3+)
│   └── wrappers/                # Integration helpers
├── books/                       # Input PDFs
├── processed_books/             # Converted PNG images
├── input/                       # Additional input files
├── reports/                     # Generated reports
├── charts/                      # Generated charts
└── config.yaml                  # Configuration
```

---

## 🔧 Available Tools

The application provides three main tools for processing trading books. These are defined in `app/src/tools.ts` using Pi Durable's tool system:

### 1. `convert_pdf_to_images`
Converts a PDF file to individual PNG images for vision model processing.

**Python script:** `src/processors/pdf_to_images.py`

**Parameters:**
- `pdf_path` (string): Path to the PDF file

**Usage in CLI:**
```typescript
await root.submit({ 
    type: "input", 
    content: "convert pdf to images: books/sample.pdf" 
}, context);
```

---

### 2. `analyze_image`
Analyzes an image using the local Vision LLM (qwen3.5:9b) to extract markdown text and saves it to the external SQLite knowledge database.

**Python scripts:** `src/processors/process_image_vision.py` and `src/processors/knowledge_db.py`

**Parameters:**
- `image_path` (string): Path to the image file

**Usage in CLI:**
```typescript
await root.submit({ 
    type: "input", 
    content: "analyze image: processed_books/book_images/page_0001.png" 
}, context);
```

---

### 3. `search_knowledge`
Searches the external knowledge database for specific keywords to answer user questions about processed books.

**Python script:** `src/processors/knowledge_db.py`

**Parameters:**
- `query` (string): Keyword or phrase to search

**Usage in CLI:**
```typescript
await root.submit({ 
    type: "input", 
    content: "search knowledge: how does Mark Minervini evaluate stocks" 
}, context);
```

---

---

## 🔄 Workflow Description

### Complete Processing Pipeline

```mermaid
graph LR
    A[PDF Input] --> B(convert_pdf_to_images)
    B --> C[Image Files in processed_books/]
    C --> D{Batch Analyze?}
    D -- Yes --> E[analyze_image x N pages]
    D -- No --> E
    E --> F[SQLite Knowledge DB]
    F --> G[search_knowledge]
    G --> H[Answer Generation]

    style A fill:#e1f5fe
    style C fill:#fff3e0
    style F fill:#e8f5e9
    style G fill:#f3e5f5
```

### Sequential Processing Flow

**Step 1: Setup Agent**
- Initialize Pi Durable harness with MemoryStorage
- Create models and set provider (OpenAI or local)
- Install vision tools extension
- Configure system prompt for tool usage

**Step 2: Convert PDF**
- User asks: "convert pdf to images: [path]"
- Calls Python script: `src/processors/pdf_to_images.py`
- Converts all PDF pages to PNG format
- Saves to `processed_books/{bookname}_images/`

**Step 3: Analyze Images**
- User asks: "analyze image: [image_path]"
- Calls vision LLM via Python script (`src/processors/process_image_vision.py`)
- Extracts markdown from each image
- Saves extracted text to SQLite database
- Uses knowledge_db.py for persistence

**Step 4: Search Knowledge**
- User asks: "search knowledge: [query]"
- Queries SQLite database for matching pages
- Returns formatted results with sources

---

## 🚀 Usage Examples

### CLI Interaction

```bash
# Start the agent
npm start

# Interactive session examples:
> convert pdf to images: books/Think & Trade Like a Champion.pdf
Successfully converted PDF to images.

> analyze image: processed_books/think_trade_images/page_0001.png
Successfully extracted text and saved it to the external database.

> search knowledge: evaluation criteria for stocks
Found 5 matching pages in the database...

# Or use package.json scripts:
npm run ingest:workflow          # Run full ingestion workflow
npm run ingest:local-pdf books/sample.pdf  # Ingest specific PDF
```

### Development Testing

#### Run Vision LLM Tests (Development)
```bash
cd /home/hardworker/Documents/code/market-wizard
python phase_1_test.py --pdf books/sample.pdf
# or just test connection
python phase_1_test.py --test-connection
```

### Node.js API Usage

```javascript
import { Harness } from "@earendil-works/pi-durable";
import { setupAgent } from "./app/src/agent.js";

async function example() {
    const { harness, root, context } = await setupAgent();
    
    // Convert PDF
    const convert = await root.submit({
        type: "input",
        content: "convert pdf to images: books/sample.pdf"
    }, context);
    
    await convert.wait(context);
    
    // Search knowledge
    const result = await search_knowledge("investment strategy");
}
```

---

## 📊 Knowledge Database Schema

The external SQLite database stores extracted image content with the following structure:

- `id`: Primary key
- `source`: Original image file path
- `content`: Extracted markdown text
- `page_number`: Page number in PDF (if available)
- `timestamp`: When indexed

---

## 🛠️ Tool Integration

Tools are defined in `app/src/tools.ts` using Pi Durable's tool system:

```typescript
export const VisionExtension = defineExtension({
    name: "vision_tools",
    tools: [convertPdfToImages, analyzeImage, searchKnowledge]
});
```

Each tool is registered with:
- `name`: Tool identifier
- `description`: Human-readable description for LLM context
- `parameters`: Schema definition using Pi Schema
- `execute`: Async function handling the actual operation

---

## 🔌 Tool Integration

Tools are defined in `app/src/tools.ts` using Pi Durable's tool system:

```typescript
export const VisionExtension = defineExtension({
    name: "vision_tools",
    tools: [convertPdfToImages, analyzeImage, searchKnowledge]
});
```

Each tool is registered with:
- `name`: Tool identifier
- `description`: Human-readable description for LLM context  
- `parameters`: Schema definition using Pi Schema
- `execute`: Async function handling the actual operation (calls Python scripts)

---

## 📁 TypeScript Files in app/src/

| File | Purpose |
|------|---------|
| `agent.ts` | Agent setup with Pi Durable: model configuration, tool extensions, harness initialization |
| `main.ts` | CLI entry point: reads from terminal stdin, handles user input/output loop |
| `tools.ts` | Vision tools implementation using shell exec to call Python scripts |
| `chat-support.ts` | Terminal UI, PID lock management, conversation handling, streaming output |
| `llama-provider.ts` | Llama.cpp/Ollama OpenAI-compatible provider configuration |
| `cli-colors.ts` | CLI color styling helper for formatted console output |
| `lock.ts` | PID lock file guard for single-process safety in data directory |
| `terminal-input.ts` | Interactive terminal input with graceful shutdown (SIGINT/SIGTERM handling)

---

## 📦 Dependencies

**Node.js (app/):**
- `@earendil-works/chord`: State management context
- `@earendil-works/pi-ai`: Model creation and provider management
- `@earendil-works/pi-durable`: Durable state framework
- `@earendil-works/pi-schema`: Schema validation for tool parameters

**Python (src/):**
- PyMuPDF: PDF processing (fastest)
- pdf2image: PDF to image conversion fallback
- sqlite3: Knowledge database storage
- aiohttp: Ollama API client
- python-dotenv: Environment variable management
- PyJWT, numpy, pandas: Additional utilities

---

## 🐛 Troubleshooting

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

---

## 🔗 Vision Model Testing

For development and testing vision capabilities:

```bash
# Test connection to Ollama
python phase_1_test.py --test-connection

# Pull required models (qwen3.5:9b for vision)
ollama pull qwen3.5:9b

# Test with a PDF
python phase_1_test.py --pdf books/sample.pdf

# Run comparison tests
python phase_1_test.py --pdf sample.pdf
```

The `phase_1_test.py` script in the root directory is a development/testing tool that:
- Tests Ollama connection
- Pulls required vision models
- Converts PDFs to images
- Tests Vision LLM extraction capabilities
- Compares different approaches

---

## 📝 Roadmap

- [ ] **Phase 2**: Implement batch image analysis for entire books
- [ ] **Phase 3**: Add stock analysis tools (valuation, technical indicators)
- [ ] **Phase 4**: Generate investment reports and recommendations
- [ ] **Phase 5**: Deploy as API service with web UI

---

## 🔗 Related Documentation

- [Pi Durable Docs](https://github.com/earendil-works/pi-durable)
- [Pi AI Models](https://github.com/earendil-works/pi-ai)
- [Ollama Documentation](https://ollama.ai/)

---

*Last Updated: 2024-12-13*
