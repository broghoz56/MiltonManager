from datetime import datetime
from pathlib import Path


class Logger:
    def __init__(self):
        self.log_dir = Path("logs")
        self.log_dir.mkdir(exist_ok=True)

        today = datetime.now().strftime("%Y-%m-%d")
        self.log_file = self.log_dir / f"{today}.log"

    def info(self, message: str):
        self._write("INFO", message)

    def warning(self, message: str):
        self._write("WARNING", message)

    def error(self, message: str):
        self._write("ERROR", message)

    def _write(self, level: str, message: str):
        current_time = datetime.now().strftime("%H:%M:%S")
        line = f"[{current_time}] [{level}] {message}"

        print(line)

        with open(self.log_file, "a", encoding="utf-8") as file:
            file.write(line + "\n")