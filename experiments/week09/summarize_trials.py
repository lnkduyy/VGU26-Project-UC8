import argparse, csv

def summarize_trials(rows, since):
    out = {}
    for r in rows:
        if r["timestamp"] < since:
            continue
        c = out.setdefault(r["object_type"], {"n": 0, "success": 0, "fallback": 0, "hold": 0})
        c["n"] += 1
        c["success"] += r["grasp_success"] == "True" and r["place_success"] == "True"
        c["fallback"] += r.get("fallback_used", "False") == "True"
        c["hold"] += r.get("plan_outcome", "success") != "success"
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--since", required=True, help='e.g. "2026-12-13 00:00:00"')
    a = ap.parse_args()
    with open(a.csv_path, newline="") as f:
        s = summarize_trials(list(csv.DictReader(f)), a.since)
    print("| Colour | n | success | chain used | hold |\n|---|---|---|---|---|")
    for k in sorted(s):
        v = s[k]
        print(f"| {k} | {v['n']} | {v['success']} | {v['fallback']} | {v['hold']} |")
    print("\nSuccess is command-based (grasp/place flags set after the command). "
          "'chain used' = Cartesian failed and the planner chain ran in that cycle.")
