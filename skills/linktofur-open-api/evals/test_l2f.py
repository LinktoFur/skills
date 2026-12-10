"""Checks scripts/l2f.py against a local stub of the API (no network, no key).

Run: python3 skills/linktofur-open-api/evals/test_l2f.py
"""

import contextlib
import io
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import l2f  # noqa: E402

TEST_KEY = "l2f_" + "0" * 40


class StubApi(BaseHTTPRequestHandler):
    requests_seen = []
    rate_limited_once = False

    def log_message(self, *_):
        pass

    def reply(self, status, body, headers=None):
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        url = urlparse(self.path)
        query = {name: values[0] for name, values in parse_qs(url.query).items()}
        StubApi.requests_seen.append((url.path, query, self.headers.get("x-api-key")))
        key = self.headers.get("x-api-key")
        if url.path == "/api/v1/groups/85":
            return self.reply(200, {"id": 85, "name": "公开详情"})
        if key is None:
            return self.reply(401, {"code": 401, "message": "缺少 API Key"})
        if key != TEST_KEY:
            return self.reply(401, {"code": 401, "message": "无效的 API Key"})
        if url.path == "/api/v1/open/groups":
            return self.reply(200, {"total": 1, "mode": "keyword", "results": [{"url": "u", "name": query["content"]}]})
        if url.path == "/api/v1/group-applications":
            if not StubApi.rate_limited_once:
                StubApi.rate_limited_once = True
                return self.reply(429, {"code": 429, "message": "超出 QPS 限制 (10/s)", "retryAfterMs": 10},
                                  {"Retry-After": "0"})
            return self.reply(200, {"total": 0, "applications": []})
        if url.path == "/api/v1/admin/submissions":
            return self.reply(403, {"code": 403, "message": "API Key 没有 review:read 权限"})
        return self.reply(404, {"code": 404, "message": "未找到"})


class L2fCliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), StubApi)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        os.environ["LINKTOFUR_BASE_URL"] = f"http://127.0.0.1:{cls.server.server_port}/"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        StubApi.requests_seen.clear()
        StubApi.rate_limited_once = False
        os.environ["LINKTOFUR_API_KEY"] = TEST_KEY

    def run_cli(self, *argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = l2f.main(list(argv))
        return exit_code, stdout.getvalue(), stderr.getvalue()

    def test_search_sends_key_and_encodes_query(self):
        exit_code, stdout, _ = self.run_cli("search", "广东", "--type", "SCHOOL")
        self.assertEqual(0, exit_code)
        self.assertEqual("广东", json.loads(stdout)["results"][0]["name"])
        path, query, key = StubApi.requests_seen[-1]
        self.assertEqual("/api/v1/open/groups", path)
        self.assertEqual({"content": "广东", "type": "SCHOOL"}, query)
        self.assertEqual(TEST_KEY, key)

    def test_rate_limit_is_retried(self):
        exit_code, stdout, _ = self.run_cli("applications")
        self.assertEqual(0, exit_code)
        self.assertEqual(0, json.loads(stdout)["total"])
        self.assertEqual(2, len(StubApi.requests_seen))

    def test_errors_print_the_server_message(self):
        exit_code, stdout, stderr = self.run_cli("submissions")
        self.assertEqual(1, exit_code)
        self.assertEqual("", stdout)
        self.assertEqual("HTTP 403: API Key 没有 review:read 权限", stderr.strip())

    def test_invalid_key_is_not_retried(self):
        os.environ["LINKTOFUR_API_KEY"] = "l2f_wrong"
        exit_code, _, stderr = self.run_cli("me")
        self.assertEqual(1, exit_code)
        self.assertEqual("HTTP 401: 无效的 API Key", stderr.strip())
        self.assertEqual(1, len(StubApi.requests_seen))

    def test_missing_key_fails_before_any_request(self):
        os.environ["LINKTOFUR_API_KEY"] = ""
        exit_code, _, stderr = self.run_cli("groups")
        self.assertEqual(1, exit_code)
        self.assertIn("LINKTOFUR_API_KEY", stderr)
        self.assertEqual([], StubApi.requests_seen)

    def test_public_detail_needs_no_key(self):
        os.environ["LINKTOFUR_API_KEY"] = ""
        exit_code, stdout, _ = self.run_cli("group", "85")
        self.assertEqual(0, exit_code)
        self.assertEqual(85, json.loads(stdout)["id"])
        self.assertIsNone(StubApi.requests_seen[-1][2])


if __name__ == "__main__":
    unittest.main()
