import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from battery_agent import config
from battery_agent.main import main
from battery_agent.notify import NotifyError, TelegramNotifier

TOKEN = "123456:SECRET-TOKEN"


def serve(handler_cls):
    srv = HTTPServer(("127.0.0.1", 0), handler_cls)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


def test_send_posts_expected_request():
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen["path"] = self.path
            seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        def log_message(self, *a):
            pass

    srv, base = serve(H)
    TelegramNotifier(TOKEN, 42, api_base=base).send("hello \U0001F50B")
    srv.shutdown()
    assert seen["path"] == f"/bot{TOKEN}/sendMessage"
    assert seen["body"] == {"chat_id": "42", "text": "hello \U0001F50B"}


def test_bad_token_fails_fast_without_leaking_token():
    calls = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(1)
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"ok": false}')

        def log_message(self, *a):
            pass

    srv, base = serve(H)
    with pytest.raises(NotifyError) as e:
        TelegramNotifier(TOKEN, 1, api_base=base, sleep=lambda s: None).send("x")
    srv.shutdown()
    assert len(calls) == 1 and TOKEN not in str(e.value)     # no pointless retries on 401


def test_network_error_retries_then_raises_without_token():
    sleeps = []
    n = TelegramNotifier(TOKEN, 1, api_base="http://127.0.0.1:1", retries=2, sleep=sleeps.append, timeout=1)
    with pytest.raises(NotifyError) as e:
        n.send("x")
    assert len(sleeps) == 2 and TOKEN not in str(e.value)


def write(tmp_path, text, name="config.ini"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8-sig")        # includes a BOM, like PowerShell 5.1
    return str(p)


def test_config_loads_with_bom_and_defaults(tmp_path):
    c = config.load(write(tmp_path, "[telegram]\nbot_token = a\nchat_id = 9\n"))
    assert (c.token, c.chat_id, c.warn_at, c.final_at, c.poll_seconds) == ("a", "9", 30, 10, 30)


@pytest.mark.parametrize("text", [
    "[telegram]\nbot_token = a\n",
    "[telegram]\nbot_token = a\nchat_id = 1\n[agent]\nwarn_percent = 10\nfinal_percent = 30\n",
    "[telegram]\nbot_token = a\nchat_id = 1\n[agent]\npoll_seconds = 1\n",
    "[telegram]\nbot_token = a\nchat_id = 1\n[agent]\nwarn_percent = abc\n",
])
def test_config_rejects_bad_values(tmp_path, text):
    with pytest.raises(config.ConfigError):
        config.load(write(tmp_path, text))


def test_simulate_needs_no_config_and_prints_alerts(capsys):
    assert main(["--simulate", "60,31,30,29,10,9,9p,25"]) == 0
    out = capsys.readouterr().out
    assert out.count("[would send]") == 3      # 30%, 10%, and again at 25% after plugging in
    assert "alert" in out
