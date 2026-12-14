import { type ModelRef } from "@earendil-works/pi-durable";
import { type ChatSupport } from "./chat-support.js";
export declare function setupAgent(ui: ChatSupport): Promise<{
    storage: any;
    harness: any;
    root: any;
    model: ModelRef;
    context: any;
}>;
