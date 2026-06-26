#!/usr/bin/env python3
"""
Smart Tailoring Business Assistant — Central Integration Entry Point.

This module is the main entry point for the application and serves as:

  1. A **Streamlit launcher** (default mode) — delegates to Streamlit to run
     the frontend application at `frontend/app.py`.
  2. An **API server launcher** — starts the FastAPI backend server.
  3. A **CLI agent** — interactive natural-language session via the terminal.
  4. An **MCP server launcher** — runs the Model Context Protocol server.
  5. An **integration verifier** — validates that all agents and components
     are importable and correctly wired before deployment.

Usage
-----
    # Launch the Streamlit frontend (recommended)
    streamlit run frontend/app.py

    # Use this script directly
    python main.py                        # launches Streamlit
    python main.py --mode streamlit       # explicit Streamlit launch
    python main.py --mode api             # start FastAPI server
    python main.py --mode cli             # interactive CLI agent
    python main.py --mode mcp             # start MCP server
    python main.py --mode verify          # run integration health checks
"""

import argparse
import os
import sys
import logging
import subprocess

# ---------------------------------------------------------------------------
# Path setup — ensure project root is always on sys.path
# ---------------------------------------------------------------------------
_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# Load environment variables from .env
from dotenv import load_dotenv
load_dotenv()

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO"), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("smart-tailoring-assistant")


# ---------------------------------------------------------------------------
# Integration Health Check
# ---------------------------------------------------------------------------

def verify_integration() -> bool:
    """
    Run integration health checks to verify all agents and components are
    properly wired and importable.

    Returns:
        True if all checks pass, False otherwise.
    """
    logger.info("=" * 60)
    logger.info("Smart Tailoring Business Assistant — Integration Verify")
    logger.info("=" * 60)

    all_ok = True
    checks = []

    # 1. Check environment variables
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        logger.info("✅ GEMINI_API_KEY: configured (length=%d)", len(api_key))
        checks.append(("GEMINI_API_KEY", True, ""))
    else:
        logger.warning("⚠️  GEMINI_API_KEY: NOT SET — AI features will be unavailable")
        checks.append(("GEMINI_API_KEY", False, "Missing from .env"))

    # 2. Check data directory
    data_dir = os.path.join(_PROJECT_ROOT, "data")
    if os.path.isdir(data_dir):
        logger.info("✅ data/ directory: exists")
        checks.append(("data/ directory", True, ""))
    else:
        logger.warning("⚠️  data/ directory: missing — will be created on first agent use")
        checks.append(("data/ directory", False, "Will be auto-created"))

    # 3. Check agent imports
    agent_imports = [
        ("OrderAgent",       "agents.order_agent",       "OrderAgent"),
        ("MeasurementAgent", "agents.measurement_agent", "MeasurementAgent"),
        ("CostAgent",        "agents.cost_agent",        "CostAgent"),
        ("ReminderAgent",    "agents.reminder_agent",    "ReminderAgent"),
        ("ProfitAgent",      "agents.profit_agent",      "ProfitAgent"),
        ("DesignAgent",      "agents.design_agent",      "DesignAgent"),
    ]

    for name, module_path, class_name in agent_imports:
        try:
            mod = __import__(module_path, fromlist=[class_name])
            getattr(mod, class_name)
            logger.info("✅ %s: importable", name)
            checks.append((name, True, ""))
        except Exception as exc:
            logger.error("❌ %s: import failed — %s", name, exc)
            checks.append((name, False, str(exc)))
            all_ok = False

    # 4. Check CoordinatorAgent (class import only, not instantiation)
    try:
        from agents.coordinator_agent import CoordinatorAgent, SUPPORTED_AGENTS  # noqa: F401
        logger.info(
            "✅ CoordinatorAgent: importable (supports %d agents)",
            len(SUPPORTED_AGENTS),
        )
        checks.append(("CoordinatorAgent", True, ""))
    except Exception as exc:
        logger.error("❌ CoordinatorAgent: import failed — %s", exc)
        checks.append(("CoordinatorAgent", False, str(exc)))
        all_ok = False

    # 5. Check AuthenticationManager
    try:
        from frontend.auth import AuthenticationManager  # noqa: F401
        logger.info("✅ AuthenticationManager: importable")
        checks.append(("AuthenticationManager", True, ""))
    except Exception as exc:
        logger.error("❌ AuthenticationManager: import failed — %s", exc)
        checks.append(("AuthenticationManager", False, str(exc)))
        all_ok = False

    # 6. Check MCP server
    try:
        from mcp_server import server as _mcp_server  # noqa: F401
        logger.info("✅ MCP server module: importable")
        checks.append(("MCP server", True, ""))
    except Exception as exc:
        logger.warning("⚠️  MCP server: import failed — %s", exc)
        checks.append(("MCP server", False, str(exc)))
        # MCP is optional — don't fail overall verification

    # 7. Check measurement parser skill
    try:
        from skills.measurement_parser import parse_measurements
        result = parse_measurements("Chest of 40.5 inches, Waist 34")
        assert "chest" in result and result["chest"] == 40.5, f"Unexpected result: {result}"
        assert "waist" in result and result["waist"] == 34.0, f"Unexpected result: {result}"
        logger.info("✅ MeasurementParser skill: working correctly")
        checks.append(("MeasurementParser", True, ""))
    except Exception as exc:
        logger.error("❌ MeasurementParser skill: failed — %s", exc)
        checks.append(("MeasurementParser", False, str(exc)))
        all_ok = False

    # Summary
    logger.info("=" * 60)
    logger.info("Integration Verification Summary:")
    for name, ok, err in checks:
        status = "✅ PASS" if ok else "❌ FAIL"
        detail = f" — {err}" if err else ""
        logger.info("  %s  %s%s", status, name, detail)

    logger.info("=" * 60)
    if all_ok:
        logger.info("🎉 All critical checks passed! Application is ready.")
    else:
        logger.error("⚠️  Some checks failed. See above for details.")

    return all_ok


