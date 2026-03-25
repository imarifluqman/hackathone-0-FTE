"""Orchestrator - Master process that coordinates the AI Employee workflow.

Monitors /Needs_Action for new tasks and triggers Claude Code to process them.
Also watches /Approved for approved actions to execute.
"""

import json
import subprocess
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("Orchestrator")

VAULT_PATH = Path(__file__).resolve().parent.parent
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
APPROVED = VAULT_PATH / "Approved"
DONE = VAULT_PATH / "Done"
PLANS = VAULT_PATH / "Plans"
LOGS = VAULT_PATH / "Logs"
DASHBOARD = VAULT_PATH / "Dashboard.md"

# How often to check for new tasks (seconds)
CHECK_INTERVAL = 30
# Track files we've already processed
PROCESSED_TRACKER = VAULT_PATH / ".processed_files.json"


def get_processed_files() -> set:
    """Load the set of already-processed file names."""
    if PROCESSED_TRACKER.exists():
        try:
            data = json.loads(PROCESSED_TRACKER.read_text(encoding="utf-8"))
            return set(data)
        except (json.JSONDecodeError, OSError):
            return set()
    return set()


def save_processed_files(processed: set):
    """Save the set of processed file names."""
    PROCESSED_TRACKER.write_text(
        json.dumps(list(processed), indent=2), encoding="utf-8"
    )


def trigger_claude(task_description: str) -> str:
    """Trigger Claude Code to process a task.

    Sends a prompt to Claude Code CLI and returns the response.
    """
    prompt = (
        f"You are the AI Employee. Read the Company_Handbook.md for rules. "
        f"Process this task:\n\n{task_description}\n\n"
        f"Create a Plan.md in /Plans if needed. "
        f"If the task needs human approval, create a file in /Pending_Approval. "
        f"If you can complete it directly, do so and note it for /Done."
    )

    try:
        env = dict(__import__("os").environ)
        # Remove CLAUDECODE env var to allow nested sessions
        env.pop("CLAUDECODE", None)
        result = subprocess.run(
            ["claude", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
            cwd=str(VAULT_PATH),
        )
        return result.stdout.strip() if result.returncode == 0 else result.stderr.strip()
    except FileNotFoundError:
        logger.error("Claude Code CLI not found. Make sure it's installed.")
        return "ERROR: Claude Code not available"
    except subprocess.TimeoutExpired:
        logger.error("Claude Code timed out.")
        return "ERROR: Claude Code timed out"


def process_needs_action():
    """Scan /Needs_Action for new task files and process them."""
    processed = get_processed_files()
    new_files = []

    for filepath in sorted(NEEDS_ACTION.glob("*.md")):
        if filepath.name not in processed:
            new_files.append(filepath)

    if not new_files:
        return

    logger.info(f"Found {len(new_files)} new task(s) to process")

    for filepath in new_files:
        logger.info(f"Processing: {filepath.name}")
        content = filepath.read_text(encoding="utf-8", errors="replace")

        # Trigger Claude to reason about this task
        response = trigger_claude(content)
        logger.info(f"Claude response for {filepath.name}: {response[:200]}...")

        # Log the processing
        log_action("task_processed", filepath.name, "claude_code", "success")

        # Mark as processed
        processed.add(filepath.name)
        save_processed_files(processed)


def process_approved():
    """Check /Approved for approved actions and execute them."""
    for filepath in sorted(APPROVED.glob("*.md")):
        logger.info(f"Executing approved action: {filepath.name}")

        # For Bronze tier, we just move approved items to Done
        dest = DONE / filepath.name
        filepath.rename(dest)
        logger.info(f"Moved to Done: {filepath.name}")
        log_action("approved_action_executed", filepath.name, "orchestrator", "success")


def update_dashboard():
    """Update Dashboard.md with current status."""
    pending_count = len(list(NEEDS_ACTION.glob("*.md")))
    done_count = len(list(DONE.glob("*.md")))
    approval_count = len(list((VAULT_PATH / "Pending_Approval").glob("*.md")))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    content = f"""# AI Employee Dashboard

## System Status
- **Mode:** Active
- **Last Updated:** {now}
- **Watcher:** File System Monitor

## Pending Items
- Needs Action: {pending_count}
- Awaiting Approval: {approval_count}

## Completed
- Total Done: {done_count}

## Recent Activity
"""
    # Add recent log entries
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"
    if log_file.exists():
        try:
            entries = json.loads(log_file.read_text(encoding="utf-8"))
            for entry in entries[-10:]:  # Last 10 entries
                ts = entry.get("timestamp", "")[:19]
                action = entry.get("action_type", "unknown")
                target = entry.get("target", "")
                content += f"- [{ts}] {action}: {target}\n"
        except (json.JSONDecodeError, OSError):
            content += "- No logs available\n"
    else:
        content += "- No activity today\n"

    content += f"""
## Quick Stats
| Metric | Value |
|--------|-------|
| Pending Actions | {pending_count} |
| Awaiting Approval | {approval_count} |
| Completed Tasks | {done_count} |
"""

    DASHBOARD.write_text(content, encoding="utf-8")


def log_action(action_type: str, target: str, actor: str, result: str):
    """Append an action to today's log file."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_type": action_type,
        "actor": actor,
        "target": target,
        "result": result,
    }

    entries = []
    if log_file.exists():
        try:
            entries = json.loads(log_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            entries = []

    entries.append(entry)
    log_file.write_text(
        json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    """Main orchestrator loop."""
    logger.info(f"AI Employee Orchestrator starting...")
    logger.info(f"Vault: {VAULT_PATH}")
    logger.info(f"Check interval: {CHECK_INTERVAL}s")
    logger.info("Press Ctrl+C to stop.")

    # Ensure all directories exist
    for d in [NEEDS_ACTION, APPROVED, DONE, PLANS, LOGS, VAULT_PATH / "Pending_Approval"]:
        d.mkdir(parents=True, exist_ok=True)

    log_action("system_start", "orchestrator", "system", "success")

    while True:
        try:
            process_needs_action()
            process_approved()
            update_dashboard()
        except KeyboardInterrupt:
            logger.info("Orchestrator stopped by user.")
            log_action("system_stop", "orchestrator", "system", "success")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            log_action("error", str(e), "orchestrator", "failure")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
