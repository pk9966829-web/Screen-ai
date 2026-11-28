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
- Screenshot
- Windows Clock timer shortcut (timer entry is manual)

Unsupported commands return `supported=false` and `executed=false`. No shell execution is available.

## Boundaries and next steps

This is the native desktop executor bridge, not the missing separately packaged standalone VOSI agent. The standalone archive/package must be supplied and audited before it can be wired in. Next work is to extend safe command coverage, add verified execution receipts and action history, and connect the paired-device task runtime to native desktop capabilities without allowing remote clients to execute PC commands.
