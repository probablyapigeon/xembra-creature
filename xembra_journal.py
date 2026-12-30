"""Local, per-launch terminal transcripts."""
from datetime import datetime
import os
from pathlib import Path


class Journal:
    def __init__(self, interactive):
        self.folder = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "XembraUnited" / "The Secret Xembra Reports"
        self.path = None
        self.enabled = interactive

    def status(self):
        state = "on" if self.enabled else "off"
        return f"The Secret Xembra Reports | local plain-text logs {state} | {self.path or self.folder} | /logs on or /logs off (this session)"

    def receive(self, message):
        cmd = message.strip().lower()
        if cmd in ("/logs", "/logs on", "/logs off"):
            if cmd != "/logs":
                self.enabled = cmd == "/logs on"
            print(self.status())
            return True
        if cmd:
            self.save("You: " + message)
        return False

    def emit(self, *parts):
        text = " ".join(map(str, parts))
        self.save(text)
        print(text)

    def save(self, text, continuation=False):
        if not self.enabled:
            return
        try:
            now = datetime.now().astimezone()
            if self.path is None:
                self.folder.mkdir(parents=True, exist_ok=True)
                path = self.folder / f"The Secret Xembra Reports {now:%Y-%m-%d %H-%M-%S-%f} {os.getpid()}.txt"
                path.touch(exist_ok=False)
                self.path = path
            with self.path.open("a", encoding="utf-8") as stream:
                if not continuation:
                    stream.write(f"\n[{now:%H:%M:%S %z}] ")
                stream.write(text + "\n")
                stream.flush()
                os.fsync(stream.fileno())
        except (OSError, UnicodeError) as exc:
            self.enabled = False
            print(f"Journal write failed. Logging paused ({exc}). Try /logs on.")
