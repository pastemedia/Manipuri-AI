"""Run locally with pythonw. All Tk interactions stay on the main thread."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import messagebox

from feedback import Feedback
from phrasing import PRACTICE_PROMPTS

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT/".work"
HOME = WORK/"personal"
GENERAL_ROUNDS = ("round4", "round3")
LONGEI_ROUNDS = ("round6", "round5")
INK, TEAL, BG, MUTE = "#153532", "#076956", "#f4f6f1", "#496662"
PROMPTS = [
    *PRACTICE_PROMPTS,
    "What is your name?", "How are you?", "Where do you live?",
    "I live in Manipur.", "Please give me some water.",
    "We are going to the market.", "I do not understand.",
    "Today is a holiday.", "Thank you for your help.", "What time is it?",
    "It is raining outside.", "Have you eaten?", "I will call you later.",
    "The children are playing.", "Please close the door.",
    "I am learning English.", "See you tomorrow."
]


def worker(commands, replies, base):
    try:
        from personal import Personal
        trainer = Personal(base, WORK/"bpcc", HOME)
        trainer.recover()
        result = "Off"
        if not (HOME/"pause-practice.txt").exists():
            try:
                result, _ = trainer.practice()
            except Exception as exc:
                result = "Skipped (" + type(exc).__name__ + ")"
        replies.put(("ready", trainer.version, trainer.trained, result))
        while True:
            task = commands.get()
            if task[0] == "close":
                trainer.db.close()
                replies.put(("closed",))
                return
            if task[0] == "draft":
                _, en, raw, version = task
                replies.put(("draft", en, version, *trainer.translate(en, raw)))
            if task[0] == "teach":
                result = trainer.teach(task[1])
                replies.put(("taught", result))
    except Exception as exc:
        # No user text or stack traces in logs.
        replies.put(("error", type(exc).__name__))


class Desk:
    def __init__(self, root, base):
        self.root = root
        self.commands, self.replies = queue.Queue(), queue.Queue()
        self.db = Feedback(HOME/"feedback.sqlite")
        self.ready = self.closing = False
        self.index = self.serial = self.pending = 0
        self.model, self.draft = "", ""
        self.active = None
        suffix = ""
        self.prompts = PROMPTS
        if base.name in LONGEI_ROUNDS:
            suffix = f" · Round {base.name[5:]} · Longei"
            self.prompts = ["Water", "Book", "Where", "From where", "Tea", "Market", *PROMPTS]
        elif base.name in GENERAL_ROUNDS:
            suffix = f" · Round {base.name[5:]} + Grammar"
        root.title("Mayek · Personal training" + suffix)
        root.configure(bg=BG)
        root.geometry("840x" + str(min(824, root.winfo_screenheight()-80)))
        if os.name == "nt" and root.winfo_screenheight() < 950:
            root.state("zoomed")
        root.minsize(680, 590)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.option_add("*Font", "{Segoe UI} 11")
        canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        bar = tk.Scrollbar(root, command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self.body = tk.Frame(canvas, bg=BG, padx=22, pady=12)
        view = canvas.create_window(0,0,anchor="nw",window=self.body)
        def resize(event):
            canvas.itemconfigure(view, width=event.width,
                                 height=max(event.height,self.body.winfo_reqheight()))
        canvas.bind("<Configure>",resize)
        self.body.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>",lambda e:canvas.yview_scroll(-int(e.delta/120), "units"))

        def row(top=4):
            frame = tk.Frame(self.body, bg=BG)
            frame.pack(fill="x", pady=(top, 2))
            return frame

        def label(parent, text, size=11, color=INK, bold=False, **kwargs):
            return tk.Label(parent, text=text, bg=BG, fg=color, anchor="w",
                            font=("Segoe UI",size,"bold" if bold else "normal"),**kwargs)

        def button(parent, text, command, primary=False):
            return tk.Button(parent, text=text, command=command, relief="flat",
                             bg=TEAL if primary else "#dfebe5", fg="white" if primary else TEAL,
                             activebackground="#b9dacf", activeforeground=INK, padx=12, pady=3,
                             font=("Segoe UI",10,"bold"), cursor="hand2")

        def box(lines, font, readonly=False):
            w = tk.Text(self.body, height=lines, wrap="word", undo=True, font=font,
                        padx=10, pady=6, bg="#e3eeea" if readonly else "white", fg=INK,
                        relief="flat", highlightthickness=1, highlightbackground="#c6d9d3",
                        highlightcolor=TEAL, insertbackground=INK)
            w.pack(fill="both", expand=True)
            return w

        head = row(0)
        label(head, "Teach Mayek", 21, bold=True).pack(side="left")
        self.count = label(head, "", 10, TEAL, True)
        self.count.pack(side="right")
        label(self.body, "Enter a sentence or use a prompt. Fix the draft below, then press Teach. Your work stays on this PC.",
              10, MUTE).pack(fill="x")
        line = row()
        label(line, "English", bold=True).pack(side="left")
        button(line, "New sentence", self.new).pack(side="right")
        button(line, "Next prompt →", self.next).pack(side="right", padx=6)
        self.source = box(2, ("Segoe UI",13))
        self.source.bind("<<Modified>>", self.changed)
        self.source.bind("<Control-Return>", lambda e: self.request())
        line = row()
        self.origin = label(line, "Model draft", bold=True)
        self.origin.pack(side="left")
        self.translate = button(line, "Translate", self.request, True)
        self.translate.pack(side="right")
        self.test = button(line, "Test without memory", lambda: self.request(True))
        self.test.pack(side="right", padx=6)
        self.preview = box(2, ("Noto Sans Meetei Mayek",15), True)
        self.preview.config(state="disabled")
        line = row()
        label(line, "Your Meitei Mayek correction", bold=True).pack(side="left")
        button(line, "Clear draft", lambda: self.replace(self.target,"")).pack(side="right")
        self.target = box(3, ("Noto Sans Meetei Mayek",17))
        self.target.bind("<Control-Return>", lambda e:self.save())
        keys = row(7)
        for c in range(12):
            keys.columnconfigure(c, weight=1, uniform="key")
        symbols = [chr(i) for i in range(0xabc0,0xabee)] + ["?", ","]
        for i,s in enumerate(symbols):
            display = "◌"+s if 0xabe3<=ord(s)<=0xabea or ord(s)==0xabed else s
            tk.Button(keys, text=display, command=lambda t=s:self.insert(t), takefocus=False,
                      font=("Noto Sans Meetei Mayek",13), fg=INK, bg="white",
                      relief="flat", cursor="hand2", pady=0).grid(
                          row=i//12, column=i%12, padx=1, pady=1, sticky="ew")
        line = row()
        self.teach = button(line, "Teach   Ctrl+Enter", self.save, True)
        self.teach.pack(side="right")
        button(line,"Space", lambda:self.insert(" ")).pack(side="left")
        button(line,"⌫ Backspace", self.backspace).pack(side="left", padx=5)
        button(line,"Last correction", self.last).pack(side="left")
        self.status = label(self.body, "Loading the local model…", 10, TEAL, True,
                            wraplength=625, justify="left")
        self.status.pack(fill="x",pady=(6,0))
        self.update_count()
        self.set_source(self.prompts[0])
        self.set_enabled()
        threading.Thread(target=worker,args=(self.commands,self.replies,base),daemon=True).start()
        root.after(80,self.poll)

    @staticmethod
    def text(widget):
        return widget.get("1.0","end-1c").strip()

    @staticmethod
    def replace(widget, value):
        widget.delete("1.0","end")
        widget.insert("1.0",value)
        widget.edit_reset()

    def set_enabled(self):
        for b in [self.translate,self.test]:
            b.configure(state="normal" if self.ready and not self.closing else "disabled")
        self.teach.configure(state="normal" if self.ready and not self.closing else "disabled")

    def update_count(self):
        n = self.db.db.execute("SELECT count(*) FROM events").fetchone()[0]
        self.count.config(text=str(n)+" saved  ·  Offline")

    def clear_result(self):
        self.serial += 1
        self.draft = ""
        self.preview.config(state="normal")
        self.replace(self.preview,"")
        self.preview.config(state="disabled")
        self.replace(self.target,"")
        self.origin.config(text="Model draft")

    def changed(self, event=None):
        if self.source.edit_modified():
            self.source.edit_modified(False)
            self.clear_result()

    def set_source(self, text):
        self.replace(self.source,text)
        self.source.edit_modified(False)
        self.clear_result()

    def insert(self, s):
        if self.target.tag_ranges("sel"):
            self.target.delete("sel.first","sel.last")
        self.target.insert("insert",s)
        self.target.focus_set()
        self.target.see("insert")

    def backspace(self):
        if self.target.tag_ranges("sel"):
            self.target.delete("sel.first","sel.last")
        elif self.target.compare("insert",">","1.0"):
            self.target.delete("insert-1c","insert")
        self.target.focus_set()

    def new(self):
        self.set_source("")
        self.source.focus_set()

    def next(self):
        self.index = (self.index+1)%len(self.prompts)
        self.set_source(self.prompts[self.index])
        self.request()

    def last(self):
        row = self.db.db.execute("SELECT body FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        if row:
            import json
            item = json.loads(row[0])
            self.set_source(item['en'])
            self.replace(self.target, item['mni'])
            self.origin.config(text="Last submission · edit and teach again to update it")
        else:
            self.status.config(text="No corrections saved yet.")

    def request(self, raw=False):
        en = self.text(self.source)
        if en and self.ready and not self.closing:
            self.serial += 1
            # A second translation can replace an untouched draft, never a user's edit.
            current = self.text(self.target)
            self.active = current if current in ("", self.draft) else None
            self.origin.config(text="Translating…")
            self.commands.put(("draft",en,raw,self.serial))
        return "break"

    def save(self):
        en, mni = self.text(self.source), self.text(self.target)
        if self.closing or not self.ready:
            return "break"
        if not en or not mni:
            self.status.config(text="Enter the English sentence and your correction first.")
            return "break"
        self.serial += 1
        try:
            row = self.db.submit(en, mni, model=self.model, draft=self.draft)
        except Exception:
            self.status.config(text="Could not save. Keep this window open and check free disk space.")
            return "break"
        self.update_count()
        self.pending += 1
        self.commands.put(("teach",row))
        self.status.config(text="Saved on this PC. Learning in the background…")
        return "break"

    def poll(self):
        while not self.replies.empty():
            event,*args = self.replies.get()
            if event == "ready":
                self.ready = True
                self.model = args[0]
                self.root.title(self.root.title() + " · Auto practice · " + args[2])
                self.set_enabled()
                self.status.config(text="Ready · You can type or use the Meitei Mayek keys.")
                if not self.text(self.target):
                    self.request()
            elif event == "draft":
                en, version, output, label = args
                if version != self.serial or en!=self.text(self.source):
                    continue
                self.draft = output
                self.origin.config(text=label, font=("Segoe UI",10,"bold"))
                self.preview.config(state="normal")
                self.replace(self.preview,output)
                self.preview.config(state="disabled")
                if self.text(self.target) == self.active:
                    self.replace(self.target, "" if label.startswith("Raw model ·") else output)
            elif event == "taught":
                self.pending -= 1
                self.status.config(text=args[0])
            elif event == "error":
                self.ready = False
                self.pending = 0
                self.set_enabled()
                self.status.config(text="Model unavailable ("+args[0]+"). Previous corrections stay on disk. Reopen to retry.")
                if self.closing:
                    self.root.destroy()
                    return
            elif event == "closed":
                self.root.destroy()
                return
        self.root.after(80,self.poll)

    def close(self):
        if self.closing:
            return
        self.closing = True
        self.set_enabled()
        self.db.close()
        if not self.ready:
            self.root.destroy()
            return
        self.status.config(text="Finishing saved updates…")
        self.commands.put(("close",))


def select_base(work, longei=False):
    # Only use the candidate explicitly selected after evaluation, never a partial save.
    for name in (LONGEI_ROUNDS if longei else GENERAL_ROUNDS):
        candidate = work/name
        report = candidate/"use-in-desk.json"
        if not (candidate/"complete").is_file() or not report.is_file():
            continue
        try:
            selected = json.loads(report.read_bytes())
            if (isinstance(selected, dict)
                    and selected.get("model") == hashlib.sha256((candidate/"mayek.bin").read_bytes()).hexdigest()
                    and selected.get("weights") == hashlib.sha256((candidate/"float.pt").read_bytes()).hexdigest()):
                return candidate
        except (OSError, ValueError):
            pass
    if longei:
        return None
    if (work/"round2"/"complete").is_file():
        return work/"round2"
    return work/"run"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--longei", action="store_true",
                        help="Use the separately evaluated local dictionary model")
    args = parser.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        import msvcrt
        lock = (HOME/"desk.lock").open("a+b")
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            messagebox.showinfo("Mayek", "Your training window is already open.")
            return
        ctypes.windll.gdi32.AddFontResourceExW(str(WORK/"mayek.ttf"), 0x10, 0)
    base = select_base(WORK, longei=args.longei)
    if base is None:
        messagebox.showerror("Mayek", "No matching local Longei checkpoint was selected.")
        return
    root = tk.Tk()
    Desk(root, base)
    root.mainloop()


if __name__=="__main__":
    main()
