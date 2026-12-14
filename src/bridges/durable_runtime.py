#!/usr/bin/env python3
"""
Durable Runtime Bridge for Python Integration

This module provides a bridge between Python and the Pi Durable runtime.
It allows Python scripts to trigger durable workflows managed by Node.js.

Usage:
    from bridges.durable_runtime import invoke_workflow
    result = await invoke_workflow('ingestBook', input={'pdf_path': 'book.pdf'})
"""

import asyncio
import json
import subprocess
import sys
import os
from pathlib import Path
from typing import Dict, Any, Optional


# Paths to Pi Durable runtime
APP_DIR = Path(__file__).parent.parent.parent / "app"
WORKFLOW_RUNNER = APP_DIR / "dist" / "workflow-runner.js"


class DurableRuntimeError(Exception):
    """Exception raised when durable workflow fails"""
    pass


async def invoke_workflow(
    workflow_name: str,
    input_data: Dict[str, Any],
    timeout: int = 300  # seconds
) -> Dict[str, Any]:
    """
    Invoke a Pi Durable workflow from Python.
    
    Args:
        workflow_name: Name of the workflow to invoke (e.g., "ingestBook")
        input_data: Dictionary with workflow input parameters
        timeout: Maximum time to wait for completion (seconds)
    
    Returns:
        Result dictionary from workflow execution
    
    Raises:
        DurableRuntimeError: If workflow fails or times out
    """
    
    # Prepare command arguments
    args = ["node", str(WORKFLOW_RUNNER)]
    
    if workflow_name:
        args.extend(["--workflow", workflow_name])
    
    input_json = json.dumps(input_data)
    args.extend(["--input", input_json])
    
    print(f"[DurableBridge] Invoking workflow: {workflow_name}")
    print(f"[DurableBridge] Input: {input_json}")
    
    try:
        # Execute the workflow via subprocess
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(APP_DIR),
        )
        
        if result.returncode == 0:
            print(f"[DurableBridge] Workflow completed successfully")
            
            # Parse and return the result
            try:
                output = json.loads(result.stdout)
                return {
                    "success": True,
                    "result": output,
                    "stdout": result.stdout,
                }
            except json.JSONDecodeError as e:
                print(f"[DurableBridge] Could not parse JSON output: {e}")
                return {
                    "success": False,
                    "error": f"Invalid JSON response: {result.stdout}",
                }
        else:
            error_msg = result.stderr if result.stderr else result.stdout
            raise DurableRuntimeError(
                f"Workflow failed with code {result.returncode}:\n{error_msg}"
            )
            
    except subprocess.TimeoutExpired:
        raise DurableRuntimeError(f"Workflow timed out after {timeout}s")
    except FileNotFoundError:
        raise DurableRuntimeError(
            f"Could not find workflow runner at: {WORKFLOW_RUNNER}. "
            "Run 'npm run build' to compile TypeScript extensions."
        )


async def test_runtime_connection() -> Dict[str, Any]:
    """Test connection to the Pi Durable runtime"""
    
    test_input = {
        "action": "test-connection",
        "model_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
    }
    
    return await invoke_workflow(
        workflow_name=None,  # Use testConnection activity instead
        input_data=test_input,
        timeout=60,
    )


async def run_pdf_ingestion(pdf_path: str) -> Dict[str, Any]:
    """
    Convenience function to run PDF ingestion from Python.
    
    Args:
        pdf_path: Path to the PDF file to process
    
    Returns:
        Ingestion result dictionary
    """
    
    return await invoke_workflow(
        workflow_name="ingestBook",
        input_data={"pdf_path": pdf_path},
        timeout=3600,  # Allow 1 hour for book processing
    )


def main():
    """Command-line interface for durable runtime"""
    
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Durable Runtime Bridge - Python Interface"
    )
    parser.add_argument(
        "command",
        choices=["test", "ingest"],
        help="Command to execute (test or ingest)"
    )
    parser.add_argument(
        "--pdf", "-p",
        type=str,
        help="Path to PDF file for ingestion"
    )
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=300,
        help="Timeout in seconds (default: 300)"
    )
    
    args = parser.parse_args()
    
    try:
        if args.command == "test":
            result = asyncio.run(test_runtime_connection())
            print(json.dumps(result, indent=2))
            
        elif args.command == "ingest":
            if not args.pdf:
                print("Error: --pdf argument required for ingest command")
                sys.exit(1)
            
            result = asyncio.run(run_pdf_ingestion(args.pdf))
            print(json.dumps(result, indent=2))
        
    except DurableRuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
