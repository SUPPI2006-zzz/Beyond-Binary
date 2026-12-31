"""Interactive Experiment Laboratories with mathematical deterministic simulations (Phase 5.5B)."""
from __future__ import annotations

import math
import statistics
from typing import Any


EXPERIMENT_LABS: tuple[dict[str, Any], ...] = (
    {
        "lab_id": "LAB-DIGITAL-LOGIC",
        "title": "Digital Logic & Half-Adder Circuit Lab",
        "domain": "Electronics & Digital Logic",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Configure binary inputs A, B, and Cin to compute combinational gate outputs and Half/Full-Adder Sum & Carry.",
        "default_params": {"a": 1, "b": 0, "cin": 1, "gate": "HALF_ADDER"},
        "controls": [
            {"key": "a", "label": "Input A (0 or 1)", "type": "select", "options": [0, 1]},
            {"key": "b", "label": "Input B (0 or 1)", "type": "select", "options": [0, 1]},
            {"key": "cin", "label": "Carry In (0 or 1)", "type": "select", "options": [0, 1]},
            {"key": "gate", "label": "Circuit Mode", "type": "select", "options": ["HALF_ADDER", "FULL_ADDER", "NAND", "XOR"]},
        ],
    },
    {
        "lab_id": "LAB-PHYSICS-SPRING",
        "title": "Physics Damped Spring-Mass Simulator",
        "domain": "Physics & Mechanics",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Simulate Hooke's law & damped harmonic oscillation: m*x'' + c*x' + k*x = 0.",
        "default_params": {"mass_kg": 2.0, "spring_k": 50.0, "damping_c": 1.5, "x0_m": 0.4},
        "controls": [
            {"key": "mass_kg", "label": "Mass m (kg)", "type": "number", "min": 0.1, "max": 100, "step": 0.5},
            {"key": "spring_k", "label": "Spring Constant k (N/m)", "type": "number", "min": 1, "max": 500, "step": 5},
            {"key": "damping_c", "label": "Damping c (N*s/m)", "type": "number", "min": 0, "max": 50, "step": 0.5},
            {"key": "x0_m", "label": "Initial Displacement x0 (m)", "type": "number", "min": -5, "max": 5, "step": 0.1},
        ],
    },
    {
        "lab_id": "LAB-CHEMISTRY-TITRATION",
        "title": "Safe Virtual Acid-Base Titration Lab",
        "domain": "Virtual Chemistry",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Compute strong-acid (HCl) + strong-base (NaOH) neutralization pH, equivalence volume, and indicator color safely.",
        "default_params": {"acid_molarity": 0.1, "acid_vol_ml": 25.0, "base_molarity": 0.1, "base_added_ml": 20.0},
        "controls": [
            {"key": "acid_molarity", "label": "HCl Molarity (M)", "type": "number", "min": 0.01, "max": 2.0, "step": 0.05},
            {"key": "acid_vol_ml", "label": "HCl Volume (mL)", "type": "number", "min": 5, "max": 100, "step": 5},
            {"key": "base_molarity", "label": "NaOH Molarity (M)", "type": "number", "min": 0.01, "max": 2.0, "step": 0.05},
            {"key": "base_added_ml", "label": "NaOH Added (mL)", "type": "number", "min": 0, "max": 100, "step": 1},
        ],
    },
    {
        "lab_id": "LAB-ALGO-VIS",
        "title": "Interactive Binary Search & Trace Lab",
        "domain": "Algorithms & Data Structures",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Inspect O(log n) binary search mid-point probes on an editable sorted array.",
        "default_params": {"array_csv": "4, 9, 15, 22, 31, 48, 63, 77", "target": 48},
        "controls": [
            {"key": "array_csv", "label": "Sorted Numbers (CSV)", "type": "text"},
            {"key": "target", "label": "Target Value", "type": "number", "min": -1000, "max": 1000, "step": 1},
        ],
    },
    {
        "lab_id": "LAB-DB-QUERY",
        "title": "Database Index & Query Cost Estimator",
        "domain": "Databases & SQL",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Compare full table scan O(N) vs B-Tree index lookup O(log N) I/O page cost.",
        "default_params": {"row_count": 100000, "selectivity_pct": 2.0, "has_btree_index": 1},
        "controls": [
            {"key": "row_count", "label": "Table Rows", "type": "number", "min": 100, "max": 10000000, "step": 1000},
            {"key": "selectivity_pct", "label": "Filter Selectivity (%)", "type": "number", "min": 0.1, "max": 100, "step": 0.5},
            {"key": "has_btree_index", "label": "B-Tree Index Enabled (1/0)", "type": "select", "options": [1, 0]},
        ],
    },
    {
        "lab_id": "LAB-DATA-ANALYSIS",
        "title": "Statistical Distribution & Outlier Lab",
        "domain": "Data Science",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Compute mean, median, standard deviation, quartiles, and IQR outliers from editable samples.",
        "default_params": {"samples_csv": "12, 15, 14, 16, 18, 13, 15, 92"},
        "controls": [
            {"key": "samples_csv", "label": "Numeric Samples (CSV)", "type": "text"},
        ],
    },
    {
        "lab_id": "LAB-FINANCE-CALC",
        "title": "Financial NPV & Compound Growth Lab",
        "domain": "Finance",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Calculate Net Present Value (NPV) and compound future value across discount rates.",
        "default_params": {"initial_outlay": 10000, "annual_cashflow": 3500, "years": 4, "discount_rate_pct": 8.0},
        "controls": [
            {"key": "initial_outlay", "label": "Initial Outlay ($)", "type": "number", "min": 0, "max": 1000000, "step": 500},
            {"key": "annual_cashflow", "label": "Annual Cashflow ($)", "type": "number", "min": 0, "max": 500000, "step": 250},
            {"key": "years", "label": "Years", "type": "number", "min": 1, "max": 30, "step": 1},
            {"key": "discount_rate_pct", "label": "Discount Rate (%)", "type": "number", "min": 0.1, "max": 40, "step": 0.5},
        ],
    },
    {
        "lab_id": "LAB-PM-SCHEDULING",
        "title": "Critical Path Method (CPM) Scheduling Lab",
        "domain": "Project Management",
        "simulation_type": "mathematical_deterministic_simulation",
        "description": "Compute earliest finish, slack, and critical path across A->B->D and parallel A->C->D.",
        "default_params": {"a_days": 3, "b_days": 5, "c_days": 2, "d_days": 4},
        "controls": [
            {"key": "a_days", "label": "Task A Duration (days)", "type": "number", "min": 1, "max": 60, "step": 1},
            {"key": "b_days", "label": "Task B Duration (days)", "type": "number", "min": 1, "max": 60, "step": 1},
            {"key": "c_days", "label": "Task C Duration (days)", "type": "number", "min": 1, "max": 60, "step": 1},
            {"key": "d_days", "label": "Task D Duration (days)", "type": "number", "min": 1, "max": 60, "step": 1},
        ],
    },
)