# ---------------------------------------------------------------------------
# Launch modes
# ---------------------------------------------------------------------------

def launch_streamlit() -> None:
    """Launch the Streamlit frontend application."""
    app_path = os.path.join(_PROJECT_ROOT, "frontend", "app.py")
    if not os.path.isfile(app_path):
        logger.error("Frontend app not found at: %s", app_path)
        sys.exit(1)

    logger.info("Launching Streamlit frontend: %s", app_path)
    logger.info("Access the app at: http://localhost:8501")

    try:
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", app_path],
            check=True,
        )
    except FileNotFoundError:
        logger.error(
            "Streamlit is not installed. Run: pip install streamlit"
        )
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        logger.error("Streamlit exited with error code %d", exc.returncode)
        sys.exit(exc.returncode)
    except KeyboardInterrupt:
        logger.info("Streamlit session terminated by user.")


def start_api_server(host: str, port: int) -> None:
    """Start the FastAPI backend server via uvicorn."""
    try:
        import uvicorn
        logger.info("Starting API server on http://%s:%d …", host, port)
        logger.info("API documentation available at http://%s:%d/docs", host, port)
        uvicorn.run("main:app", host=host, port=port, reload=True)
    except ImportError:
        logger.error(
            "uvicorn is not installed. Run: pip install uvicorn fastapi"
        )
        sys.exit(1)


