# AI Employee Vault — Bronze Tier

A local-first Personal AI Employee powered by Claude Code and Obsidian.

## Quick Start

```bash
# Install dependencies
uv sync

# Run both watcher + orchestrator
uv run main.py

# Or run separately
uv run main.py watcher       # File System Watcher only
uv run main.py orchestrator  # Orchestrator only
```

## How It Works

1. **Drop a file** into `/Inbox` — the File System Watcher detects it
2. A markdown action file is created in `/Needs_Action`
3. The **Orchestrator** picks it up and asks Claude Code to reason about it
4. Claude creates a `Plan.md` in `/Plans`
5. If approval is needed, a file lands in `/Pending_Approval`
6. Move approved files to `/Approved` — orchestrator executes the action
7. Completed tasks are archived in `/Done`

## Vault Structure

```
AI_Employee_Vault/
├── Dashboard.md          # Real-time status overview
├── Company_Handbook.md   # Rules of engagement for the AI
├── CLAUDE.md             # Agent Skills for Claude Code
├── Inbox/                # Drop files here to trigger actions
├── Needs_Action/         # Pending tasks (auto-created by watcher)
├── Plans/                # Plan.md files created by Claude
├── Pending_Approval/     # Actions requiring human approval
├── Approved/             # Move here to execute approved actions
├── Done/                 # Completed task archive
├── Logs/                 # JSON audit logs (one per day)
└── scripts/
    ├── base_watcher.py       # Abstract base class for watchers
    ├── filesystem_watcher.py # Monitors /Inbox for new files
    └── orchestrator.py       # Coordinates Claude Code processing
```

## Agent Skills

Claude Code skills are defined in `CLAUDE.md`:
- `/process-inbox` — Process all items in /Needs_Action
- `/create-plan` — Create a plan for a specific task
- `/update-dashboard` — Refresh Dashboard.md with current stats
- `/move-to-done` — Archive a completed task

## Architecture (Bronze Tier)

```
[/Inbox] ──(watchdog)──> [/Needs_Action] ──(orchestrator)──> [Claude Code]
                                                                    │
                                                              [/Plans/*.md]
                                                                    │
                                                         [/Pending_Approval]
                                                                    │
                                                     (human moves to /Approved)
                                                                    │
                                                              [/Done]
```
