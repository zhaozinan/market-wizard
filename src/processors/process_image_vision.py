"""Process image with Vision LLM - Standalone Script for tools.ts"""
import sys
import argparse
import asyncio
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.local_llm_interface import llm_interface


async def main(image_path: str) -> dict:
    """Main function called from tools.ts"""
    
    try:
        prompt = "Extract the text content from this image as clean Markdown format. Please preserve all text structure, tables, formulas, and code blocks. Output pure markdown only."
        result = await llm_interface.process_image_with_vision(image_path, prompt)
        
        if result.get('status') == 'success':
            print(result.get('result', ''))
            return {'status': 'success', 'result': result.get('result', '')}
        else:
            print(f"ERROR: {result.get('message', '')}", file=sys.stderr)
            return result
            
    except Exception as e:
        import traceback
        error_msg = f"Exception: {type(e).__name__}: {str(e)}"
        print(f"ERROR: {error_msg}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        return {'status': 'error', 'message': error_msg}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process image with Vision LLM")
    parser.add_argument("--image-path", required=True, help="Path to the image file")
    
    args = parser.parse_args()
    
    asyncio.run(main(args.image_path))
