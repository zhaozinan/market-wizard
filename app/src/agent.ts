import { createModels } from "@earendil-works/pi-ai/models";
import { openaiProvider } from "@earendil-works/pi-ai/providers/openai";
import {
  createRegistry,
  defineExtension,
  Harness,
  type ModelRef,
  section,
} from "@earendil-works/pi-durable";
import { openNodeSqliteStorage } from "@earendil-works/pi-durable/storage/sqlite/node";
import { type ChatSupport, ctx } from "./chat-support.js";
import { llamaProvider } from "./llama-provider.js";
import { VisionExtension } from "./tools.js";
import { MarketExtension } from "./market-tools.js";
import { CodingTools } from "@earendil-works/pi-durable/tools";
import path from "node:path";

const SystemPromptExtension = defineExtension({
  name: "system_prompt",
  sections: [
    section(
      "preamble",
      () =>
        "You are a helpful AI assistant with access to local filesystem tools (read, write, edit, bash) and vision tools. Do not claim you lack access to local files. You can convert PDFs to images and analyze them to extract markdown. Always use the tools when asked to process a PDF. When asked a question about a processed PDF, use the search_knowledge tool to find the answer in the external database.",
      { tag: false },
    ),
  ],
});

function configureModels(): { models: ReturnType<typeof createModels>; model: ModelRef } {
  const models = createModels();

  if (process.env.LLAMA_BASE_URL) {
    const local = llamaProvider({
      baseUrl: process.env.LLAMA_BASE_URL,
      apiKey: process.env.LLAMA_API_KEY,
      modelId: process.env.LLAMA_MODEL,
    });
    models.setProvider(local);
    // console.log('llama base url: model:');
    return {
      models,
      model: { provider: local.id, modelId: local.getModels()[0].id },
    };
  }

  if (process.env.OPENAI_MODEL) {
    if (!process.env.OPENAI_API_KEY) {
      throw new Error("Set OPENAI_API_KEY to use OPENAI_MODEL.");
    }
    models.setProvider(openaiProvider());
    // console.log('openai model:');
    return {
      models,
      model: { provider: "openai", modelId: process.env.OPENAI_MODEL },
    };
  }

  // Default: local Ollama
  const local = llamaProvider({
      id: "ollama",
      name: "Ollama",
      baseUrl: process.env.OLLAMA_BASE_URL,
      apiKey: process.env.OLLAMA_API_KEY,
      modelId: process.env.OLLAMA_MODEL,
      modelName: process.env.OLLAMA_MODEL_NAME,
    });
  
  models.setProvider(local);
  // console.log('default model:', local);
  return {
    models,
    model: { provider: local.id, modelId: local.getModels()[0].id },
  };
}

export async function setupAgent(
  ui: ChatSupport,
): Promise<{ storage: any; harness: any; root: any; model: ModelRef; context: any }> {
  const { models, model } = configureModels();
  // console.log('DEBUG: model:', model);
  const registry = createRegistry();
  registry.install(CodingTools);
  registry.install(VisionExtension);
  registry.install(MarketExtension);
  registry.install(SystemPromptExtension);

  const storage = await openNodeSqliteStorage(ui.databasePath);
  try {
    const harness = await Harness.open(
      storage,
      {
        models,
        registry,
        env: ({ cwd }) => ui.environmentFor(cwd),
        onReport: (report) => ui.reportError(report),
      },
      ctx,
    );
    ui.attach(harness, { model });

    const projectRoot = path.resolve(process.cwd(), "..");
    const root = await harness.root(ctx, {
      agent: { model, cwd: projectRoot },
    });

    return { storage, harness, root, model, context: ctx };
  } catch (error) {
    await storage.close(ctx);
    throw error;
  }
}
