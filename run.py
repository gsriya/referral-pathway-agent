"""Run the agent on synthetic data and score it against the planted errors."""
import json
from collections import Counter
from rpa.data import make
from rpa.agent import Agent
from rpa.checks import breach_risk


def policy_compare(seed=7):
    """New breaches and extra wait for people already past target, under each booking policy."""
    out = {}
    for policy in ["fifo", "clinical", "save_targets"]:
        refs, _, today = make(seed=seed)
        a = Agent(today, policy="clinical" if policy == "fifo" else policy)
        booked, _ = a.run(refs)
        if policy == "fifo":
            booked = sorted(booked, key=lambda r: r["received"])
            for i, b in enumerate(booked):
                b["slot"] = today + __import__("datetime").timedelta(days=1 + i // a.slots_per_day)
                b["breach"] = b["slot"] > b["due"]
        late = [b for b in booked if breach_risk(b, today) >= 1]
        out[policy] = {
            "new_breaches": sum(1 for b in booked if b["breach"] and breach_risk(b, today) < 1),
            "new_breaches_2ww_urgent": sum(1 for b in booked if b["breach"] and breach_risk(b, today) < 1 and b["priority"] != "routine"),
            "avg_days_to_slot_already_breached": round(sum((b["slot"] - today).days for b in late) / len(late), 1),
        }
    return out


def evaluate(seed=7, policy="clinical"):
    refs, truth, today = make(seed=seed)
    agent = Agent(today, policy=policy)
    booked, handoffs = agent.run(refs)
    flagged = {r["id"]: [c for c, _ in iss] for r, iss in handoffs}
    tp = sum(1 for rid, e in truth.items() if rid in flagged and e in flagged[rid])
    fp = sum(1 for rid in flagged if rid not in truth)
    # naive baseline: book everything first-come-first-served, no checks
    base_bad = len(truth)
    already_breached = sum(1 for r in refs if r["id"] not in truth and breach_risk(r, today) >= 1)
    return {
        "referrals": len(refs),
        "planted_errors": len(truth),
        "caught": tp,
        "recall": round(tp / len(truth), 3),
        "false_handoffs": fp,
        "auto_booked": len(booked),
        "handoff_reasons": dict(Counter(c for codes in flagged.values() for c in codes)),
        "bad_bookings_without_checks": base_bad,
        "bad_bookings_with_agent": sum(1 for b in booked if b["id"] in truth),
        "already_past_target_today": already_breached,
        "audit_entries": len(agent.audit),
    }, agent, booked


if __name__ == "__main__":
    res, agent, booked = evaluate()
    print(json.dumps(res, indent=2))
    res["policies"] = policy_compare()
    print(json.dumps(res["policies"], indent=2))
    print("\nFirst 5 bookings (clinical priority, then longest wait):")
    for b in booked[:5]:
        print(f"  {b['id']} {b['priority']:<7} {b['specialty']:<12} slot {b['slot']}  target {b['due']}")
    print("\nSample hand-offs:")
    for a in [x for x in agent.audit if x["result"] == "handoff"][:5]:
        print(f"  {a['ref']}: {a['detail']}")
    seeds = [evaluate(s)[0] for s in range(1, 6)]
    print("\nRecall on seeds 1-5:", [s["recall"] for s in seeds], " false hand-offs:", [s["false_handoffs"] for s in seeds])
    json.dump(res, open("docs/results.json", "w"), indent=2)
