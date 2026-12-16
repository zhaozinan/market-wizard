import { defineTool, defineExtension } from "@earendil-works/pi-durable";
import { obj, str } from "@earendil-works/pi-schema";
import { exec } from "child_process";
import { promisify } from "util";
import path from "node:path";
import fs from "node:fs";
const execAsync = promisify(exec);
const projectRoot = path.resolve(process.cwd(), "..");
const venvPython = path.join(projectRoot, ".env", "bin", "python3");
const pythonBin = process.env.PYTHON_BIN ?? (fs.existsSync(venvPython) ? venvPython : "python3");
export const convertPdfToImages = defineTool({
    name: "convert_pdf_to_images",
    description: "Convert a PDF file to a series of images",
    parameters: obj({
        pdf_path: str({ description: "Path to the PDF file" })
    }),
    execute: async (args, api, context) => {
        try {
            const scriptPath = path.join(projectRoot, "src/processors/pdf_to_images.py");
            const outputDir = path.join(projectRoot, "processed_books/");
            const { stdout, stderr } = await execAsync(`${pythonBin} ${scriptPath} all --pdf-path ${args.pdf_path} --output-dir ${outputDir}`, { cwd: projectRoot });
            return {
                output: [{ type: "text", text: `Successfully converted PDF to images.\nOutput:\n${stdout}` }]
            };
        }
        catch (error) {
            return {
                output: [{ type: "text", text: `Failed to convert PDF: ${error.message}` }],
                isError: true
            };
        }
    }
});
export const analyzeImage = defineTool({
    name: "analyze_image",
    description: "Analyze an image using the local Vision LLM to extract markdown text, and save it to the external Knowledge Database.",
    parameters: obj({
        image_path: str({ description: "Path to the image file" })
    }),
    execute: async (args, api, context) => {
        try {
            // Use a separate Python script instead of embedding code for safety
            const pythonScript = path.join(projectRoot, "src/processors/process_image_vision.py");
            const { stdout, stderr } = await execAsync(`${pythonBin} ${pythonScript} --image-path "${args.image_path}"`, { cwd: projectRoot });
            if (stdout.trim().startsWith("ERROR:")) {
                return {
                    output: [{ type: "text", text: stdout }],
                    isError: true
                };
            }
            // Save the extracted text to the External SQLite Database via Python
            const dbScriptPath = path.join(projectRoot, "src/processors/knowledge_db.py");
            const safeContent = JSON.stringify(stdout.trim().replace(/"/g, '\\"'));
            // Use single quotes for the query argument and escape single quotes properly
            const insertCmd = `${pythonBin} ${dbScriptPath} insert --source '${args.image_path.replace(/'/g, "\\'")}' --content ${safeContent}`;
            const dbResult = await execAsync(insertCmd, { cwd: projectRoot });
            return {
                output: [{ type: "text", text: `Successfully extracted text and saved it to the external database.\nDB Response: ${dbResult.stdout.trim()}` }]
            };
        }
        catch (error) {
            return {
                output: [{ type: "text", text: `Failed to analyze image: ${error.message}` }],
                isError: true
            };
        }
    }
});
export const searchKnowledge = defineTool({
    name: "search_knowledge",
    description: "Search the external knowledge database for specific keywords to answer user questions.",
    parameters: obj({
        query: str({ description: "Keyword or phrase to search for in the database" })
    }),
    execute: async (args, api, context) => {
        try {
            const dbScriptPath = path.join(projectRoot, "src/processors/knowledge_db.py");
            // Escape single quotes in the query for safe shell usage
            const escapedQuery = args.query.replace(/"/g, '\\"');
            // Use single quotes around the query argument to prevent most injection issues
            const searchCmd = `${pythonBin} ${dbScriptPath} search --query '${escapedQuery}'`;
            const { stdout } = await execAsync(searchCmd, { cwd: projectRoot });
            const hits = JSON.parse(stdout.trim());
            if (hits.length === 0) {
                return { output: [{ type: "text", text: `No matches found in the database for "${args.query}".` }] };
            }
            // Return the matching entries
            const resultText = hits.map((h) => `--- Source: ${h.source} ---\n${h.content}`).join("\n\n");
            return { output: [{ type: "text", text: `Found ${hits.length} matching pages in the database:\n\n${resultText}` }] };
        }
        catch (error) {
            return {
                output: [{ type: "text", text: `Database search failed: ${error.message}` }],
                isError: true
            };
        }
    }
});
export const VisionExtension = defineExtension({
    name: "vision_tools",
    tools: [convertPdfToImages, analyzeImage, searchKnowledge]
});
//# sourceMappingURL=tools.js.map