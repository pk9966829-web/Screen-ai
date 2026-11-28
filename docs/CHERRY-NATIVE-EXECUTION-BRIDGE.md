# CHERRY AI Native Execution Agent Bridge

This branch connects the desktop chat UI to the existing allowlisted Windows command router.

## How it works

1. The desktop UI sends a command to `POST /execution-agent/execute` before sending a normal chat question.
2. The backend accepts native execution requests only from loopback clients (`127.0.0.1` / `::1`).
3. Commands are routed through `route_local_command` (allowlist only). Arbitrary shell commands are never passed to `cmd`, PowerShell, or `eval`.
4. Supported commands return an execution result. Unsupported requests fall through to normal CHERRY AI chat/screen assistance.
5. Shutdown/restart remain confirmation-required and are never executed by this bridge.
6. Remote / LAN requests to `/ask` cannot trigger local PC command routing.

## Endpoints

- `GET /execution-agent/status`: reports native executor availability, supported capability groups, and whether standalone agent routes are mounted.
- `POST /execution-agent/execute`: loopback-only native command execution. Body: `{ "command": "open YouTube" }`.

## Supported native actions (current router)

- Open allowlisted apps, folders, websites
- YouTube, Google, Flipkart, Amazon search
- Basic arithmetic
- Set volume, volume up/down, mute toggle
- Lock PC
- Open Wi-Fi/Bluetooth settings
- Launch a fixed allow-list of Windows apps (Calculator, Notepad, Explorer, Task Manager, Paint, Edge, Chrome, Office apps)
- Open validated HTTPS pages in the default browser
- Screenshot
- Windows Clock timer shortcut (timer entry is manual)

Unsupported commands return `supported=false` and `executed=false`. No shell execution is available.

## Boundaries and next steps

## Paired Windows task executor

The Windows desktop UI already has a secure pairing panel and worker loop:
- Pairing code is one-time and expires after five minutes.
- Device bearer token is stored through Windows Credential Manager.
- The app sends a heartbeat every 60 seconds and polls available tasks every 15 seconds.
- Tasks are claimed by the paired desktop, executed through fixed Tauri commands, and reported to the task ledger.
- Sensitive shutdown/restart requests are shown as a local confirmation dialog before approval is sent; the native OS command still requires the explicit confirmed flag.

New desktop task capabilities added in this change:
- `device.app.launch`: fixed executable allow-list; no arbitrary executable paths or shell strings.
- `device.browser.open_url`: HTTPS only, rejects embedded credentials, control/whitespace and overlong URLs.

The task planner checks that a matching online paired device advertises the capability before queuing a task. Multi-step tasks remain sequential in the durable runtime. The executor reports the native adapter's success message in its receipt; this confirms the native API accepted the action, not that a human-visible page finished loading.

## Standalone agent package

The standalone execution-agent package is not present in this repository tree. It must be provided as a release/archive or repository path before integration. It will be inspected for its process model, permissions, network endpoints, update mechanism, and shell/command surface before any code is connected. No availability claim is made for that separate package.
