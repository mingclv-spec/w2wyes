# Windows test guide

Use Python 3.11 or 3.12 on the interactive Windows desktop. Run in PowerShell from the checkout.

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements-live.txt
    .\.venv\Scripts\python.exe -m unittest -v
    .\.venv\Scripts\python.exe bridge.py

Select a pair and choose Live bridge / OCR. Use two consenting one-to-one test chats with unique names. In each chat receive the exact text W2W-IN, then send W2W-OUT yourself. Keep both samples visible, with the history at its newest end. Choose Monitor only. Receive one new, different single-line test message in each app separately. Check both source labels and texts. Stop. If either is wrong, do not enable sending.

Start forwarding recalibrates and ignores existing rows. Confirm both destinations. Keep both apps visible, dedicated to these chats and untouched. Test one direction at a time, over five seconds apart. Stop before typing, switching, scrolling or minimizing. Verify delivery in the clients. Stop takes effect between polls. The UI may wait for an accessibility call to finish. No automatic retries. Check for leftover drafts after errors.

This is experimental. Display names and UI controls cannot prove account identity or prevent races with external changes. Use test data only. The adapter needs a unique visible title, distinct stable incoming/outgoing row signatures in a shared container, plain text, a named ValuePattern editor and an invokable send button. Unsupported layouts may stop or miss rows. Repeated text among the last 256 forwarded messages is skipped. No attachments, offline replay or delivery receipts. Never run multiple instances.

Optional OCR preview on the primary monitor requires the following command before launching.

    .\.venv\Scripts\python.exe -m pip install -r requirements-ocr.txt

Move the bridge aside. OCR preview captures the primary screen in memory. Drag over a test message to recognize the selected area locally. Escape cancels. OCR does not monitor or forward messages.
