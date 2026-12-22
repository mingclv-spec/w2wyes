# w2wyes

Personal WeChat ↔ personal WhatsApp on Windows. A standalone local prototype for configurable one-to-one conversation mappings, bidirectional preview, manual clipboard handoff and read-only accessibility diagnostics.

**Status: v0.1 prototype.** Automatic forwarding is not implemented yet. The actual installed Windows clients must be inspected and tested first. This project does not require P50 or an external server.

## Quick start

1. Install Python 3.11+ with Tkinter on Windows (no additional Python packages required).
2. Clone this repository or download the source ZIP from GitHub.
3. Open both desktop messaging clients, signed in, with owner-controlled test conversations.
4. Double-click `Start-Bridge.cmd`.
5. Add a pair using the exact conversation names, select it, and start preview.
6. Choose a direction, paste a copied test message and preview the destination. Manual handoff copies it to your clipboard; you must verify the recipient and send it yourself.
7. Run **Check installed apps / accessibility**. Review the generated local report before sharing it privately for calibration; it does not include chat text or contact names.

## Development tests

```sh
python -m unittest -v test_bridge.py
````

Eight core tests passed in the development environment. Windows GUI/diagnostic compatibility is not yet verified on the target T14. See [README.txt](README.txt) for detailed instructions and limitations.

## Privacy and safety

- Only configured one-to-one pairs; no credentials, live messages or conversation history committed.
- Configuration and reports are stored locally outside the repository in the user's local application data folder.
- No code injection, unsupported protocol reverse engineering, account automation or automatic sending in this version.
- Future live automation must verify the exact destination, distinguish inbound/outbound messages, prevent loops and duplicates, and fail closed on ambiguous state. Personal-client automation can break after updates or lead to account restrictions.
