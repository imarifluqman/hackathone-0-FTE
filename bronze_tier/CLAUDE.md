# AI Employee — Agent Skills & Instructions

## About This Project
This is a Personal AI Employee vault (Bronze Tier). Claude Code is the reasoning engine.
The vault is the memory and dashboard. All instructions and rules live here.

## Vault Structure
- `/Inbox` — Drop files here; the File System Watcher picks them up
- `/Needs_Action` — Tasks waiting to be processed
- `/Plans` — Plan.md files created before taking action
- `/Pending_Approval` — Actions requiring human approval
- `/Approved` — Human-approved actions ready to execute
- `/Done` — Completed tasks archive
- `/Logs` — JSON audit logs (one file per day)
- `/scripts` — Python watcher and orchestrator scripts

## Core Rules (from Company_Handbook.md)
1. Always read `Company_Handbook.md` before taking any action
2. Always create a `Plan.md` in `/Plans` before acting on a task
3. Flag payment-related messages for human approval (never auto-approve)
4. Log every action in `/Logs`
5. Move completed tasks to `/Done`
6. Be polite in all communications

---

## Agent Skills

### /process-inbox
Process all pending items in the /Needs_Action folder.

Steps:
1. List all `.md` files in `/Needs_Action`
2. Read `Company_Handbook.md` for current rules
3. For each file:
   a. Read and understand the task
   b. Run `/create-plan` to make a plan
   c. If the task requires approval, create a file in `/Pending_Approval`
   d. If the task is read-only/planning, complete it directly
4. Run `/update-dashboard` when done

---

### /create-plan
Create a structured plan for a specific task file.

Steps:
1. Read the task file content
2. Identify the task type (email, file, payment, request, etc.)
3. Check `Company_Handbook.md` for relevant rules
4. Create `/Plans/PLAN_<task-name>_<date>.md` with:
   - **Objective:** What needs to be accomplished
   - **Type:** email / file / payment / other
   - **Requires Approval:** yes / no
   - **Steps:** Numbered checklist of actions
   - **Risk Level:** low / medium / high
5. Update the original task file's `status` frontmatter to `planned`

---

### /update-dashboard
Refresh Dashboard.md with current vault statistics.

Steps:
1. Count files in `/Needs_Action` (pending)
2. Count files in `/Pending_Approval` (awaiting approval)
3. Count files in `/Done` (completed)
4. Read the last 10 entries from today's log in `/Logs`
5. Rewrite `Dashboard.md` with updated counts and recent activity

---

### /move-to-done
Archive a completed task to the /Done folder.

Steps:
1. Read the task file to confirm it is complete
2. Move the file from its current location to `/Done/<filename>`
3. Log the completion: `{"action": "task_completed", "file": "<name>"}`
4. Run `/update-dashboard` to refresh counts

---

### /review-pending-approval
Review items in /Pending_Approval and present them for human decision.

Steps:
1. List all files in `/Pending_Approval`
2. For each file, display:
   - Action type and description
   - Amount (if payment)
   - Expiry time
3. Ask the human to approve (move to `/Approved`) or reject (move to `/Rejected`)
4. Do NOT execute any sensitive action until the file is in `/Approved`
