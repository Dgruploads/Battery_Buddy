"""Telegram notifier using only the standard library (keeps the .exe small)."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

API_BASE = "https://api.telegram.org"


class NotifyError(Exception):
    pass


class TelegramNotifier:
    def __init__(self, token, chat_id, api_base=API_BASE, timeout=10, retries=2, backoff=2.0, sleep=time.sleep):
        self.token, self.chat_id = token, str(chat_id)
        self.api_base, self.timeout = api_base.rstrip("/"), timeout
        self.retries, self.backoff, self._sleep = retries, backoff, sleep

    def _redact(self, text):
        return str(text).replace(self.token, "<token>")

    def send(self, text):
        url = f"{self.api_base}/bot{self.token}/sendMessage"
        body = json.dumps({"chat_id": self.chat_id, "text": text}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        last = None
        for attempt in range(self.retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8", "replace"))
                if data.get("ok"):
                    return
                last = f"Telegram refused the message: {data.get('description')}"
                break  # a refusal (bad token / chat id) will not fix itself by retrying
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code} from Telegram"
                if e.code in (400, 401, 403, 404):
                    break
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                last = f"network error: {self._redact(e)}"
            if attempt < self.retries:
                self._sleep(self.backoff * (attempt + 1))
        raise NotifyError(self._redact(last))


class DryRunNotifier:
    """Prints instead of sending (for --dry-run and --simulate)."""

    def __init__(self, out=print):
        self.out = out

    def send(self, text):
        self.out(f"[would send] {text}")
