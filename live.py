"""Local, session-only bridge. No clipboard, simulated keystrokes or disk history."""
import time
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Row:
    key: tuple
    incoming: bool
    text: str


class Session:
    def __init__(self, clients, send=False):
        self.clients = clients
        self.send = send
        self.previous = [c.read() for c in clients]
        self.recent = deque(maxlen=256)
        self.seen = [set(rows) for rows in self.previous]
        self.stopped = False

    def tick(self):
        if self.stopped:
            return []
        try:
            return self._tick()
        except Exception:
            self.stopped = True
            raise

    def _tick(self):
        now = [c.read() for c in self.clients]
        pending = []
        for i, (old, new) in enumerate(zip(self.previous, now)):
            if not old or not new or len({r.key for r in new}) != len(new):
                raise ValueError("Missing or ambiguous message rows.")
            overlap = next((n for n in range(min(len(old), len(new)), 0, -1)
                            if old[-n:] == new[:n]), 0)
            if not overlap:
                raise ValueError("History changed or scrolled. Restart monitoring.")
            for row in new[overlap:]:
                if row in self.seen[i]:
                    raise ValueError("A previous row reappeared. Check scroll position.")
                self.seen[i].add(row)
                if row.incoming and row.text not in self.recent:
                    if not row.text.strip() or len(row.text) > 2000 or any(ord(x)<32 for x in row.text):
                        raise ValueError("Only single-line plain text is supported.")
                    pending.append((i, row.text))
        self.previous = now
        if self.send and pending:
            if len(pending) != 1:
                raise ValueError("Multiple arrivals. Review manually.")
            i, text = pending[0]
            if any(c.read() != snapshot for c, snapshot in zip(self.clients, now)):
                raise ValueError("Conversation changed before send.")
            if self.recent and time.monotonic() - self.last < 5:
                raise ValueError("Rate limit. Review manually.")
            self.recent.append(text)
            self.last = time.monotonic()
            self.clients[1-i].send(text)
        return pending


def uid(w):
    return tuple(w.element_info.element.GetRuntimeId() or ())


def title_control(w, name):
    if w.window_text() != name or not w.is_visible():
        return False
    parent = w.parent()
    for _ in range(20):
        if parent is None:
            return False
        kind = parent.element_info.control_type
        if kind in ("List", "ListItem", "Tree", "TreeItem", "DataGrid", "DataItem"):
            return False
        if kind == "Window":
            return True
        parent = parent.parent()
    return False


def signature(w):
    e = w.element_info
    return e.control_type, e.class_name, e.automation_id


def unique(items, label):
    items = list(items)
    if len(items) != 1:
        raise ValueError(f"Expected one {label}, found {len(items)}.")
    return items[0]


