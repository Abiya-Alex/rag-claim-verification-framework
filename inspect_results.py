"""Print archived independent FEVER metrics; no model inference."""
import json
from pathlib import Path

path = Path(__file__).resolve().parent / "experiments/supplementary/s06d_independent_fever_evaluation/results/s06d_final_summary.json"
result = json.loads(path.read_text(encoding="utf-8-sig"))
print("Archived independent FEVER evaluation")
print("Claims:", result["claims"])
for action, count in result["predicted_action_counts"].items():
    print(f"{action}: {count}")
for key in ("coverage", "acceptance_risk", "rejection_risk", "selective_accuracy"):
    m = result[key]
    print(f"{key}: {m['numerator']}/{m['denominator']} ({m['rate']:.2%})")
print("Small decisive denominators; not a safety guarantee.")
