"""Validation rules and RTT (referral to treatment) maths."""
from .data import SPECIALTIES

RTT_WEEKS = {"routine": 18, "urgent": 6, "2ww": 2}


def valid_nhs_number(s):
    if len(s) != 10 or not s.isdigit():
        return False
    total = sum(int(c) * (10 - i) for i, c in enumerate(s[:9]))
    check = 11 - total % 11
    check = 0 if check == 11 else check
    return check != 10 and check == int(s[9])


def problems(r, seen_keys):
    """Return a list of (code, reason). Empty list = safe to book."""
    out = []
    if not valid_nhs_number(r["nhs_number"]):
        out.append(("bad_nhs_number", "NHS number fails check digit"))
    if r["specialty"] not in SPECIALTIES:
        out.append(("wrong_specialty", f"'{r['specialty']}' is not on this trust's list"))
    else:
        miss = [f for f, ok in r["fields"].items() if not ok]
        if miss:
            out.append(("missing_field", "missing " + ", ".join(miss)))
    key = (r["nhs_number"], r["specialty"])
    if key in seen_keys:
        out.append(("duplicate", f"same patient and specialty as {seen_keys[key]}"))
    if r["status"] == "seen":
        out.append(("already_seen", "patient already seen; should leave the list"))
    if r["dna_count"] >= 2:
        out.append(("repeat_dna", "2+ missed appointments; clinician review per access policy"))
    return out


def weeks_waited(r, today):
    return (today - r["received"]).days / 7


def breach_risk(r, today):
    """Share of the RTT target already used (1.0 = at breach)."""
    return weeks_waited(r, today) / RTT_WEEKS[r["priority"]]
