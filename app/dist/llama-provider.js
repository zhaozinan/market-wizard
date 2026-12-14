import { openAICompletionsApi } from "@earendil-works/pi-ai/api/openai-completions.lazy";
import { createProvider } from "@earendil-works/pi-ai/models";
/**
 * OpenAI-compatible provider for a local llama.cpp server (llama-server).
 */
export function llamaProvider({ baseUrl = "http://localhost:11434/v1", apiKey, id = "llamacpp", name = "llama.cpp", modelId = "deepseek-r1:14b", modelName = "Qwen3.5 9B (llama.cpp)", contextWindow = 16384, maxTokens = 2048, }) {
    const server = baseUrl.replace(/\/+$/, "");
    const endpoint = server.endsWith("/v1") ? server : `${server}/v1`;
    return createProvider({
        id,
        name,
        baseUrl: endpoint,
        auth: {
            apiKey: {
                name,
                resolve: async () => ({ auth: { apiKey: apiKey || "local" } }),
            },
        },
        api: openAICompletionsApi(),
        models: [
            {
                id: modelId,
                name: modelName,
                api: "openai-completions",
                provider: id,
                baseUrl: endpoint,
                reasoning: false,
                input: ["text"],
                contextWindow,
                maxTokens,
                cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0 },
                compat: {
                    maxTokensField: "max_tokens",
                    supportsStore: false,
                    supportsDeveloperRole: false,
                    supportsReasoningEffort: false,
                },
            },
        ],
    });
}
//# sourceMappingURL=llama-provider.js.map