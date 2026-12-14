export declare const convertPdfToImages: import("@earendil-works/pi-durable").ToolRegistration<import("@earendil-works/pi-schema").Schema<{
    pdf_path: string;
}>, import("@earendil-works/chord/json").JsonValue, import("@earendil-works/chord/json").JsonValue>;
export declare const analyzeImage: import("@earendil-works/pi-durable").ToolRegistration<import("@earendil-works/pi-schema").Schema<{
    image_path: string;
}>, import("@earendil-works/chord/json").JsonValue, import("@earendil-works/chord/json").JsonValue>;
export declare const searchKnowledge: import("@earendil-works/pi-durable").ToolRegistration<import("@earendil-works/pi-schema").Schema<{
    query: string;
}>, import("@earendil-works/chord/json").JsonValue, import("@earendil-works/chord/json").JsonValue>;
export declare const VisionExtension: import("@earendil-works/pi-durable").Extension<import("@earendil-works/pi-durable").ToolRegistration<import("@earendil-works/pi-schema").Schema<{
    pdf_path: string;
}>, import("@earendil-works/chord/json").JsonValue, import("@earendil-works/chord/json").JsonValue> | import("@earendil-works/pi-durable").ToolRegistration<import("@earendil-works/pi-schema").Schema<{
    image_path: string;
}>, import("@earendil-works/chord/json").JsonValue, import("@earendil-works/chord/json").JsonValue> | import("@earendil-works/pi-durable").ToolRegistration<import("@earendil-works/pi-schema").Schema<{
    query: string;
}>, import("@earendil-works/chord/json").JsonValue, import("@earendil-works/chord/json").JsonValue>>;
