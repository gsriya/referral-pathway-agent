"""A small Juno-style worker: plan safe steps, validate each one, hand off when unsure, log everything."""
from datetime import timedelta
from .checks import problems, breach_risk, RTT_WEEKS


class Agent:
    def __init__(self, today, slots_per_day=12, policy="clinical"):
        self.today = today
        self.policy = policy
        self.slots_per_day = slots_per_day
        self.audit = []

    def log(self, rid, step, result, detail=""):
        self.audit.append({"ref": rid, "step": step, "result": result, "detail": detail})

    def order(self, refs):
        """Booking order. 'clinical' follows a typical NHS access policy: clinical priority, then
        longest wait. 'save_targets' books patients who can still be seen on time first; it avoids
        new breaches but pushes people who have already breached further back. That trade-off is a
        decision for the trust, so the agent only reports it."""
        pr = {"2ww": 0, "urgent": 1, "routine": 2}
        if self.policy == "save_targets":
            due = lambda r: r["received"] + timedelta(weeks=RTT_WEEKS[r["priority"]])
            late = lambda r: breach_risk(r, self.today) >= 1
            return sorted(refs, key=lambda r: (late(r), pr[r["priority"]] if late(r) else 0, due(r)))
        return sorted(refs, key=lambda r: (pr[r["priority"]], r["received"]))

    def run(self, refs):
        seen, clean, handoffs = {}, [], []
        # oldest first so the earlier referral keeps its place and the later one is the duplicate
        for r in sorted(refs, key=lambda x: x["received"]):
            issues = problems(r, seen)
            seen.setdefault((r["nhs_number"], r["specialty"]), r["id"])
            if issues:
                self.log(r["id"], "validate", "handoff", "; ".join(d for _, d in issues))
                handoffs.append((r, issues))
            else:
                self.log(r["id"], "validate", "ok")
                clean.append(r)

        clean = self.order(clean)
        booked = []
        for i, r in enumerate(clean):
            slot = self.today + timedelta(days=1 + i // self.slots_per_day)
            due = r["received"] + timedelta(weeks=RTT_WEEKS[r["priority"]])
            # validate the action before committing it, like a member of staff would
            if r["status"] != "waiting":
                self.log(r["id"], "book", "handoff", "status changed before booking")
                handoffs.append((r, [("state_changed", "status changed")]))
                continue
            note = "within target" if slot <= due else f"will breach by {(slot - due).days} days"
            self.log(r["id"], "book", "ok", f"{slot} ({note})")
            booked.append({**r, "slot": slot, "due": due, "breach": slot > due})
        return booked, handoffs
