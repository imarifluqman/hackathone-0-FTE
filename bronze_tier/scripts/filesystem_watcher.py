"""File System Watcher - Monitors /Inbox folder for new files and creates action items."""

import shutil
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("FileSystemWatcher")

# Default vault path - change this to your vault location
VAULT_PATH = Path(__file__).resolve().parent.parent


class InboxHandler(FileSystemEventHandler):
    """Watches /Inbox for new files and creates action items in /Needs_Action."""

    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.needs_action = vault_path / "Needs_Action"
        self.logs_dir = vault_path / "Logs"
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def on_created(self, event):
        if event.is_directory:
            return

        source = Path(event.src_path)
        # Skip hidden files and temporary files
        if source.name.startswith(".") or source.name.startswith("~"):
            return

        logger.info(f"New file detected: {source.name}")
        # Small delay to let the file finish writing
        time.sleep(0.5)
        self._create_action_file(source)
        self._log_action("file_detected", source.name)

    def _create_action_file(self, source: Path):
        """Create a markdown action file in /Needs_Action from the dropped file."""
        timestamp = datetime.now(timezone.utc).isoformat()
        safe_name = source.stem.replace(" ", "_")

        # If the source is already a markdown file, copy and add metadata
        if source.suffix == ".md":
            content = source.read_text(encoding="utf-8", errors="replace")
            action_content = f"""---
type: file_drop
original_name: {source.name}
received: {timestamp}
priority: normal
status: pending
---

## Original Content

{content}

## Suggested Actions
- [ ] Review content
- [ ] Take appropriate action
- [ ] Move to /Done when complete
"""
        else:
            # For non-markdown files, create a metadata file
            try:
                file_size = source.stat().st_size
            except OSError:
                file_size = 0

            action_content = f"""---
type: file_drop
original_name: {source.name}
size: {file_size} bytes
received: {timestamp}
priority: normal
status: pending
---

## File Details
- **Name:** {source.name}
- **Size:** {file_size} bytes
- **Type:** {source.suffix or 'unknown'}

## Suggested Actions
- [ ] Review file
- [ ] Process as needed
- [ ] Move to /Done when complete
"""
            # Also copy the actual file to Needs_Action
            dest_file = self.needs_action / source.name
            shutil.copy2(source, dest_file)

        # Write the action markdown file
        action_path = self.needs_action / f"FILE_{safe_name}.md"
        action_path.write_text(action_content, encoding="utf-8")
        logger.info(f"Action file created: {action_path.name}")

    def _log_action(self, action_type: str, target: str):
        """Log the action to /Logs."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        log_file = self.logs_dir / f"{today}.json"

        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action_type": action_type,
            "actor": "filesystem_watcher",
            "target": target,
            "result": "success",
        }

        # Append to daily log
        entries = []
        if log_file.exists():
            try:
                entries = json.loads(log_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                entries = []

        entries.append(log_entry)
        log_file.write_text(
            json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8"
        )


def main():
    inbox_path = VAULT_PATH / "Inbox"
    inbox_path.mkdir(parents=True, exist_ok=True)

    handler = InboxHandler(VAULT_PATH)
    observer = Observer()
    observer.schedule(handler, str(inbox_path), recursive=False)

    logger.info(f"Watching: {inbox_path}")
    logger.info("Drop files into /Inbox to create action items.")
    logger.info("Press Ctrl+C to stop.")

    observer.start()
    try:
        while observer.is_alive():
            observer.join(timeout=1)
    except KeyboardInterrupt:
        logger.info("Stopping watcher...")
        observer.stop()
    observer.join()
    logger.info("Watcher stopped.")


if __name__ == "__main__":
    main()
