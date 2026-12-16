import json
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk


HISTORY_PATH = Path.home() / ".focus-clock-history.json"


class FocusClock(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Focus Clock")
        self.resizable(False, False)
        self.remaining = 0
        self.after_id = None
        self.running = False
        self.mode = "Work"
        self.history = self.load_history()

        panel = ttk.Frame(self, padding=18)
        panel.grid()
        ttk.Label(panel, text="Work minutes").grid(row=0, column=0, sticky="w")
        ttk.Label(panel, text="Break minutes").grid(row=1, column=0, sticky="w")
        self.work = tk.StringVar(value="25")
        self.break_time = tk.StringVar(value="5")
        ttk.Entry(panel, textvariable=self.work, width=8).grid(row=0, column=1, padx=8)
        ttk.Entry(panel, textvariable=self.break_time, width=8).grid(row=1, column=1, padx=8)
        self.clock = ttk.Label(panel, text="25:00", font=("Segoe UI", 34, "bold"))
        self.clock.grid(row=2, column=0, columnspan=2, pady=14)
        self.status = ttk.Label(panel, text="Work session")
        self.status.grid(row=3, column=0, columnspan=2)
        buttons = ttk.Frame(panel)
        buttons.grid(row=4, column=0, columnspan=2, pady=12)
        ttk.Button(buttons, text="Start", command=self.start).pack(side="left", padx=4)
        ttk.Button(buttons, text="Pause", command=self.pause).pack(side="left", padx=4)
        ttk.Button(buttons, text="Reset", command=self.reset).pack(side="left", padx=4)
        self.history_label = ttk.Label(panel, text=self.history_text(), justify="left")
        self.history_label.grid(row=5, column=0, columnspan=2, sticky="w")
        self.protocol("WM_DELETE_WINDOW", self.close)

    @staticmethod
    def load_history():
        try:
            data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            return [item for item in data if isinstance(item, str)] if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    def history_text(self):
        recent = self.history[-5:]
        return "Completed work sessions: " + str(len(self.history)) + (
            "\nRecent: " + ", ".join(recent) if recent else ""
        )

    def duration(self, value):
        try:
            minutes = int(value.get())
        except ValueError:
            raise ValueError("Durations must be whole numbers.")
        if not 1 <= minutes <= 240:
            raise ValueError("Choose durations from 1 to 240 minutes.")
        return minutes * 60

    def start(self):
        if self.running:
            return
        try:
            seconds = self.duration(self.work if self.mode == "Work" else self.break_time)
            self.duration(self.break_time)
        except ValueError as error:
            messagebox.showerror("Invalid duration", str(error), parent=self)
            return
        if self.remaining <= 0:
            self.remaining = seconds
        self.running = True
        self.tick()

    def tick(self):
        self.after_id = None
        self.clock.configure(text=f"{self.remaining // 60:02d}:{self.remaining % 60:02d}")
        if self.remaining <= 0:
            self.running = False
            if self.mode == "Work":
                self.history.append(datetime.now().astimezone().isoformat(timespec="seconds"))
                self.mode = "Break"
            else:
                self.mode = "Work"
            try:
                next_seconds = self.duration(self.break_time if self.mode == "Break" else self.work)
            except ValueError as error:
                self.status.configure(text=f"{self.mode} session")
                messagebox.showerror("Invalid duration", str(error), parent=self)
                self.remaining = 0
                self.clock.configure(text="00:00")
                return
            self.status.configure(text=f"{self.mode} session")
            self.remaining = next_seconds
            self.history_label.configure(text=self.history_text())
            self.clock.configure(text=f"{self.remaining // 60:02d}:{self.remaining % 60:02d}")
            self.bell()
            return
        self.remaining -= 1
        self.after_id = self.after(1000, self.tick)

    def pause(self):
        self.running = False
        if self.after_id is not None:
            self.after_cancel(self.after_id)
            self.after_id = None

    def reset(self):
        self.pause()
        self.mode = "Work"
        try:
            self.remaining = self.duration(self.work)
        except ValueError:
            self.remaining = 0
        self.status.configure(text="Work session")
        self.clock.configure(text=f"{self.remaining // 60:02d}:{self.remaining % 60:02d}")

    def close(self):
        self.pause()
        try:
            HISTORY_PATH.write_text(json.dumps(self.history[-500:], indent=2) + "\n", encoding="utf-8")
        except OSError as error:
            messagebox.showerror("Could not save history", str(error), parent=self)
        self.destroy()


if __name__ == "__main__":
    FocusClock().mainloop()
