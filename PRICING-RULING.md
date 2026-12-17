# Pricing ruling — "Get Me a Human" (working name)

**Jason's ruling, Dec 12, 2026, 4:52 PM MST:** "Offer both $5/call and monthly.
Build the one-company prototype proof."

## The ruling, recorded

The app ships with **BOTH** price shapes:

1. **Per-call:** **$5 per successful human connect.** No human reached = **no
   charge** (matches HoldGone's proven trust story). Auth-wall stops, timeouts,
   and tree failures are not billable events — a connect is billable only when
   a human answers and the user is bridged.
2. **Subscription:** a monthly plan anchored at **~$8.99/month** (Telebee's
   proven anchor; PersonPlease's $89/year ≈ $7.42/mo is the floor reference).
   The **final monthly number is Jason's to set when the front-end is built** —
   the anchor is recorded here, not decided. Subscription carries the spec's
   fair-use minute pool and per-account concurrency cap (the meter, on the
   record).

## Context from spec v0 (checked Dec 12, 2026)

- Market anchors: HoldGone $5/call (no human, no charge); Telebee $8.99/mo;
  PersonPlease ~$7.42/mo planned; No Sitting On Hold $2.49/hour.
- At these anchors, Jason's ~$1,000/month living target ≈ 200 successful
  calls/month at $5, or ~115 subscribers at $8.99 — before costs/fees.
- Cost side: Telnyx outbound to toll-free ≈ $0.002/min, so even a 60-minute
  hold vigil costs ~12¢ in carrier minutes; margin is not the problem.
- Billing guardrails (spec, binding): sell a *software subscription / per-call
  service fee* in plain language — never "phone service" or telemarketing
  wording (Stripe's lists); BTC checkout beside the card button from day one;
  frequent payouts; no trials-with-traps.
