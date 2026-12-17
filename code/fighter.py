#!/usr/bin/env python3
"""
Get Me a Human — prototype fighter (step 1, one company).

Implements the Telnyx Call Control state machine for the LG Electronics
support line (1-800-243-0000):

  dial -> answered -> DTMF level 1 (language: 1 = English)
       -> DTMF level 2 (product category toward a general support queue)
       -> hold vigil: repeated speech-gather "listening posts"
       -> human speech detected -> speak disclosure -> close politely
          (prototype: no bridge yet; bridge target is wired as an action
          the state machine emits, exercised in simulate.py)
       -> auth wall (tree asks for account/PIN/serial via gather prompt
          keywords) -> stop, log AUTH WALL, hang up politely
       -> vigil cap (20 min prototype) -> log TIMEOUT, hang up

Guardrails (spec v0, binding):
  - AI disclosure is the FIRST thing spoken to any human.
  - Never sends personal data, PINs, or account numbers. Ever. There is
    no code path in this file that gathers digits for an auth prompt.
  - No recording is started on any call. No record action exists here.
  - User-directed, businesses only: the destination is hard-pinned to the
    single prototype number below.

Credentials come from the environment only (TELNYX_API_KEY,
TELNYX_CONNECTION_ID, TELNYX_FROM_NUMBER). Nothing is read from files,
nothing is printed except key *presence*.

Stdlib only. Webhook server: http.server. Run:
  TELNYX_API_KEY=... TELNYX_CONNECTION_ID=... \
  TELNYX_FROM_NUMBER=+14353091029 WEBHOOK_BASE=https://... \
  python3 fighter.py serve        # webhook listener on :8090
  python3 fighter.py dial         # place the prototype call
"""

import json
import os
import sys
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

API = "https://api.telnyx.com/v2"

# --- Prototype target: LG Electronics U.S. support (toll-free) ----------
TARGET_NAME = "LG Electronics U.S. Support"
TARGET_NUMBER = "+18002430000"
# Level 1: language selection -> 1 = English.
# Level 2: product category -> home appliances path toward a general
# support queue (no account authentication required to enter the queue).
NAV_PLAN = [
    {"level": 1, "action": "dtmf", "digits": "1", "why": "language: English"},
    {"level": 2, "action": "dtmf", "digits": "2", "why": "product category menu"},
]

VIGIL_CAP_SECONDS = 20 * 60          # prototype cap per task instructions
GATHER_TIMEOUT_MS = 30000            # one listening post
DISCLOSURE = ("I'm an automated assistant calling for a customer. "
              "One moment while I connect them.")
CLOSE_LINE = ("They're not available at the moment, thank you for your time.")
AUTH_WALL_WORDS = ("account number", "pin", "password", "serial number",
                   "social security", "date of birth", "verify your identity")

LOG = []  # machine log lines (the evidence; no recording is kept)


def log(event, **kw):
    line = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "event": event, **kw}
    LOG.append(line)
    print(json.dumps(line), flush=True)


class Telnyx:
    """Minimal Call Control client. In simulation mode it records the
    actions it *would* send instead of calling the API."""

    def __init__(self, simulate=False):
        self.simulate = simulate
        self.key = os.environ.get("TELNYX_API_KEY", "")
        self.actions = []

    def _post(self, path, body):
        action = {"api": path, **body}
        self.actions.append(action)
        log("api_action", **action)
        if self.simulate:
            return {"data": {"call_control_id": "sim-ccid-1"}}
        req = urllib.request.Request(
            API + path,
            data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + self.key,
                     "Content-Type": "application/json"},
            method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())

    def dial(self, to, from_number, connection_id, webhook_url):
        return self._post("/calls", {
            "connection_id": connection_id, "to": to, "from": from_number,
            "webhook_url": webhook_url, "record": "do-not-record"})

    def send_dtmf(self, ccid, digits):
        return self._post(f"/calls/{ccid}/actions/send_dtmf",
                          {"digits": digits})

    def gather_speech(self, ccid):
        # A silent "listening post": gather with speech detection and no
        # prompt of our own. Hold music / silence times out; a human
        # voice ends the gather with a transcription.
        return self._post(f"/calls/{ccid}/actions/gather", {
            "timeout_millis": GATHER_TIMEOUT_MS,
            "gather_using_speak": False,
            "speech_timeout_millis": GATHER_TIMEOUT_MS})

    def speak(self, ccid, text):
        return self._post(f"/calls/{ccid}/actions/speak", {
            "payload": text, "payload_type": "text",
            "language": "en-US", "voice": "female"})

    def bridge(self, ccid, target):
        # Step-2 action: transfer/bridge the answered call to the user.
        return self._post(f"/calls/{ccid}/actions/transfer",
                          {"to": target})

    def hangup(self, ccid):
        return self._post(f"/calls/{ccid}/actions/hangup", {})


