# Shortcut Book — prototype entries

Format per entry: company, number, path, timestamps, hold duration,
outcome. No call recordings are kept, ever (spec v0) — the machine log
and any Telnyx call ID are the evidence.

---

## Entry 001 — LG Electronics U.S. Support — ATTEMPT BLOCKED BEFORE DIAL

- **Company:** LG Electronics U.S. Support
- **Number:** +1-800-243-0000 (toll-free)
- **Why this company (prototype pick):** toll-free; DTMF-first tree
  (level 1 = language selection, level 2 = product category); consumer
  support queues do **not** require account authentication just to enter
  the hold queue; LG is not a company Jason holds an account with in any
  record, so there is no impersonation surface — and the fighter never
  claims to be Jason regardless (it discloses as an automated assistant).
- **Planned path:** DTMF `1` (English) → DTMF `2` (product category) →
  hold vigil (speech-gather listening posts, 20-min prototype cap) →
  human answers → disclosure spoken first → polite close (prototype has
  no bridge yet; bridge is a state-machine action proven in simulation).
- **Attempt window:** 2026-12-12, 16:53–17:02 MST.
- **Attempts used:** 0 of 3. **No call was placed. Telnyx spend: $0.00.**
- **Outcome: BLOCKED — NO TELNYX API KEY EXISTS IN THE ESTATE.**
  - Foundry `~/sentinel-sip/.env` (checked live): `TELNYX_API_KEY` length
    0, `TELNYX_PUBLIC_KEY` length 0 — the keys were still owed from the
    Dec 1 Sentinel-SIP setup and were never configured (a Dec 5 run
    record independently notes "sentinel-sip/Telnyx has TELNYX_API_KEY
    empty").
  - All Logins sheet row 500 holds only the Google sign-in login for
    telnyx.com — no API key was ever recorded.
  - Contabo and the workspace code trees contain the key's *name* only
    (env references in lookup-core / sentinel code), never a value.
  - The owned Telnyx number +1 435 309 1029 (purchased Dec 1, assigned to
    the Sentinel-SIP Call Control app) cannot be used for outbound Call
    Control without the account API key, and its status/balance cannot
    even be queried without one.
- **What WAS proven instead (same session, on Contabo):** the full
  fighter state machine, exercised by synthetic Telnyx events through
  the real code — see `sim-evidence.txt`:
  - A) menu → menu → hold silence → human: DTMF plan sent, **disclosure
    spoken first**, polite close, hangup → `HUMAN REACHED` path OK.
  - B) auth wall at level 2: fighter stopped, **zero digits sent in
    reply**, close + hangup → `AUTH WALL` OK. (First run of this
    scenario failed its assertion — the test wrongly demanded the
    level-2 menu digit never be sent; it is sent *before* the prompt is
    heard, which is normal navigation. Assertion fixed to the real
    safety property; re-run passed. Both runs are in the evidence file.)
  - C) endless hold: vigil cap enforced at 1200 s → `TIMEOUT` OK.
  - The real dial entry point, run with no key, **refuses to dial** and
    exits 2 having spent $0 — the guard works as designed.
- **Recording:** none exists; no call occurred.
- **To unblock (one step, Jason's hands or a browser session):** sign in
  to the Telnyx portal (jasonclarkagain@gmail.com, Google sign-in),
  create an API key (Mission Control → API Keys), and put it in
  `/opt/phone-human-prototype/.env` on Contabo as `TELNYX_API_KEY`
  (plus `TELNYX_CONNECTION_ID` for a Call Control application and
  `TELNYX_FROM_NUMBER=+14353091029`), with the key also filed in the
  All Logins sheet per standing rule. The moment those exist,
  `python3 fighter.py dial` places attempt 1 of 3 with no code changes.
- **Hold duration:** n/a (no call). **Human reached:** no — no call.

---

## What this entry does and does not prove (for step 2, directory v1)

**Proves:** the navigation/disclosure/auth-wall/timeout logic is sound
and testable; the safety properties (disclosure first, no digits at an
auth wall, vigil cap, no-recording design, refuse-to-dial without
config) hold in code; the stack runs on Contabo with stdlib-only Python;
the book format works.

**Does NOT prove:** that Telnyx will carry the call (account standing,
balance, and the number's outbound enablement are all unverifiable
without the key); that LG's real tree matches the planned DTMF path
today (the path is from the known tree shape, unverified by a live
call); that Telnyx's speech gather transcribes hold-queue audio well
enough for human detection in the wild; hold-music false-positive rate;
or bridging to Jason's phone. Every one of those needs the one missing
input: the API key, then a single real call.
