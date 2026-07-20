import json
from pathlib import Path


class ConfigManager:
    def __init__(self):
        self.config_path = Path("config/settings.json")
        self.data = {}

        self.load()

    def load(self):
        with open(self.config_path, "r", encoding="utf-8") as file:
            self.data = json.load(file)

    def save(self):
        with open(self.config_path, "w", encoding="utf-8") as file:
            json.dump(self.data, file, indent=4, ensure_ascii=False)

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value
        self.save()