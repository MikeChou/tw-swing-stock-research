"""Two-snapshot industry rotation comparison; no forward-looking inference."""
from __future__ import annotations
import math

def compare_industry_snapshots(previous, current):
    """Compare two already-computed industry strength snapshots.

    Snapshot identity is market + industry_code + dictionary_version.
    Requires strictly increasing as-of dates; unmatched groups are not ranked.
    """
    prev_date, curr_date = previous.get("as_of"), current.get("as_of")
    if not isinstance(prev_date, str) or not isinstance(curr_date, str) or curr_date <= prev_date:
        raise ValueError("current snapshot as_of must be later than previous snapshot")
    def index(snapshot):
        output = {}
        for row in snapshot.get("industries", []):
            key = (row.get("market"), row.get("industry_code"), row.get("industry_dictionary_version"))
            if key in output:
                raise ValueError(f"duplicate industry snapshot key: {key}")
            try:
                r20 = float(row["median_relative_20"]); breadth = float(row["positive_breadth_20"])
            except (KeyError, TypeError, ValueError):
                continue
            if not math.isfinite(r20) or not math.isfinite(breadth) or not 0 <= breadth <= 1:
                continue
            output[key] = (r20, breadth, int(row.get("member_count", 0)))
        return output
    old, new = index(previous), index(current)
    results = []
    for key in sorted(set(old).intersection(new)):
        old_r, old_b, old_n = old[key]; new_r, new_b, new_n = new[key]
        delta_r, delta_b = new_r - old_r, new_b - old_b
        if delta_r > 0 and delta_b > 0: state = "strengthening"
        elif delta_r < 0 and delta_b < 0: state = "weakening"
        elif delta_r > 0 and delta_b < 0: state = "narrow_leadership"
        elif delta_r < 0 and delta_b > 0: state = "broadening_but_lagging"
        else: state = "mixed_or_flat"
        results.append({"market": key[0], "industry_code": key[1],
                        "industry_dictionary_version": key[2],
                        "previous_relative_20": old_r, "current_relative_20": new_r,
                        "relative_20_change": delta_r,
                        "previous_positive_breadth_20": old_b,
                        "current_positive_breadth_20": new_b,
                        "breadth_change": delta_b,
                        "previous_member_count": old_n, "current_member_count": new_n,
                        "rotation_state": state})
    return {"previous_as_of": prev_date, "current_as_of": curr_date,
            "matched_industry_count": len(results), "industries": results}