class Client:
    """Bind to one open window and stable UIA elements, never the foreground app."""
    def __init__(self, app, name):
        import psutil
        from pywinauto import Desktop
        self.app, self.name = app, name
        self.psutil = psutil
        self.allowed = ({"weixin.exe", "wechat.exe"} if app == "WeChat"
                        else {"whatsapp.root.exe", "whatsapp.exe"})
        candidates = []
        for w in Desktop(backend="uia").windows():
            try:
                if self.owned(w) and w.is_visible():
                    candidates.append(w)
            except psutil.Error:
                continue
        matches = []
        for w in candidates:
            headers = [x for x in w.descendants(control_type="Text")
                       if title_control(x, name)]
            matches.extend((w, h) for h in headers)
        self.window, header = unique(matches, app + " visible conversation title")
        self.header = uid(header)
        nodes = self.window.descendants()
        samples = [unique((x for x in nodes if x.window_text() == marker and x.is_visible()),
                          app + " " + marker) for marker in ("W2W-IN", "W2W-OUT")]

        def path(w):
            chain = [w]
            for _ in range(15):
                if chain[-1] == self.window:
                    break
                chain.append(chain[-1].parent())
            return chain
        left, right = map(path, samples)
        common = next((x for x in left if x in right), None)
        if common is None or common in samples:
            raise ValueError(app + " cannot isolate message rows.")
        samples = [chain[chain.index(common)-1] for chain in (left, right)]
        self.incoming, self.outgoing = map(signature, samples)
        if self.incoming == self.outgoing or samples[0].parent() != samples[1].parent():
            raise ValueError(app + " needs distinct incoming/outgoing controls in one history.")
        self.history = samples[0].parent()
        if not self.header or not uid(self.history) or self.history == self.window:
            raise ValueError(app + " lacks a stable conversation container.")
        self.history_id = uid(self.history)
        self.confirm()
        rows = self.read()
        for marker, direction in (("W2W-IN", True), ("W2W-OUT", False)):
            if not any(r.text == marker and r.incoming == direction for r in rows):
                raise ValueError(app + " could not verify marker direction.")

    def owned(self, w):
        p = self.psutil.Process(w.process_id())
        if p.name().lower() in self.allowed:
            return True
        return (self.app == "WhatsApp" and p.name().lower() == "msedgewebview2.exe"
                and any(a.name().lower() in self.allowed for a in p.parents()))

    def confirm(self):
        if self.history.top_level_parent() != self.window:
            raise ValueError(self.app + " history detached.")
        if not self.owned(self.window) or not self.window.is_visible() or not self.history.is_visible():
            raise ValueError(self.app + " window unavailable.")
        headers = [x for x in self.window.descendants(control_type="Text")
                   if title_control(x, self.name)]
        if (uid(unique(headers, self.app + " title")) != self.header
                or uid(self.history) != self.history_id):
            raise ValueError(self.app + " conversation changed.")

    def read(self):
        self.confirm()
        rows = []
        for w in self.history.children():
            sig = signature(w)
            if sig in (self.incoming, self.outgoing) and w.is_visible():
                if not uid(w):
                    raise ValueError("Unstable message identity.")
                text = w.window_text()
                if not text:
                    text = unique((x.window_text() for x in w.descendants(control_type="Text")
                                   if x.is_visible() and x.window_text()), "plain text message")
                rows.append(Row(uid(w), sig == self.incoming, text))
        if not rows:
            raise ValueError(self.app + " has no readable calibrated rows.")
        return rows

    def composer(self):
        self.confirm()
        edit = unique((w for w in self.window.descendants(control_type="Edit")
                       if w.is_visible() and w.is_enabled() and
                       w.element_info.name.strip().casefold() in
                       ("message", "type a message", "输入消息", "消息", "输入信息")), "message editor")
        if not uid(edit):
            raise ValueError("Unstable editor.")
        return edit

    def send(self, text):
        edit = self.composer()
        if edit.iface_value.CurrentValue != "":
            raise ValueError("Existing draft. Review manually.")
        self.confirm()
        edit.iface_value.SetValue(text)
        button = unique((w for w in self.window.descendants(control_type="Button")
                         if w.is_visible() and w.is_enabled() and
                         w.window_text().strip().casefold() in ("send", "发送", "发送(s)")), "Send button")
        current = self.composer()
        if uid(current) != uid(edit) or current.iface_value.CurrentValue != text:
            raise ValueError("Draft changed. Review manually.")
        self.confirm()
        button.iface_invoke.Invoke()
        if self.composer().iface_value.CurrentValue:
            raise ValueError("Send unconfirmed. Check draft. No retry.")


