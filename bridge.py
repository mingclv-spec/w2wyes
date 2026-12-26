"""Windows control panel — safe preview and assisted text handoff."""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from bridge_core import detection_summary, Pair, load_pairs, store_pairs, add_pair, DryRunRouter

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "T14ChatBridge"
CONFIG = DATA / "pairs.json"

class App:
    def __init__(self, root):
        self.root = root
        root.title("T14 Chat Bridge — Preview")
        root.geometry("740x705")
        root.minsize(620, 600)
        self.router = DryRunRouter()
        self.current = None
        self.last = None
        self.pairs = []
        try:
            self.pairs = load_pairs(CONFIG)
        except Exception:
            messagebox.showerror("Configuration", "Could not read saved pairs. Existing configuration was left intact.")
            root.destroy()
            return
        style = ttk.Style(root)
        style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 10, "bold"))
        panel = ttk.Frame(root, padding=20)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="WeChat ↔ WhatsApp", style="Title.TLabel").pack(anchor="w")
        ttk.Label(panel, text="One-to-one conversation mapping · local only · live mode requires separate activation").pack(anchor="w", pady=(2, 14))
        pairs_frame = ttk.LabelFrame(panel, text="Conversation pairs", padding=10)
        pairs_frame.pack(fill="x")
        self.list = ttk.Treeview(pairs_frame, columns=("wechat","whatsapp"), show="headings", height=4, selectmode="browse")
        self.list.heading("wechat", text="WeChat conversation")
        self.list.heading("whatsapp", text="WhatsApp conversation")
        self.list.column("wechat", width=290)
        self.list.column("whatsapp", width=290)
        self.list.pack(fill="x")
        self.list.bind("<<TreeviewSelect>>", self.select)
        actions = ttk.Frame(pairs_frame)
        actions.pack(fill="x", pady=(8,0))
        for title, action in [("Add pair", self.add), ("Edit pair",self.edit), ("Remove pair",self.remove)]:
            ttk.Button(actions, text=title, command=action).pack(side="left", padx=(0,6))
        self.start_button = ttk.Button(actions, text="Start preview", command=self.start)
        self.start_button.pack(side="right")
        ttk.Button(actions, text="Pause", command=self.pause).pack(side="right", padx=6)
        self.status = tk.StringVar(value="Paused — select a conversation pair.")
        ttk.Label(panel, textvariable=self.status, style="Status.TLabel", wraplength=620).pack(anchor="w", pady=(12,6))
        preview = ttk.LabelFrame(panel, text="Text forwarding preview / manual handoff", padding=10)
        preview.pack(fill="both", expand=True, pady=(0,10))
        self.origin = tk.StringVar(value="WeChat")
        row = ttk.Frame(preview); row.pack(fill="x")
        ttk.Label(row, text="From:").pack(side="left")
        for name in ("WeChat", "WhatsApp"):
            ttk.Radiobutton(row, text=name, variable=self.origin, value=name, command=self.invalidate).pack(side="left", padx=10)
        ttk.Button(row, text="Paste copied text", command=self.paste).pack(side="right")
        self.text = tk.Text(preview, height=5, wrap="word", undo=True)
        self.text.pack(fill="both", expand=True, pady=(8,8))
        self.text.bind("<<Modified>>", self.modified)
        buttons = ttk.Frame(preview); buttons.pack(fill="x")
        ttk.Button(buttons, text="Preview destination", command=self.preview).pack(side="left")
        self.copy_button = ttk.Button(buttons, text="Copy for manual sending", state="disabled", command=self.copy)
        self.copy_button.pack(side="right")
        self.result = tk.StringVar(value="No message sent by this app.")
        ttk.Label(preview, textvariable=self.result, wraplength=620).pack(anchor="w", pady=(8,0))
        ttk.Button(panel, text="Live bridge / OCR", command=self.live).pack(anchor="w", pady=3)
        self.probe_button = ttk.Button(panel, text="Check installed apps / accessibility", command=self.probe)
        self.probe_button.pack(anchor="w")
        ttk.Label(panel, text="The check reads control types and counts only. The report contains no message text or contact names.", wraplength=620).pack(anchor="w", pady=(4,0))
        self.refresh()

    def index(self):
        sel = self.list.selection()
        return int(sel[0]) if sel else None
    def refresh(self):
        self.list.delete(*self.list.get_children())
        for i,p in enumerate(self.pairs):
            self.list.insert("", "end", iid=str(i), values=(p.wechat,p.whatsapp))
    def select(self, _=None):
        self.pause()
    def invalidate(self, _=None):
        self.last = None
        self.copy_button.configure(state="disabled")
    def modified(self, _=None):
        if self.text.edit_modified():
            self.invalidate()
            self.text.edit_modified(False)
    def ask(self, old=None):
        w = simpledialog.askstring("Conversation pair", "Exact WeChat contact or group name:", initialvalue=old.wechat if old else "", parent=self.root)
        if w is None: return None
        a = simpledialog.askstring("Conversation pair", "Exact WhatsApp contact or group name:", initialvalue=old.whatsapp if old else "", parent=self.root)
        if a is None: return None
        return Pair(w.strip(), a.strip())
    def change(self, edit=None):
        try:
            pair = self.ask(self.pairs[edit] if edit is not None else None)
            if pair is None: return
            updated = add_pair(self.pairs, pair, edit)
            store_pairs(CONFIG, updated)
            self.pairs = updated
            self.pause(); self.refresh()
        except (ValueError, OSError) as exc:
            messagebox.showerror("Cannot save", str(exc))
    def add(self): self.change()
    def edit(self):
        i = self.index()
        if i is not None: self.change(i)
    def remove(self):
        i = self.index()
        if i is None: return
        if not messagebox.askyesno("Remove pair", "Remove the selected mapping? No chat messages will be deleted."): return
        try:
            updated = self.pairs[:i] + self.pairs[i+1:]
            store_pairs(CONFIG, updated)
            self.pairs = updated
            self.pause(); self.refresh()
        except OSError as exc: messagebox.showerror("Cannot save", str(exc))
    def start(self):
        i = self.index()
        if i is None:
            messagebox.showinfo("Select pair", "Add or select a conversation pair first.")
            return
        pair = self.pairs[i]
        self.router.start(pair)
        self.invalidate()
        self.status.set("PREVIEW ACTIVE: " + pair.wechat + " ↔ " + pair.whatsapp)
    def pause(self):
        self.router.pause()
        self.invalidate()
        self.status.set("Paused — select a pair and start preview.")
        self.result.set("No message sent by this app.")
    def paste(self):
        try:
            value = self.root.clipboard_get()
        except tk.TclError:
            messagebox.showinfo("Clipboard", "No text is available in the clipboard.")
            return
        if len(value)>10000:
            messagebox.showerror("Clipboard", "Text exceeds the preview limit.")
            return
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
        self.invalidate()
    def preview(self):
        try:
            self.last = self.router.preview(self.origin.get(), self.text.get("1.0", "end-1c"))
            if self.last:
                self.result.set(f"Destination: {self.last.destination} / {self.last.destination_name}\nPreview only. Nothing has been sent.")
                self.copy_button.configure(state="normal")
        except ValueError as exc:
            messagebox.showinfo("Preview", str(exc))
    def copy(self):
        p = self.last
        if p is None or self.router.active is None: return
        if p.message != self.text.get("1.0", "end-1c") or p.source != self.origin.get():
            self.invalidate(); return
        if not messagebox.askokcancel("Manual handoff", f"Copy message to the clipboard for {p.destination} / {p.destination_name}? Open that exact conversation yourself, verify the recipient, paste and send manually."):
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(p.message)
        self.root.update_idletasks()
        self.invalidate()
        self.result.set("Copied. Verify the destination and send manually; no message was sent by this app.")
    def live(self):
        i = self.index()
        if i is None:
            messagebox.showinfo("Live bridge", "Select a conversation pair first.")
            return
        self.pause()
        from live import open_live
        open_live(self.root, self.pairs[i])

    def probe(self):
        if os.name != "nt":
            messagebox.showinfo("Windows required", "Run this check on the T14 Windows computer.")
            return
        DATA.mkdir(parents=True, exist_ok=True)
        report = DATA / "accessibility-report.json"
        self.probe_button.configure(state="disabled")
        self.status.set("Checking UI accessibility…")
        try:
            proc = subprocess.Popen(["powershell.exe","-NoProfile","-File",str(ROOT/"probe.ps1"),"-OutputPath",str(report)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except OSError as exc:
            self.probe_button.configure(state="normal")
            messagebox.showerror("Check failed", str(exc))
            return
        def poll():
            if proc.poll() is None:
                self.root.after(250, poll)
                return
            proc.communicate()
            self.probe_button.configure(state="normal")
            self.pause()
            if proc.returncode != 0 or not report.exists():
                messagebox.showerror("Check failed","PowerShell accessibility check did not complete. Run probe.ps1 manually from a trusted terminal; do not bypass your organization's execution policy.")
                return
            try:
                summary = detection_summary(report)
            except (OSError, ValueError, KeyError, TypeError):
                messagebox.showerror("Check failed", f"Could not read the report at {report}")
                return
            messagebox.showinfo("Window detection", (
                f"{summary}\n\nChat access is unverified. This version only supports "
                f"manual copying and sending.\n\nReport saved locally:\n{report}"
            ))
            os.startfile(str(DATA))
        self.root.after(250,poll)

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()

