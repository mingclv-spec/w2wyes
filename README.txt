T14 Chat Bridge — v0.1 (configuration, read-only check and assisted handoff)

IMPORTANT: this is not yet an automatic forwarding bridge. The actual Windows app
accessibility trees must be checked before a reliable live adapter can be built.
It does not inject code into either app, access credentials, send messages, or
monitor all conversations. No P50 or cloud service is needed.

1. On Windows T14, extract all files into a folder.
2. Python 3.11+ with Tkinter is required (python.org Windows installer). No
   additional Python packages are required.
3. Open and sign into personal WeChat and WhatsApp; use fictional test chats.
4. Double-click Start-Bridge.cmd.
5. Click Add pair, enter the exact WeChat and WhatsApp conversation names.
   You may save several independent pairs; select a single pair for preview.
6. Click Start preview. Copy a test message from its source app, Paste copied
   text, and Preview destination. Copy for manual sending only copies the text;
   you must select the correct destination chat, verify the recipient and send
   it yourself. Test the other direction. Pause stops preview routing.
7. Click Check installed apps / accessibility. Share only the generated
   accessibility-report.json with ChatGPT for the next implementation step.
   The probe only reports process names, app versions, control types/pattern
   counts, and no conversation text. If Windows blocks scripts, do not change
   security policy; report the error. Keep apps visible and a selected test
   chat open during the check. If app windows cannot be found, use the apps'
   native desktop versions or report details.
8. Configuration labels are locally saved in %LOCALAPPDATA%\T14ChatBridge.
   No message history is saved. Delete this folder to reset the configuration.

Test the actual UI accessibility with real Windows builds before allowing
automatic read/send. Future live mode must verify conversation identity before
each send, reject ambiguity, distinguish incoming/outgoing messages, use durable
provider/control IDs with outbox checkpoints, and stop on uncertain delivery.
An unlocked/awake Windows session may be needed. Automation of personal clients
can break after updates or lead to account restrictions. Only bridge selected
conversations with appropriate consent.

Local checks (developer): python -m unittest -v test_bridge.py
Developer test result: core tests passed; Windows GUI and probe require T14
verification. Automatic forwarding and live retries are not implemented yet.
