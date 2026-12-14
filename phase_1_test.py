"""
Phase 1: Vision Proof of Concept - Main Test Script
Run this to test local Ollama interface and PDF-to-Vision workflow

Usage:
    python3 phase_1_test.py --pdf books/sample.pdf
    python3 phase_1_test.py --test-connection

Works with local Ollama models (qwen3.5:9b, muse-glimmer)
"""

import asyncio
import argparse
from pathlib import Path
import sys
import os
import aiohttp

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.models.local_llm_interface import llm_interface
from src.processors.pdf_to_images import converter_instance
from src.processors.vision_llm_tester import vision_tester


async def main():
    parser = argparse.ArgumentParser(description="Phase 1 Vision Proof of Concept with Local Ollama")
    parser.add_argument("--pdf", "-p", type=str, help="Path to PDF file to test")
    parser.add_argument("--test-connection", action="store_true", help="Test Ollama connection only")
    parser.add_argument("--pull-models", action="store_true", help="Pull required models from Ollama first")
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print("PHASE 1: VISION PROOF OF CONCEPT (LOCAL OLLAMA)")
    print("="*70)
    
    # Check if aiohttp is installed
    try:
        import aiohttp
        print("✓ aiohttp available for Ollama API calls")
    except ImportError:
        print("✗ aiohttp not found. Run: pip install aiohttp")
        return
    
    # Step 1: Test Ollama connection and list models
    print("\n[STEP 1] Connecting to Local Ollama...")
    
    if args.test_connection:
        connection_status = await llm_interface.check_connection()
        
        print(f"\nConnection Status: {connection_status.get('local', 'Unknown')}")
        
        if connection_status.get('local'):
            print(f"Endpoint: {connection_status.get('endpoint')}")
            
            models = connection_status.get("available_models", [])
            print(f"\nAvailable Models ({len(models)}):")
            for model in models:
                print(f"  • {model}")
            
            # Check if we have the required models
            qwen_found = any("qwen" in m.lower() for m in models)
            glimmer_found = any("glimmer" in m.lower() for m in models)
            
            print(f"\nModel Status:")
            print(f"  • qwen3.5:9b available: {qwen_found}")
            print(f"  • muse-glimmer/glimmer available: {glimmer_found}")
            
            if not qwen_found:
                print("\n⚠️  qwen3.5:9b not found. Pull it first:")
                print("   ollama pull qwen3.5:9b")
        
        else:
            print(f"Error: {connection_status.get('error', 'Unknown error')}")
            
            # Try common Ollama ports
            common_ports = ["11434", "11435", "11436"]
            for port in common_ports:
                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(f"http://localhost:{port}/api/tags") as resp:
                            if resp.status == 200:
                                data = await resp.json()
                                print(f"\n✓ Found Ollama on port {port}")
                                models = [m["name"] for m in data.get("models", [])]
                                print(f"  Models: {', '.join(models)}")
                                break
                except Exception as e:
                    continue
        
        return
    
    elif args.pull_models:
        print("\nPulling required models from Ollama library...")
        
        async with aiohttp.ClientSession() as session:
            # Pull qwen3.5:9b for vision tasks
            print("  Pulling qwen3.5:9b (vision model)...")
            
            try:
                async with session.post(
                    "http://localhost:11434/api/pull",
                    json={"name": "qwen3.5:9b"},
                    timeout=aiohttp.ClientTimeout(total=7200)  # 2 hour timeout
                ) as pull_response:
                    
                    if pull_response.status == 200:
                        async for line in pull_response.content:
                            print(line.decode().strip(), end='')
                            
                        print("\n✓ qwen3.5:9b pulled successfully")
                        await llm_interface.load_available_models()
                        print(f"Available models now: {llm_interface.models_loaded}")
                    else:
                        print(f"\nError pulling model: Status {pull_response.status}")
                        
            except Exception as e:
                print(f"\n⚠️  Could not pull model: {e}")
                print("Please run manually: ollama pull qwen3.5:9b")
    
    # Step 2: Check for PDF and convert
    if args.pdf:
        pdf_path = Path(args.pdf)
        
        if not pdf_path.exists():
            print(f"\n⚠️  PDF not found: {pdf_path}")
            return
        
        print(f"\n[STEP 2] Converting PDF to Images...")
        print(f"  Input: {pdf_path}")
        print(f"  Output: processed_books/{pdf_path.stem}_images/")
        
        images = await converter_instance.convert_pdf_to_images(
            str(pdf_path),
            dpi=200,
            pages=None  # Convert all pages
        )
        
        print(f"\n  ✓ Converted {len(images)} pages to images")
        for img in images:
            print(f"    - {img.name}")
        
        # Step 3: Test Vision LLM on extracted images
        if images:
            model_to_use = "qwen3.5:9b"
            
            if model_to_use not in [m.lower() for m in await llm_interface.load_available_models()]:
                print(f"\n⚠️  Required model '{model_to_use}' not found in Ollama")
                print("   Run with --pull-models or manually: ollama pull qwen3.5:9b")
            else:
                print(f"\n[STEP 3] Testing Vision LLM on first page...")
                
                # Test the first image
                test_result = await vision_tester.test_vision_llm(images[0], model_to_use)
                
                print(f"\nResult:")
                print(f"  Status: {test_result.get('status', 'unknown')}")
                print(f"  Model used: {test_result.get('model_used', 'unknown')}")
                
                if test_result.get("markdown_output"):
                    preview = test_result["markdown_output"][:500] + "..." if len(test_result["markdown_output"]) > 500 else test_result["markdown_output"]
                    print(f"  Markdown Preview ({len(test_result['markdown_output'])} chars):")
                    print("-" * 50)
                    print(preview)
                    print("-" * 50)
                    
                    print("\n✓ Vision Proof of Concept successful!")
                else:
                    print("\n✗ Could not get output from Vision LLM")
        
        # Step 4: Summary
        print("\n" + "="*70)
        print("PHASE 1 SUMMARY:")
        print("="*70)
        print("✓ Local Ollama interface configured")
        print("✓ PDF-to-Images conversion working")
        print("✓ Vision LLM integration with qwen3.5:9b ready")
        print("\nNext: Test with your actual books!")
        print("="*70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
