export interface LlamaProviderOptions {
    baseUrl?: string;
    apiKey?: string;
    id?: string;
    name?: string;
    modelId?: string;
    modelName?: string;
    contextWindow?: number;
    maxTokens?: number;
}
/**
 * OpenAI-compatible provider for a local llama.cpp server (llama-server).
 */
export declare function llamaProvider({ baseUrl, apiKey, id, name, modelId, modelName, contextWindow, maxTokens, }: LlamaProviderOptions): import("@earendil-works/pi-ai/models").Provider<"openai-completions">;