class Fighter:
    """The navigation state machine. Pure logic over call events so it can
    be proven in simulation (simulate.py) before any real dial."""

    def __init__(self, tx, bridge_target=None):
        self.tx = tx
        self.bridge_target = bridge_target
        self.state = "idle"
        self.nav_index = 0
        self.vigil_started = None
        self.outcome = None

    # -- event entry point -------------------------------------------------
    def on_event(self, evt):
        etype = evt.get("data", {}).get("event_type", "")
        payload = evt.get("data", {}).get("payload", {})
        ccid = payload.get("call_control_id", "sim-ccid-1")
        handler = getattr(self, "ev_" + etype.replace(".", "_"), None)
        if handler:
            handler(ccid, payload)
        else:
            log("event_ignored", type=etype)

    # -- states ------------------------------------------------------------
    def ev_call_initiated(self, ccid, payload):
        self.state = "ringing"
        log("call_initiated", to=TARGET_NUMBER)

    def ev_call_answered(self, ccid, payload):
        self.state = "navigating"
        log("call_answered")
        self._next_nav(ccid)

    def _next_nav(self, ccid):
        if self.nav_index < len(NAV_PLAN):
            step = NAV_PLAN[self.nav_index]
            self.nav_index += 1
            log("nav_send", level=step["level"], digits=step["digits"],
                why=step["why"])
            self.tx.send_dtmf(ccid, step["digits"])
            # Wait for the next menu by listening; the following
            # gather result (or its timeout) advances navigation.
            self.tx.gather_speech(ccid)
        else:
            self.state = "vigil"
            self.vigil_started = time.time()
            log("vigil_started", cap_seconds=VIGIL_CAP_SECONDS)
            self.tx.gather_speech(ccid)

    def ev_call_gather_ended(self, ccid, payload):
        speech = (payload.get("speech") or {}).get(
            "transcription", "") if isinstance(payload.get("speech"), dict) \
            else (payload.get("result") or "")
        heard = (speech or payload.get("transcription") or "").lower()
        log("gather_ended", state=self.state, heard=heard[:120])
        if self.state == "navigating":
            if any(w in heard for w in AUTH_WALL_WORDS):
                return self._auth_wall(ccid)
            return self._next_nav(ccid)
        if self.state == "vigil":
            if heard.strip():
                return self._human(ccid, heard)
            if time.time() - (self.vigil_started or time.time()) \
                    > VIGIL_CAP_SECONDS:
                self.outcome = "timeout"
                log("outcome", result="TIMEOUT",
                    vigil_seconds=int(time.time() - self.vigil_started))
                self.tx.hangup(ccid)
                self.state = "done"
                return
            self.tx.gather_speech(ccid)  # next listening post

    def ev_call_speak_ended(self, ccid, payload):
        if self.state == "closing":
            self.tx.hangup(ccid)
            self.state = "done"  # ignore any later speak-ended events

    def ev_call_hangup(self, ccid, payload):
        log("call_hangup", outcome=self.outcome)
        self.state = "done"

    # -- terminal paths ------------------------------------------------------
    def _human(self, ccid, heard):
        self.outcome = "human_reached"
        self.state = "closing"
        log("outcome", result="HUMAN REACHED", heard=heard[:120])
        # Disclosure is the first thing spoken to the human. Always.
        self.tx.speak(ccid, DISCLOSURE)
        if self.bridge_target:
            self.tx.bridge(ccid, self.bridge_target)
            log("bridge", to=self.bridge_target)
        else:
            # Prototype fallback (per task): disclose, close politely,
            # never leave a human hanging in silence.
            self.tx.speak(ccid, CLOSE_LINE)

    def _auth_wall(self, ccid):
        self.outcome = "auth_wall"
        self.state = "closing"
        log("outcome", result="AUTH WALL",
            note="tree demanded authentication; fighter stopped per spec")
        self.tx.speak(ccid, CLOSE_LINE)


def serve():
    tx = Telnyx()
    fighter = Fighter(tx, bridge_target=os.environ.get("BRIDGE_TARGET"))

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(
                int(self.headers.get("Content-Length", 0))) or b"{}")
            fighter.on_event(body)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass

    HTTPServer(("127.0.0.1", 8090), H).serve_forever()


def dial():
    key = os.environ.get("TELNYX_API_KEY", "")
    conn = os.environ.get("TELNYX_CONNECTION_ID", "")
    frm = os.environ.get("TELNYX_FROM_NUMBER", "")
    hook = os.environ.get("WEBHOOK_BASE", "")
    print("TELNYX_API_KEY present:", bool(key),
          "| CONNECTION_ID present:", bool(conn),
          "| FROM present:", bool(frm), "| WEBHOOK_BASE present:", bool(hook))
    if not (key and conn and frm and hook):
        print("REFUSING TO DIAL: missing Telnyx configuration. "
              "No call placed, $0 spent.")
        return 2
    tx = Telnyx()
    r = tx.dial(TARGET_NUMBER, frm, conn, hook + "/webhooks/telnyx/voice")
    log("dial_response", data=r.get("data", {}))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "dial"
    sys.exit(serve() if cmd == "serve" else dial())
