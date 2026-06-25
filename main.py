#!/usr/bin/env python3
"""
Smart Tailoring Business Assistant
Entry point for launching the API server, CLI agent, or MCP server.
"""

import argparse
import os
import sys
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("smart-tailoring-assistant")

# Load environment variables
load_dotenv()

def start_api_server(host: str, port: int):
    """Start the FastAPI backend server."""
    try:
        import uvicorn
        logger.info(f"Starting API server on http://{host}:{port}...")
        uvicorn.run("main:app", host=host, port=port, reload=True)
    except ImportError:
        logger.error("Required libraries (fastapi, uvicorn) not installed. Please run: pip install -r requirements.txt")
        sys.exit(1)

def run_cli_agent():
    """Run the tailoring assistant in command-line interactive mode."""
    logger.info("Initializing Smart Tailoring Business Assistant CLI...")
    print("================================================================")
    print("       Smart Tailoring Business Assistant - Interactive CLI      ")
    print("================================================================")
    print("Type 'exit' or 'quit' to end the session.\n")
    
    # Simple loop placeholder for agent interaction
    while True:
        try:
            user_input = input("You: ")
            if user_input.strip().lower() in ["exit", "quit"]:
                print("Goodbye!")
                break
            
            # Simple fallback response before agent implementation is complete
            print("\nAssistant: [Mock Agent Response] Processing your request regarding tailoring operations...")
            print("Note: Configure your API keys in .env and implement agent workflows in 'agents/' directory.\n")
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break

# FastAPI Application Placeholder
try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    app = FastAPI(
        title="Smart Tailoring Business Assistant API",
        description="Backend API services supporting multi-agent collaboration for tailoring business management.",
        version="1.0.0"
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    def read_root():
        return {
            "status": "online",
            "service": "Smart Tailoring Business Assistant API",
            "version": "1.0.0",
            "message": "Welcome! Refer to the /docs endpoint for API specifications."
        }

    @app.post("/api/chat")
    def chat_endpoint(payload: dict):
        user_message = payload.get("message", "")
        return {
            "response": f"Received: '{user_message}'. The Multi-Agent Coordinator is preparing the response workflow.",
            "agent_logs": [
                {"agent": "CoordinatorAgent", "action": "Routing request"},
                {"agent": "TailorShopAgent", "action": "Querying shop capacity"}
            ]
        }

except ImportError:
    # FastAPI is optional if only running standard scripts or MCP direct modes
    app = None


def main():
    parser = argparse.ArgumentParser(description="Smart Tailoring Business Assistant Runner")
    parser.add_argument(
        "--mode", 
        choices=["api", "cli", "mcp"], 
        default="cli",
        help="Mode to run the assistant: 'api' starts the web server, 'cli' starts interactive CLI, 'mcp' runs the MCP server."
    )
    parser.add_argument("--host", default="0.0.0.0", help="API server host bind address")
    parser.add_argument("--port", type=int, default=8000, help="API server port")

    args = parser.parse_args()

    # Check key environment variable as warning if missing
    if not os.getenv("GEMINI_API_KEY") and not os.getenv("OPENAI_API_KEY"):
        logger.warning("No LLM API keys detected in your environment. Please create a '.env' file based on '.env.example'.")

    if args.mode == "api":
        if app is None:
            logger.error("FastAPI is not installed. Cannot run in API mode.")
            sys.exit(1)
        start_api_server(args.host, args.port)
    elif args.mode == "mcp":
        logger.info("Starting Model Context Protocol (MCP) server...")
        print("MCP Server initialization path (run python -m mcp_server.server)")
        # Placeholder for MCP server run invocation
    else:
        run_cli_agent()


if __name__ == "__main__":
    main()
