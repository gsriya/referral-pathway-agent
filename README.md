# referral-pathway-agent

A small, tested model of an **AI admin co-worker for NHS outpatient referrals**: it checks each
referral before booking, hands anything doubtful to staff with a plain reason, books the rest in a
defensible order, and writes an audit line for every step.

Pure Python (standard library only). **All data is synthetic**: no real patients.

## What it does

| Step | How | Why it matters |
|---|---|---|
| Validate | NHS number check digit (modulus 11), required fields per specialty (e.g. ECG for cardiology), duplicates (same patient + specialty), already seen, specialty not offered, 2+ missed appointments | bad bookings waste clinic slots and confuse waiting-list figures |
| Hand off | stop and pass to staff with the reason, never guess | staff stay in control of anything unusual |
| Book | default order: clinical priority (2-week wait, urgent, routine), then longest wait | follows a typical trust access policy |
| Audit | one log entry per referral per step | every action can be reviewed |

## Results (400 referrals, 80 planted errors, seed 7)

```
caught 80 / 80 planted errors, 0 false hand-offs (same on seeds 1-5)
auto-booked 320, handed off 80
bad bookings with no checks: 80   with the agent: 0
audit entries: 720
hand-off reasons: duplicate 19, missing field 15, repeat DNA 14,
                  already seen 13, bad NHS number 11, wrong specialty 8
```

## The booking-order trade-off (the interesting part)

92 of the 320 clean referrals are already past their target on day one. With 12 slots a day,
the order you book in decides who waits:

| policy | new breaches | of which 2WW / urgent | avg days to slot for people already past target |
|---|---|---|---|
| first come, first served | 17 | 9 | 7.4 |
| **clinical priority, then longest wait** (default) | 20 | **4** | **5.0** |
| save targets (book the still-on-time first) | **0** | 0 | 23.3 |

"Save targets" makes the numbers look perfect but makes the patients who have already waited
longest wait about **3 weeks more**. The agent does not choose this on its own: it shows the trade-off
so the trust can decide, and defaults to clinical priority.

## Limitations

- Synthetic data and simple rules; real referral letters are free text and need extraction first.
- One slot pool per day; real clinics have per-specialty capacity and clinician rules.
- Duplicate check is exact (NHS number + specialty); real lists need fuzzy matching too.

## Run it

```bash
python run.py           # results + policy comparison, writes docs/results.json
python -m pytest -q     # 4 tests: check digit, all planted errors caught on 5 seeds, no false hand-offs, full audit
```
