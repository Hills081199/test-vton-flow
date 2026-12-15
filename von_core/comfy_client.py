"""Minimal ComfyUI HTTP client: upload images, queue an API-format workflow, wait, download outputs."""
from __future__ import annotations

import copy
import json
import os
import time
import uuid
from typing import Any, Dict, List

import requests


class ComfyError(RuntimeError):
    pass


class ComfyClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8188", timeout_s: float = 600.0):
        self.base = base_url.rstrip("/")
        self.timeout_s = timeout_s
        self.client_id = str(uuid.uuid4())

    def health(self) -> bool:
        try:
            return requests.get(f"{self.base}/system_stats", timeout=5).ok
        except requests.RequestException:
            return False

    def upload_image(self, path: str) -> str:
        with open(path, "rb") as f:
            r = requests.post(f"{self.base}/upload/image", files={"image": (os.path.basename(path), f)},
                              data={"overwrite": "true"}, timeout=60)
        r.raise_for_status()
        j = r.json()
        return f"{j['subfolder']}/{j['name']}" if j.get("subfolder") else j["name"]

    def queue(self, workflow: Dict[str, Any]) -> str:
        r = requests.post(f"{self.base}/prompt", json={"prompt": workflow, "client_id": self.client_id}, timeout=30)
        if not r.ok:
            raise ComfyError(f"queue failed {r.status_code}: {r.text[:2000]}")
        return r.json()["prompt_id"]

    def wait(self, prompt_id: str, poll_s: float = 0.25) -> Dict[str, Any]:
        t0 = time.time()
        while time.time() - t0 < self.timeout_s:
            r = requests.get(f"{self.base}/history/{prompt_id}", timeout=30)
            r.raise_for_status()
            h = r.json().get(prompt_id)
            if h:
                st = h.get("status", {})
                if st.get("status_str") == "error":
                    raise ComfyError(json.dumps(st.get("messages", []))[:4000])
                if st.get("completed", True):
                    return h
            time.sleep(poll_s)
        raise ComfyError(f"timeout after {self.timeout_s}s")

    def output_images(self, history: Dict[str, Any]) -> List[bytes]:
        out = []
        for node in history.get("outputs", {}).values():
            for img in node.get("images", []):
                r = requests.get(f"{self.base}/view", params=img, timeout=60)
                r.raise_for_status()
                out.append(r.content)
        return out


def fill_template(template: Dict[str, Any], values: Dict[str, Any]) -> Dict[str, Any]:
    """Replace string leaves equal to '{{NAME}}' with values[NAME] (keeps type). Drops top-level '_' keys."""
    def rec(x):
        if isinstance(x, dict):
            return {k: rec(v) for k, v in x.items()}
        if isinstance(x, list):
            return [rec(v) for v in x]
        if isinstance(x, str) and x.startswith("{{") and x.endswith("}}"):
            key = x[2:-2]
            if key not in values:
                raise KeyError(f"template placeholder without value: {key}")
            return values[key]
        return x
    wf = {k: v for k, v in copy.deepcopy(template).items() if not k.startswith("_")}
    return rec(wf)


def load_template(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