def run_cli_agent() -> None:
    """Run the tailoring assistant in interactive CLI mode via CoordinatorAgent."""
    logger.info("Initializing Smart Tailoring Business Assistant CLI…")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error(
            "GEMINI_API_KEY is not set. CLI mode requires a valid Gemini API key."
        )
        sys.exit(1)

    try:
        from agents.coordinator_agent import (
            CoordinatorAgent,
            CoordinatorAgentConfigError,
            UnknownIntentError,
        )
        coordinator = CoordinatorAgent()
    except Exception as exc:
        logger.error("Failed to initialise CoordinatorAgent: %s", exc)
        sys.exit(1)

    print("\n" + "=" * 66)
    print("       Smart Tailoring Business Assistant — Interactive CLI")
    print("=" * 66)
    print("Type your request in natural language. Type 'exit' to quit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in {"exit", "quit", "q"}:
                print("Goodbye! 👋")
                break

            print("\nAssistant: Processing your request…")
            result = coordinator.process_user_query(user_input)

            status = result.get("status", "unknown")
            routed_to = result.get("routed_to", "N/A")
            response = result.get("response", "")
            error = result.get("error")

            if status == "success":
                print(f"  [Routed to: {routed_to}]")
                print(f"  {response}\n")
            elif status == "unknown_intent":
                print(
                    "  Sorry, I couldn't determine which service should handle "
                    "your request. Please rephrase.\n"
                )
            else:
                print(f"  Error: {error}\n")

        except KeyboardInterrupt:
            print("\nGoodbye! 👋")
            break


def start_mcp_server() -> None:
    """Start the Model Context Protocol (MCP) server."""
    try:
        from mcp_server.server import mcp
        logger.info("Starting MCP server…")
        mcp.run()
    except ImportError as exc:
        logger.error("Failed to import MCP server: %s", exc)
        sys.exit(1)
    except Exception as exc:
        logger.error("MCP server error: %s", exc)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Optional FastAPI app (for --mode api)
# ---------------------------------------------------------------------------
try:
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    app = FastAPI(
        title="Smart Tailoring Business Assistant API",
        description=(
            "Backend API services supporting multi-agent collaboration for "
            "tailoring business management."
        ),
        version="1.0.0",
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
            "docs": "/docs",
            "message": (
                "Multi-agent tailoring assistant API. "
                "Refer to /docs for API specifications."
            ),
        }

    @app.get("/health")
    def health_check():
        """Health check endpoint for deployment monitoring."""
        return {"status": "healthy", "agents": list(__import__(
            "agents.coordinator_agent",
            fromlist=["SUPPORTED_AGENTS"]
        ).SUPPORTED_AGENTS)}

    @app.post("/api/chat")
    def chat_endpoint(payload: dict):
        """
        Route a natural-language request through the CoordinatorAgent.
        Requires GEMINI_API_KEY to be set.
        """
        user_message = payload.get("message", "").strip()
        if not user_message:
            return {"error": "Message cannot be empty.", "status": "error"}

        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return {
                "error": "GEMINI_API_KEY not configured on server.",
                "status": "error",
            }

        try:
            from agents.coordinator_agent import CoordinatorAgent
            coordinator = CoordinatorAgent()
            result = coordinator.process_user_query(user_message)
            return result
        except Exception as exc:
            logger.error("Chat endpoint error: %s", exc, exc_info=True)
            return {"error": str(exc), "status": "error"}

except ImportError:
    # FastAPI is optional — only needed for --mode api
    app = None


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Smart Tailoring Business Assistant Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Modes:
  streamlit  Launch the Streamlit frontend (default)
  api        Start the FastAPI REST server
  cli        Interactive CLI agent (requires GEMINI_API_KEY)
  mcp        Start the MCP server
  verify     Run integration health checks

Examples:
  python main.py
  python main.py --mode streamlit
  python main.py --mode verify
  python main.py --mode api --host 127.0.0.1 --port 8000
        """,
    )
    parser.add_argument(
        "--mode",
        choices=["streamlit", "api", "cli", "mcp", "verify"],
        default="streamlit",
        help="Execution mode (default: streamlit)",
    )
    parser.add_argument(
        "--host",
        default=os.getenv("HOST", "0.0.0.0"),
        help="API server host bind address (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", 8000)),
        help="API server port (default: 8000)",
    )

    args = parser.parse_args()

    logger.info(
        "Smart Tailoring Business Assistant starting in '%s' mode.", args.mode
    )

    if args.mode == "streamlit":
        launch_streamlit()

    elif args.mode == "api":
        if app is None:
            logger.error(
                "FastAPI is not installed. Run: pip install fastapi uvicorn"
            )
            sys.exit(1)
        start_api_server(args.host, args.port)

    elif args.mode == "cli":
        run_cli_agent()

    elif args.mode == "mcp":
        start_mcp_server()

    elif args.mode == "verify":
        success = verify_integration()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
