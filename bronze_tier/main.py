"""AI Employee - Main Entry Point

Starts the AI Employee system:
- File System Watcher: monitors /Inbox for new files
- Orchestrator: processes /Needs_Action tasks via Claude Code

Usage:
    uv run main.py [watcher|orchestrator|both]

Default: both (runs watcher + orchestrator together)
"""

import sys
import threading
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("AIEmployee")

VAULT_PATH = Path(__file__).resolve().parent


def run_watcher():
    """Start the file system watcher."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "filesystem_watcher", VAULT_PATH / "scripts" / "filesystem_watcher.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()


def run_orchestrator():
    """Start the orchestrator."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "orchestrator", VAULT_PATH / "scripts" / "orchestrator.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "both"

    logger.info("=== AI Employee Starting ===")
    logger.info(f"Vault: {VAULT_PATH}")
    logger.info(f"Mode: {mode}")

    if mode == "watcher":
        run_watcher()
    elif mode == "orchestrator":
        run_orchestrator()
    else:
        # Run both in separate threads
        watcher_thread = threading.Thread(target=run_watcher, name="Watcher", daemon=True)
        watcher_thread.start()
        logger.info("File System Watcher started in background thread")

        # Run orchestrator in main thread (blocking)
        try:
            run_orchestrator()
        except KeyboardInterrupt:
            logger.info("AI Employee shutting down...")


if __name__ == "__main__":
    main()
