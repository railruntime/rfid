# SPDX-License-Identifier: GPL-3.0-only
"""Run a simulated reader against a local RailRuntime server."""
import argparse
from collections import deque
from getpass import getpass
from http.client import HTTPConnection, HTTPException
from http.cookies import SimpleCookie
import json
import sys
import time

from simulate import passage


class Retry(Exception):
    """Delivery may be retried with the original window ID."""


class LocalSession:
    def __init__(self, port, username, password):
        self.port = port
        self.credentials = {"username": username, "password": password}
        self.cookie = ""

    def request(self, method, path, body=None):
        # Fixed loopback destination. Never follow redirects or use proxy settings.
        conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
        headers = {"Content-Type": "application/json"}
        if self.cookie:
            headers["Cookie"] = self.cookie
        try:
            conn.request(method, "/api/" + path, json.dumps(body) if body else None, headers)
            response = conn.getresponse()
            if response.status >= 500 or response.status == 408:
                raise Retry(f"Server returned HTTP {response.status}")
            return response.status, response.getheader("Set-Cookie", "")
        except (OSError, HTTPException) as exc:
            raise Retry(str(exc)) from exc
        finally:
            conn.close()

    def login(self):
        status, header = self.request("POST", "session", self.credentials)
        cookie = SimpleCookie(header)
        if status != 200 or "rr_session" not in cookie:
            raise ValueError(f"Sign-in failed (HTTP {status}). Check your operator account.")
        self.cookie = "rr_session=" + cookie["rr_session"].value

    def deliver(self, event):
        if not self.cookie:
            self.login()
        status, _ = self.request("POST", "rfid/passages", event)
        if status == 401:
            self.cookie = ""
            self.login()
            status, _ = self.request("POST", "rfid/passages", event)
        if status not in (200, 201):
            raise ValueError(f"Passage rejected (HTTP {status}). Check permissions, reader, checkpoint and clock.")
        return "recorded" if status == 201 else "already recorded"

    def close(self):
        if self.cookie:
            try:
                self.request("DELETE", "session")
            except Retry:
                print("Could not sign out. The session will expire.", file=sys.stderr)


def options(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--username", required=True)
    parser.add_argument("--reader", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--interval", type=float, default=5, help="seconds between windows")
    parser.add_argument("--count", type=int, default=0, help="windows to generate, 0 runs until interrupted")
    parser.add_argument("--delay", type=float, default=0, help="minimum seconds before delivery")
    parser.add_argument("--offline-every", type=int, default=0, help="disconnect every Nth window")
    parser.add_argument("--offline-for", type=int, default=1, help="windows per disconnect")
    parser.add_argument("--repeat", type=int, default=1, help="reads per visible tag")
    parser.add_argument("--miss", type=int, action="append", default=[], help="skip one-based tag position")
    parser.add_argument("tags", nargs="*")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535 or not args.username.strip():
        parser.error("Provide a username and a valid local port")
    if not 0.5 <= args.interval <= 3600 or not 0 <= args.delay <= 3600 or args.count < 0:
        parser.error("Use interval 0.5–3600 s, delay 0–3600 s and nonnegative count")
    if args.offline_every < 0 or not 1 <= args.offline_for <= 63 or (
        args.offline_every and args.offline_for >= args.offline_every
    ):
        parser.error("Use 1–63 offline windows and leave at least one connected window per cycle")
    if not args.offline_every and args.offline_for != 1:
        parser.error("--offline-for requires --offline-every")
    try:
        generate(args)
    except ValueError as exc:
        parser.error(str(exc))
    return args


def generate(args):
    return passage(args.reader, args.checkpoint, args.tags, args.miss, args.repeat)


def run(args, deliver, clock=time.monotonic, sleep=time.sleep, log=print):
    pending = deque()
    produced = 0
    next_window = clock()
    offline_until = retry_at = 0
    backoff = 1
    while True:
        now = clock()
        more = not args.count or produced < args.count
        if more and now >= next_window and len(pending) < 64:
            produced += 1
            event = generate(args)
            pending.append((now + args.delay, event))
            next_window = now + args.interval
            if args.offline_every and produced % args.offline_every == 0:
                offline_until = now + args.offline_for * args.interval
                log(f"Simulated disconnect for {args.offline_for} intervals")
            log(f"Window {produced} · {event['passageId']} · {len(event['reads'])} reads · {len(pending)} queued")
            if len(pending) == 64:
                log("Queue full. Pausing generation until delivery.")
            continue
        if not pending and not more:
            return
        wake = next_window if more and len(pending) < 64 else float("inf")
        if pending:
            due, event = pending[0]
            ready = max(due, offline_until, retry_at)
            if now >= ready:
                try:
                    result = deliver(event)
                except Retry as exc:
                    log(f"{exc}. Retrying in {backoff} s")
                    retry_at = clock() + backoff
                    backoff = min(30, backoff * 2)
                else:
                    pending.popleft()
                    backoff = 1
                    log(f"{event['passageId']} · {result} · {len(pending)} queued")
                continue
            wake = min(wake, ready)
        sleep(max(0, wake - clock()))


def main():
    args = options(sys.argv[1:])
    session = LocalSession(args.port, args.username, getpass("Local operator password: "))
    try:
        session.login()
        run(args, session.deliver)
    except KeyboardInterrupt:
        sys.exit("Reader stopped. Any undelivered windows were discarded.")
    except (Retry, ValueError) as exc:
        sys.exit(str(exc))
    finally:
        session.close()


if __name__ == "__main__":
    main()
