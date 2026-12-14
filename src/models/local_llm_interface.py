"""Local LLM Interface for Ollama Integration (Phase 1)"""
import asyncio
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
import aiohttp
import base64

ollama_host = "http://localhost:11434"


class LocalLLMInterface:
    """Local LLM interface using Ollama for model operations"""
    
    def __init__(self):
        self.ollama_host = ollama_host
        self.models_loaded: List[str] = []
        self.image_processing_model: Optional[str] = "qwen3.5:9b"
    
    async def check_connection(self) -> Dict[str, Any]:
        """Check Ollama connection and return status"""
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.ollama_host}/api/tags") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self.models_loaded = [m["name"] for m in data.get("models", [])]
                        
                        return {
                            "local": True,
                            "endpoint": f"{self.ollama_host}",
                            "available_models": self.models_loaded
                        }
                    else:
                        return {
                            "local": False,
                            "error": f"HTTP {resp.status}"
                        }
        except Exception as e:
            return {
                "local": False,
                "error": str(e)
            }
    
    async def load_available_models(self) -> List[str]:
        """Load and cache available models from Ollama"""
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.ollama_host}/api/tags") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        self.models_loaded = [m["name"] for m in data.get("models", [])]
            return self.models_loaded
            
        except Exception as e:
            print(f"Failed to load models: {e}")
            return []
    
    async def process_image_with_vision(self, image_path: str, prompt: str) -> Dict[str, Any]:
        """Process an image using a vision-capable model (qwen3.5:9b)"""
        
        try:
            # Read image as bytes for multipart upload
            with open(image_path, 'rb') as img_file:
                image_content = img_file.read()
            
            # Convert image to base64 for JSON payload (simpler approach)
            image_base64 = base64.b64encode(image_content).decode('ascii')
            
            payload = {
                "model": self.image_processing_model or "qwen3.5:9b",
                "prompt": prompt,
                "images": [image_base64],
                "stream": False
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.ollama_host}/api/generate",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=120)
                ) as resp:
                    
                    if resp.status != 200:
                        error_text = await resp.text()
                        return {
                            "status": "error",
                            "code": resp.status,
                            "message": error_text[:500]
                        }
                    
                    data = await resp.json()
                    result = data.get("response", "")
                    
                    return {
                        "status": "success",
                        "model_used": self.image_processing_model or "qwen3.5:9b",
                        "result": result,
                        "raw_response": data
                    }
                
        except Exception as e:
            import traceback
            
            error_detail = f"{type(e).__name__}: {str(e)}"
            
            return {
                "status": "error",
                "message": str(e),
                "detail": error_detail,
                "traceback": traceback.format_exc()[:2000]
            }
    
    async def process_text(self, prompt: str, model: Optional[str] = None) -> Dict[str, Any]:
        """Process text using a language model"""
        
        if not model:
            # Default to qwen3.5:9b for both vision and text in Phase 1
            model = "qwen3.5:9b"
        
        try:
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.ollama_host}/api/generate",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=120)
                ) as resp:
                    
                    if resp.status != 200:
                        return {
                            "status": "error",
                            "code": resp.status,
                            "message": await resp.text()[:500]
                        }
                    
                    data = await resp.json()
                    result = data.get("response", "")
                    
                    return {
                        "status": "success",
                        "model_used": model,
                        "result": result,
                        "raw_response": data
                    }
                    
        except Exception as e:
            return {
                "status": "error",
                "message": str(e)
            }


# Singleton instance with Ollama integration
llm_interface = LocalLLMInterface()