def open_live(root, pair):
    import tkinter as tk
    from tkinter import ttk, messagebox
    win = tk.Toplevel(root)
    win.title("Local text bridge")
    win.transient(root)
    win.grab_set()
    session = None
    verified = set()
    route = f"WeChat {pair.wechat} ↔ WhatsApp {pair.whatsapp}"
    ttk.Label(win, text=route, wraplength=480).pack(padx=16, pady=12)
    ttk.Label(win, wraplength=470, text=(
        "Use only private test chats with unique names. In BOTH chats, have the other "
        "person send W2W-IN and send W2W-OUT yourself. Keep both samples visible at the "
        "bottom. Close other chat windows. Verify the selected chats and do not scroll, "
        "type or switch conversations while running. Start with Monitor.\n\n"
        "Only new single-line text is supported. Repeated text may be skipped. "
        "Stop before changing chats. A failed send may leave a draft.")).pack(padx=16)
    status = tk.StringVar(value="Stopped")
    ttk.Label(win, textvariable=status, wraplength=470).pack(pady=12)
    bar = ttk.Frame(win)
    bar.pack(pady=14)

    def stop(reason="Stopped"):
        nonlocal session
        if session:
            session.stopped = True
        session = None
        status.set(reason)
        for b in starts:
            b.configure(state="normal")
        if len(verified) != 2:
            starts[-1].configure(state="disabled")

    def error(exc):
        reason = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        if isinstance(exc, ImportError):
            reason = "Install requirements-live.txt first."
        verified.clear()
        stop("Stopped — " + reason)

    def poll(active):
        if active is not session:
            return
        try:
            for i, text in active.tick():
                if not active.send:
                    verified.add(i)
                status.set(("Send requested" if active.send else "Observed") +
                           " from " + active.clients[i].app + " — " + text[:100])
            win.after(1500, poll, active)
        except Exception as exc:
            error(exc)

    def start(send):
        nonlocal session
        if send and not messagebox.askyesno("Enable automatic sending?",
                route + "\nBoth directions will send real messages. Confirm both open test chats.", parent=win):
            return
        try:
            import pywinauto
            clients = [Client("WeChat", pair.wechat), Client("WhatsApp", pair.whatsapp)]
            if send:
                for client in clients:
                    client.composer()
            session = Session(clients, send)
            for b in starts:
                b.configure(state="disabled")
            status.set("Automatic sending ON" if send else "Monitoring only — waiting for new messages")
            win.after(1500, poll, session)
        except Exception as exc:
            error(exc)

    starts = [ttk.Button(bar, text="OCR preview", command=lambda: ocr_preview(win, status)),
              ttk.Button(bar, text="Monitor only", command=lambda: start(False)),
              ttk.Button(bar, text="Start forwarding", command=lambda: start(True))]
    for button in starts + [ttk.Button(bar, text="Stop", command=stop)]:
        button.pack(side="left", padx=5)
    stop("Monitor one incoming test message per side to unlock forwarding.")
    win.protocol("WM_DELETE_WINDOW", lambda: (stop(), win.destroy()))


def ocr_preview(win, status):
    """One user-selected region on the primary screen. Never a source for sending."""
    import tkinter as tk
    try:
        from PIL import ImageGrab, ImageTk
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
        shot = ImageGrab.grab()
    except ImportError:
        status.set("Install requirements-ocr.txt for optional local OCR.")
        return
    overlay = tk.Toplevel(win)
    overlay.attributes("-fullscreen", True)
    canvas = tk.Canvas(overlay, highlightthickness=0, cursor="crosshair")
    canvas.pack(fill="both", expand=True)
    overlay.update_idletasks()
    width, height = canvas.winfo_width(), canvas.winfo_height()
    photo = ImageTk.PhotoImage(shot.resize((width, height)))
    canvas.image = photo
    canvas.create_image(0, 0, anchor="nw", image=photo)
    canvas.create_text(20, 20, anchor="nw", text="Drag over test message only. Esc cancels.",
                       fill="red", font=("Segoe UI", 14, "bold"))
    start = []
    rect = canvas.create_rectangle(0, 0, 0, 0, outline="red", width=2)

    def close(event=None):
        overlay.destroy()
        win.grab_set()

    def finish(event):
        close()
        if not start:
            return
        x, y = start
        x1, x2 = sorted([x, event.x])
        y1, y2 = sorted([y, event.y])
        if x2-x1 < 8 or y2-y1 < 8:
            return
        box = (int(x1*shot.width/width), int(y1*shot.height/height),
               int(x2*shot.width/width), int(y2*shot.height/height))
        try:
            pixels = np.asarray(shot.crop(box).convert("RGB"))[:, :, ::-1].copy()
            result, _ = RapidOCR()(pixels)
            status.set("OCR preview only — " + (" ".join(r[1] for r in result or [])[:160] or "No text"))
        except Exception as exc:
            status.set("OCR failed — " + type(exc).__name__)

    canvas.bind("<ButtonPress-1>", lambda e: start.extend([e.x, e.y]))
    canvas.bind("<B1-Motion>", lambda e: canvas.coords(rect, *start, e.x, e.y) if start else None)
    canvas.bind("<ButtonRelease-1>", finish)
    overlay.bind("<Escape>", close)
    overlay.grab_set()
    overlay.focus_set()
