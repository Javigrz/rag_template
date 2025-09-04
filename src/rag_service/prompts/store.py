from __future__ import annotations
from typing import Dict, Optional
import xml.etree.ElementTree as ET
import os
import threading
import time

class _SafeDict(dict):
    def __missing__(self, key):
        # leave unknown placeholders untouched → "{key}"
        return "{" + key + "}"

class PromptStore:
    def __init__(self, path: str):
        self._path = path
        self._lock = threading.Lock()
        self._mtime = 0.0
        self._prompts: Dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self._path):
            raise FileNotFoundError(f"Prompts XML not found: {self._path}")
        tree = ET.parse(self._path)
        root = tree.getroot()
        prompts: Dict[str, str] = {}
        for node in root.findall(".//prompt"):
            pid = node.attrib.get("id")
            if not pid:
                continue
            text = (node.text or "").strip()
            prompts[pid] = text
        self._prompts = prompts
        self._mtime = os.path.getmtime(self._path)

    def _maybe_reload(self) -> None:
        # cheap hot-reload based on mtime (optional)
        try:
            m = os.path.getmtime(self._path)
        except OSError:
            return
        if m > self._mtime:
            with self._lock:
                if m > self._mtime:
                    self._load()

    def get(self, prompt_id: str) -> str:
        self._maybe_reload()
        p = self._prompts.get(prompt_id)
        if p is None:
            raise KeyError(f"Prompt id not found: {prompt_id}")
        return p

    def render(self, prompt_id: str, **kwargs) -> str:
        tmpl = self.get(prompt_id)
        return tmpl.format_map(_SafeDict(**kwargs))
