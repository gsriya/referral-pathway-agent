"""Synthetic NHS-style outpatient referrals and a waiting list, with known errors planted.

No real patient data. Every planted error is recorded in `truth` so checks can be scored.
"""
import random
from datetime import date, timedelta

SPECIALTIES = {
    # specialty: fields a referral must include before it can be booked
    "cardiology": ["reason", "ecg"],
    "dermatology": ["reason", "photo"],
    "gastro": ["reason", "bloods"],
    "orthopaedics": ["reason", "xray"],
    "respiratory": ["reason", "spirometry"],
}
PRIORITIES = ["routine", "urgent", "2ww"]  # 2ww = suspected cancer, 2-week wait


def nhs_number(rng):
    """Valid 10-digit NHS number (modulus 11 check digit)."""
    while True:
        d = [rng.randint(0, 9) for _ in range(9)]
        total = sum(x * (10 - i) for i, x in enumerate(d))
        check = 11 - total % 11
        if check == 11:
            check = 0
        if check != 10:
            return "".join(map(str, d)) + str(check)


def make(n=400, today=date(2027, 1, 4), seed=7):
    rng = random.Random(seed)
    refs, truth = [], {}
    for i in range(n):
        spec = rng.choice(list(SPECIALTIES))
        pri = rng.choices(PRIORITIES, weights=[80, 15, 5])[0]
        r = {
            "id": f"R{i:04d}",
            "nhs_number": nhs_number(rng),
            "specialty": spec,
            "priority": pri,
            "received": today - timedelta(days=rng.randint(0, 150)),
            "fields": {f: True for f in SPECIALTIES[spec]},
            "status": "waiting",
            "dna_count": 0,
        }
        refs.append(r)

    errs = ["missing_field", "bad_nhs_number", "duplicate", "already_seen", "wrong_specialty", "repeat_dna"]
    bad = rng.sample(refs, int(n * 0.2))
    bad_ids = {r["id"] for r in bad}
    clean = [x for x in refs if x["id"] not in bad_ids]
    for r in bad:
        e = rng.choice(errs)
        truth[r["id"]] = e
        if e == "missing_field":
            r["fields"][rng.choice(SPECIALTIES[r["specialty"]][1:])] = False
        elif e == "bad_nhs_number":
            last = int(r["nhs_number"][-1])
            r["nhs_number"] = r["nhs_number"][:-1] + str((last + 1) % 10)
        elif e == "duplicate":
            twin = rng.choice(clean)  # twin stays clean, so this is a true duplicate
            r["nhs_number"], r["specialty"] = twin["nhs_number"], twin["specialty"]
            r["fields"] = {f: True for f in SPECIALTIES[r["specialty"]]}
            r["received"] = max(r["received"], twin["received"]) + timedelta(days=1)
        elif e == "already_seen":
            r["status"] = "seen"
        elif e == "wrong_specialty":
            r["specialty"] = "neurology"  # not offered by this trust's list
        elif e == "repeat_dna":
            r["dna_count"] = 2
    return refs, truth, today
