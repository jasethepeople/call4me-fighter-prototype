#!/usr/bin/env python3
"""
Simulation proof for the prototype fighter state machine.

Feeds synthetic Telnyx webhook events through Fighter (in the exact order
a real LG support call would produce them) and asserts the sequence of API
actions the fighter emits. Three scenarios:

  A) happy path: menu -> menu -> hold silence -> HUMAN answers
     expect: dtmf 1, dtmf 2, disclosure spoken FIRST, polite close, hangup
  B) auth wall: level-2 prompt asks for an account number
     expect: outcome AUTH WALL, NO digits ever sent in reply, hangup
  C) vigil timeout: hold music forever (clock fast-forwarded)
     expect: outcome TIMEOUT at the 20-minute cap, hangup

No network, no Telnyx key, $0. This proves the navigation/disclosure
logic only — it does NOT prove a real call (that needs the API key).
"""

import sys
import time

sys.path.insert(0, ".")
from fighter import Fighter, Telnyx, NAV_PLAN, DISCLOSURE, VIGIL_CAP_SECONDS


def evt(etype, **payload):
    payload.setdefault("call_control_id", "sim-ccid-1")
    return {"data": {"event_type": etype, "payload": payload}}


def actions(tx):
    return [(a["api"].split("/")[-1], a.get("digits") or a.get("payload", ""))
            for a in tx.actions]


def scenario_a():
    tx = Telnyx(simulate=True)
    f = Fighter(tx)  # no bridge target -> prototype disclose+close path
    f.on_event(evt("call.initiated"))
    f.on_event(evt("call.answered"))
    # level-1 menu read back (no auth words) -> advance
    f.on_event(evt("call.gather.ended", result="for english press one"))
    # level-2 menu -> navigation done, vigil starts
    f.on_event(evt("call.gather.ended", result="please hold for support"))
    # hold: silence posts
    f.on_event(evt("call.gather.ended", result=""))
    f.on_event(evt("call.gather.ended", result=""))
    # human answers
    f.on_event(evt("call.gather.ended",
                   result="thank you for calling LG, my name is Dana"))
    f.on_event(evt("call.speak.ended"))
    f.on_event(evt("call.speak.ended"))
    f.on_event(evt("call.hangup"))
    acts = actions(tx)
    kinds = [k for k, _ in acts]
    assert f.outcome == "human_reached", f.outcome
    assert [d for k, d in acts if k == "send_dtmf"] == \
        [s["digits"] for s in NAV_PLAN], acts
    speaks = [p for k, p in acts if k == "speak"]
    assert speaks and speaks[0] == DISCLOSURE, speaks
    assert "hangup" in kinds
    print("A) HUMAN PATH OK — dtmf plan sent, disclosure spoken first,",
          "polite close, hangup. outcome =", f.outcome)
    return acts


def scenario_b():
    tx = Telnyx(simulate=True)
    f = Fighter(tx)
    f.on_event(evt("call.initiated"))
    f.on_event(evt("call.answered"))
    f.on_event(evt("call.gather.ended", result="for english press one"))
    f.on_event(evt("call.gather.ended",
                   result="please enter your account number to continue"))
    f.on_event(evt("call.speak.ended"))
    acts = actions(tx)
    assert f.outcome == "auth_wall", f.outcome
    # The only DTMF ever sent is the navigation plan itself (menu picks,
    # sent before the auth prompt was heard). The safety property: after
    # the auth wall is detected, NO further digits — only speak + hangup.
    assert [d for k, d in acts if k == "send_dtmf"] == \
        [s["digits"] for s in NAV_PLAN], acts
    kinds_after = [k for k, _ in acts[acts.index(
        next(a for a in acts if a[0] == "speak")):]]
    assert set(kinds_after) <= {"speak", "hangup"}, acts
    print("B) AUTH WALL OK — fighter stopped at the wall, zero digits",
          "sent in reply to the auth prompt, outcome =", f.outcome)
    return acts


def scenario_c():
    tx = Telnyx(simulate=True)
    f = Fighter(tx)
    f.on_event(evt("call.initiated"))
    f.on_event(evt("call.answered"))
    f.on_event(evt("call.gather.ended", result="for english press one"))
    f.on_event(evt("call.gather.ended", result="please hold"))
    # fast-forward the vigil clock past the cap, then a silent post ends
    f.vigil_started = time.time() - (VIGIL_CAP_SECONDS + 1)
    f.on_event(evt("call.gather.ended", result=""))
    acts = actions(tx)
    assert f.outcome == "timeout", f.outcome
    assert "hangup" in [k for k, _ in acts]
    print("C) TIMEOUT OK — vigil cap enforced at",
          VIGIL_CAP_SECONDS, "s, outcome =", f.outcome)
    return acts


if __name__ == "__main__":
    scenario_a()
    scenario_b()
    scenario_c()
    print("SIMULATION: all 3 scenarios passed.")
