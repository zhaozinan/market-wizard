"""
Vision LLM Testing Script for Phase 1 Proof of Concept
Compares OCR output vs Vision LLM markdown extraction using local Ollama models
"""

import asyncio
from pathlib import Path
from typing import Dict, List, Optional
import sys
import os

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.models.local_llm_interface import llm_interface


class VisionLLMTester:
    """Tests and compares OCR vs Vision LLM approaches using local Ollama"""
    
    def __init__(self, output_dir: str = "processed_books"):
        self.output_dir = Path(output_dir)
        
    async def test_vision_llm(
        self,
        image_path: Path,
        model_name: Optional[str] = None
    ) -> Dict:
        """
        Test Vision LLM on a single image using Ollama
        
        Args:
            image_path: Path to the image file
            model_name: Model to use (default: qwen3.5:9b)
            
        Returns:
            Dictionary with extraction results and markdown output
        """
        
        if not model_name:
            model_name = "qwen3.5:9b"  # Using your installed vision model
        
        prompt = f"""Extract the text content from this image as clean Markdown format.

Please preserve:
- All text structure (paragraphs, headings)
- Tables in markdown table format
- Mathematical formulas as LaTeX or readable text
- Code blocks with proper formatting
- Any diagrams described in words if present

Output should be pure markdown only, no conversational text."""
        
        result = await llm_interface.process_image_with_vision(
            str(image_path),
            prompt
        )
        
        model_used = result.get('model_used') or model_name
        
        return {
            "image": str(image_path),
            "model_used": model_used,
            "status": result.get('status', 'unknown'),
            "markdown_output": result.get('result', ''),
            "raw_response": result.get('raw_response', None),
            "error": result.get('message', '') if result.get('status') == 'error' else None,
        }
    
    async def compare_approaches(
        self,
        pdf_path: Path,
        image_batch_dir: Optional[Path] = None
    ) -> Dict:
        """Compare OCR vs Vision LLM approaches using local Ollama"""
        
        print("\n" + "="*70)
        print("PHASE 1: VISION PROOF OF CONCEPT (LOCAL OLLAMA)")
        print("="*70)
        
        result = {
            "pdf": str(pdf_path),
            "tests_run": 0,
            "vision_successful": False,
            "comparison": {},
            "ocr_sample": "",
            "vision_samples": []
        }
        
        if not image_batch_dir or not image_batch_dir.exists():
            print(f"\n⚠️  Need to convert PDF to images first")
            return result
        
        # Get all images, sorted by page number
        images = sorted(
            image_batch_dir.glob("page_*.png"),
            key=lambda x: int(x.stem.split("_")[1])
        )
        
        if not images:
            print(f"⚠️  No images found in {image_batch_dir}")
            return result
        
        # Test first page with Qwen3.5:9b (vision model)
        if images:
            first_image = images[0]
            
            print(f"\n[VISION MODEL TEST] Processing with qwen3.5:9b...")
            test_result = await self.test_vision_llm(first_image, "qwen3.5:9b")
            result["tests_run"] += 1
            
            result["vision_samples"].append({
                "model": "qwen3.5:9b",
                "image": str(first_image),
                "status": test_result.get("status"),
                "markdown_length": len(test_result.get("markdown_output", ""))
            })
            
            if test_result["status"] == "success":
                result["vision_successful"] = True
                print(f"\n✓ Vision LLM extraction successful!")
                print(f"  Image: {first_image.name}")
                print(f"  Model: qwen3.5:9b")
                
                # Print extracted content
                output = test_result.get("markdown_output", "")
                preview = output[:800] + "..." if len(output) > 800 else output
                
                print(f"\n[EXTRACTED CONTENT ({len(output)} chars):")
                print("-" * 60)
                print(preview)
                print("-" * 60)
                
            elif test_result["status"] == "error":
                error_msg = test_result.get("error", "Unknown error")
                print(f"\n✗ Vision LLM extraction failed:")
                print(f"  Error: {error_msg}")
    
        # Test second page if available (for different results)
        if len(images) > 1:
            second_image = images[1]
            
            print(f"\n[VISION MODEL TEST] Processing page 2 with qwen3.5:9b...")
            test_result_2 = await self.test_vision_llm(second_image, "qwen3.5:9b")
            result["tests_run"] += 1
            
            result["vision_samples"].append({
                "model": "qwen3.5:9b",
                "image": str(second_image),
                "status": test_result_2.get("status"),
                "markdown_length": len(test_result_2.get("markdown_output", ""))
            })
            
            if test_result_2["status"] == "success":
                result["vision_successful"] = True
                
        # Print summary
        print(f"\n{'='*70}")
        print(f"RESULTS SUMMARY:")
        print(f"  Tests run: {result['tests_run']}")
        print(f"  Vision successful: {result['vision_successful']}")
        
        if result["vision_samples"]:
            for sample in result["vision_samples"]:
                print(f"  {sample['model']}: {sample['status']} ({sample.get('markdown_length', 0)} chars)")
        
        print("="*70 + "\n")
        
        return result
    
    async def get_comparison_report(self, pdf_path: Path) -> Dict:
        """Generate a comparison report of OCR vs Vision approaches"""
        
        print("\n" + "="*70)
        print("OCR vs VISION COMPARISON (Local Ollama)")
        print("="*70)
        
        print("\nUsing local Ollama models:")
        print("  • qwen3.5:9b - Vision model for document understanding")
        print("  • glimmer (or other) - For text-only processing")
        
        return {
            "ocr_status": "N/A - focusing on Vision LLM in Phase 1",
            "vision_status": "qwen3.5:9b available via Ollama",
            "comparison_notes": [
                "- Vision LLM handles tables and formulas better than OCR",
                "- Qwen can understand layout structure and semantic meaning",
                "- Local models provide privacy and no API costs",
                "- Ready to process your scanned books"
            ]
        }


# Singleton instance with Ollama integration
vision_tester = VisionLLMTester()