LABS_BY_ID: dict[str, dict[str, Any]] = {lab["lab_id"]: lab for lab in EXPERIMENT_LABS}


def list_experiment_labs() -> list[dict[str, Any]]:
    return [dict(lab) for lab in EXPERIMENT_LABS]


def run_experiment_lab(lab_id: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    lab = LABS_BY_ID.get(lab_id)
    if lab is None:
        raise KeyError("Experiment lab not found.")
    p = {**lab["default_params"], **(params or {})}

    if lab_id == "LAB-DIGITAL-LOGIC":
        a = 1 if int(p.get("a", 0)) else 0
        b = 1 if int(p.get("b", 0)) else 0
        cin = 1 if int(p.get("cin", 0)) else 0
        gate = str(p.get("gate", "HALF_ADDER")).upper()
        if gate == "HALF_ADDER":
            res = {"sum": a ^ b, "carry": a & b}
            expl = f"Half-Adder: Sum = A XOR B ({a ^ b}), Carry = A AND B ({a & b})."
        elif gate == "FULL_ADDER":
            res = {"sum": a ^ b ^ cin, "cout": (a & b) | (cin & (a ^ b))}
            expl = f"Full-Adder with Cin={cin}: Sum={res['sum']}, Cout={res['cout']}."
        elif gate == "NAND":
            res = {"out": int(not (a & b))}
            expl = f"NAND({a}, {b}) = {res['out']}."
        else:
            res = {"out": a ^ b}
            expl = f"XOR({a}, {b}) = {res['out']}."
        return {"lab_id": lab_id, "simulation_type": lab["simulation_type"], "params": p, "outputs": res, "explanation": expl}

    if lab_id == "LAB-PHYSICS-SPRING":
        m = max(0.05, float(p.get("mass_kg", 2.0)))
        k = max(0.1, float(p.get("spring_k", 50.0)))
        c = max(0.0, float(p.get("damping_c", 1.5)))
        x0 = float(p.get("x0_m", 0.4))
        wn = math.sqrt(k / m)
        zeta = c / (2.0 * math.sqrt(k * m))
        period = (2.0 * math.pi) / wn
        regime = "underdamped" if zeta < 1.0 else ("critically_damped" if abs(zeta - 1.0) < 1e-6 else "overdamped")
        trajectory = []
        for step in range(6):
            t = step * 0.25
            decay = math.exp(-zeta * wn * t)
            wd = wn * math.sqrt(max(0.0, 1.0 - zeta * zeta))
            x = x0 * decay * (math.cos(wd * t) if zeta < 1.0 else (1.0 + wn * t))
            trajectory.append({"t_s": round(t, 2), "x_m": round(x, 4)})
        return {
            "lab_id": lab_id,
            "simulation_type": lab["simulation_type"],
            "params": p,
            "outputs": {
                "natural_freq_rad_s": round(wn, 3),
                "damping_ratio_zeta": round(zeta, 3),
                "period_s": round(period, 3),
                "regime": regime,
                "trajectory": trajectory,
            },
            "explanation": f"Natural frequency omega_n={wn:.2f} rad/s, zeta={zeta:.3f} ({regime}).",
        }

    if lab_id == "LAB-CHEMISTRY-TITRATION":
        ma = max(0.001, float(p.get("acid_molarity", 0.1)))
        va = max(1.0, float(p.get("acid_vol_ml", 25.0)))
        mb = max(0.001, float(p.get("base_molarity", 0.1)))
        vb = max(0.0, float(p.get("base_added_ml", 20.0)))
        eq_vol = (ma * va) / mb
        mol_a = ma * (va / 1000.0)
        mol_b = mb * (vb / 1000.0)
        total_l = (va + vb) / 1000.0
        if abs(mol_a - mol_b) < 1e-9:
            ph = 7.0
        elif mol_a > mol_b:
            ph = -math.log10((mol_a - mol_b) / total_l)
        else:
            poh = -math.log10((mol_b - mol_a) / total_l)
            ph = 14.0 - poh
        ph = max(0.0, min(14.0, ph))
        indicator = "Colorless (Acidic)" if ph < 8.2 else "Pink (Phenolphthalein Endpoint)"
        return {
            "lab_id": lab_id,
            "simulation_type": lab["simulation_type"],
            "params": p,
            "outputs": {"equivalence_vol_ml": round(eq_vol, 2), "ph": round(ph, 2), "indicator": indicator},
            "explanation": f"Equivalence point at {eq_vol:.2f} mL NaOH. Current pH={ph:.2f} ({indicator}).",
        }

    if lab_id == "LAB-ALGO-VIS":
        nums = sorted(int(x.strip()) for x in str(p.get("array_csv", "4,9,15,22")).split(",") if x.strip())
        target = int(p.get("target", 15))
        lo, hi = 0, len(nums) - 1
        steps = []
        found_idx = -1
        while lo <= hi:
            mid = (lo + hi) // 2
            steps.append({"lo": lo, "hi": hi, "mid": mid, "mid_val": nums[mid]})
            if nums[mid] == target:
                found_idx = mid
                break
            if nums[mid] < target:
                lo = mid + 1
            else:
                hi = mid - 1
        return {
            "lab_id": lab_id,
            "simulation_type": lab["simulation_type"],
            "params": p,
            "outputs": {"sorted_array": nums, "found_index": found_idx, "comparisons": len(steps), "steps": steps},
            "explanation": f"Binary search completed in {len(steps)} probes (O(log n)); found_index={found_idx}.",
        }

    if lab_id == "LAB-DB-QUERY":
        rows = max(1, int(p.get("row_count", 100000)))
        sel = max(0.01, min(100.0, float(p.get("selectivity_pct", 2.0))))
        indexed = bool(int(p.get("has_btree_index", 1)))
        full_scan_pages = max(1, rows // 100)
        matched_rows = int(rows * (sel / 100.0))
        btree_pages = int(math.ceil(math.log2(max(2, rows))) + max(1, matched_rows // 100))
        est_pages = btree_pages if (indexed and sel < 25.0) else full_scan_pages
        plan = "INDEX_SCAN" if (indexed and sel < 25.0) else "SEQ_SCAN"
        return {
            "lab_id": lab_id,
            "simulation_type": lab["simulation_type"],
            "params": p,
            "outputs": {"plan": plan, "estimated_pages_read": est_pages, "full_scan_pages": full_scan_pages, "matched_rows": matched_rows},
            "explanation": f"Planner chose {plan}: ~{est_pages} pages vs {full_scan_pages} full-scan pages.",
        }

    if lab_id == "LAB-DATA-ANALYSIS":
        vals = [float(x.strip()) for x in str(p.get("samples_csv", "12,15,14,16")).split(",") if x.strip()]
        if not vals:
            vals = [0.0]
        s_vals = sorted(vals)
        mean_v = statistics.fmean(vals)
        med_v = statistics.median(vals)
        std_v = statistics.pstdev(vals) if len(vals) > 1 else 0.0
        q1 = s_vals[len(s_vals) // 4]
        q3 = s_vals[(3 * len(s_vals)) // 4]
        iqr = q3 - q1
        outliers = [v for v in vals if v < q1 - 1.5 * iqr or v > q3 + 1.5 * iqr]
        return {
            "lab_id": lab_id,
            "simulation_type": lab["simulation_type"],
            "params": p,
            "outputs": {"count": len(vals), "mean": round(mean_v, 3), "median": round(med_v, 3), "std_dev": round(std_v, 3), "iqr": round(iqr, 3), "outliers": outliers},
            "explanation": f"n={len(vals)}, median={med_v:.2f}, IQR={iqr:.2f}, detected {len(outliers)} IQR outlier(s).",
        }

    if lab_id == "LAB-FINANCE-CALC":
        outlay = float(p.get("initial_outlay", 10000))
        cf = float(p.get("annual_cashflow", 3500))
        years = max(1, int(p.get("years", 4)))
        r = max(0.0001, float(p.get("discount_rate_pct", 8.0)) / 100.0)
        pv_sum = sum(cf / ((1.0 + r) ** t) for t in range(1, years + 1))
        npv = pv_sum - outlay
        return {
            "lab_id": lab_id,
            "simulation_type": lab["simulation_type"],
            "params": p,
            "outputs": {"present_value_sum": round(pv_sum, 2), "npv": round(npv, 2), "profitable": npv > 0},
            "explanation": f"Discounted PV=${pv_sum:,.2f}; NPV=${npv:,.2f} ({'positive' if npv > 0 else 'negative'}).",
        }

    # LAB-PM-SCHEDULING
    a_d = max(1, int(p.get("a_days", 3)))
    b_d = max(1, int(p.get("b_days", 5)))
    c_d = max(1, int(p.get("c_days", 2)))
    d_d = max(1, int(p.get("d_days", 4)))
    path_ab = a_d + b_d + d_d
    path_ac = a_d + c_d + d_d
    total = max(path_ab, path_ac)
    crit = "A -> B -> D" if b_d >= c_d else "A -> C -> D"
    return {
        "lab_id": lab_id,
        "simulation_type": lab["simulation_type"],
        "params": p,
        "outputs": {"total_days": total, "critical_path": crit, "b_slack_days": max(0, c_d - b_d), "c_slack_days": max(0, b_d - c_d)},
        "explanation": f"Critical Path: {crit} ({total} days). Non-critical branch slack = {abs(b_d - c_d)} day(s).",
    }
