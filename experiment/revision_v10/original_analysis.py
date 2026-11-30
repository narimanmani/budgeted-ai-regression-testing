"""A01--A14 analysis of retained v9 records. No runner or native entry point.

``analyze_original(workspace, outdir)`` reads the existing bank and saved JSON
trajectories. ``summarize_existing_trajectory(bank, tr)`` also accepts a BankIndex
from the separate offline sensitivity engine. All rates use explicit counts and
return None for a zero denominator. Opportunity identities are shared by matched
methods; repeated passes/episodes are never called independent defects.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path


SOURCE_RUN = Path("experiment/runs/transfer_v9_20261101")
METHODS = ("seeded_random", "cost_only", "impact_only", "history_only",
           "always_combined", "CG1", "budgeted_retest_all")
SET_FIELDS = ("reference_opportunity_ids", "detected_opportunity_ids",
              "reference_defect_ids", "detected_defect_ids")
COUNT_FIELDS = (
    "reference_regression_opportunities", "selected_true_regressions",
    "detected_true_regressions", "selected_pairs", "selected_nonregression_pairs",
    "operational_alarms", "reference_discordant_alarms", "repair_alarms",
    "endpoint_judgments", "reference_passing_endpoints", "reference_failing_endpoints",
    "operational_false_failures", "operational_false_passes", "controlled_endpoint_flips",
    "fault_introduction_episodes", "reference_revealing_fault_introduction_episodes",
    "detected_fault_introduction_episodes", "profile_requests", "selected_requests",
    "allocated_requests", "true_historical_positive_events", "false_historical_positive_events",
    "missed_selected_historical_positive_events", "historical_positive_events",
    "observed_edges", "omitted_edges", "retained_edges", "impact_blocks",
    "cg1_gate_checked_decisions", "cg1_gate_enabled_decisions", "cg1_gate_rejected_decisions",
    "cg1_gate_unchecked_decisions", "cg1_history_arm_decisions",
    "cg1_rejected_useful_history_decisions", "cg1_gate_rejected_with_false_positive_history_decisions",
    "cg1_gate_rejected_with_incompatible_history_decisions",
)
RATE_DEFINITIONS = {
    "unique_defect_recall": ("detected_unique_defects", "reference_revealing_unique_defects"),
    "episode_recall": ("detected_fault_introduction_episodes", "reference_revealing_fault_introduction_episodes"),
    "selection_recall": ("selected_true_regressions", "reference_regression_opportunities"),
    "recognition_recall": ("detected_true_regressions", "selected_true_regressions"),
    "task_recall": ("detected_true_regressions", "reference_regression_opportunities"),
    "alarm_precision": ("detected_true_regressions", "operational_alarms"),
    "false_alarm_rate": ("reference_discordant_alarms", "selected_nonregression_pairs"),
    "endpoint_false_fail_rate": ("operational_false_failures", "reference_passing_endpoints"),
    "endpoint_false_pass_rate": ("operational_false_passes", "reference_failing_endpoints"),
    "realized_endpoint_flip_rate": ("controlled_endpoint_flips", "endpoint_judgments"),
    "realized_edge_omission_rate": ("omitted_edges", "observed_edges"),
    "requests_per_true_detection": ("allocated_requests", "detected_true_regressions"),
    "requests_per_unique_detected_defect_in_stratum": ("allocated_requests", "detected_unique_defects"),
    "requests_per_detected_defect_trajectory_instance": ("allocated_requests", "detected_defect_trajectory_instances"),
}


def ratio(numerator, denominator):
    return numerator / denominator if denominator and numerator is not None else None


class _RawBank:
    def __init__(self, data):
        self.settings = {s["setting_id"]: s for s in data["settings"]}
        self.records = {(r["setting_id"], r["case_id"], r["state"], r["task_id"], r["pass_index"]): r
                        for r in data["records"]}

    def record(self, *key):
        return self.records[key]


def _bank(bank):
    return _RawBank(bank) if isinstance(bank, dict) else bank


def _opportunity(sid, case_id, native_pass, episode_index, task):
    return f"{sid}/{case_id}/pass{native_pass}/episode{episode_index:02d}/{task}"


def _defect(sid, case_id):
    return f"{sid}/{case_id}"


def _positive(event):
    return bool(event.get("timely", True) and event["old_primary_pass"] and not event["new_primary_pass"])


def _request_units(pair):
    return pair.get("request_units", pair["receipt"].get("request_units", 2))


def _rates(row):
    row["missed_reference_regressions"] = row.get("reference_regression_opportunities", 0) - row.get("detected_true_regressions", 0)
    for name, (num, den) in RATE_DEFINITIONS.items():
        row[name] = ratio(row.get(num, 0), row.get(den, 0))
    selection, recognition = row["selection_recall"], row["recognition_recall"]
    row["selection_times_recognition"] = (selection * recognition if selection is not None and recognition is not None else None)
    return row


def _state_label(old, new):
    return ("P" if old else "F") + ("P" if new else "F")


def _analyze_trajectory(bank, tr, diagnostics=False):
    bank = _bank(bank)
    identity = tr["identity"]
    sid, native_pass = identity["setting_id"], identity["native_pass"]
    setting = bank.settings[sid]
    tasks = setting["task_ids"]
    tid = tr["trajectory_id"]
    summary = {**identity, "trajectory_id": tid, **{key: 0 for key in COUNT_FIELDS}, "trajectory_count": 1}
    sets = {key: set() for key in SET_FIELDS}
    episodes, events, histories, gates, latencies, state_rows = [], [], [], [], [], []
    by_case = defaultdict(Counter)
    case_sets = defaultdict(lambda: {key: set() for key in SET_FIELDS})
    prior = []
    requests = 0
    recorded_native_seconds = 0.0
    first_alarm = None
    first_alarm_seconds = None
    for episode in tr["episodes"]:
        idx, case_id = episode["episode_index"], episode["case_id"]
        is_fault = episode.get("direction") == "fault"
        reference = {}
        for task in tasks:
            old = bank.record(sid, case_id, episode["old_state"], task, native_pass)
            new = bank.record(sid, case_id, episode["new_state"], task, native_pass)
            reference[task] = (old, new)
        revealing = {task for task, (old, new) in reference.items()
                     if is_fault and old["contract_pass"] and not new["contract_pass"]}
        defect = _defect(sid, case_id)
        ref_ids = {_opportunity(sid, case_id, native_pass, idx, task) for task in revealing}
        sets["reference_opportunity_ids"].update(ref_ids)
        case_sets[case_id]["reference_opportunity_ids"].update(ref_ids)
        if revealing:
            sets["reference_defect_ids"].add(defect)
            case_sets[case_id]["reference_defect_ids"].add(defect)
        counts = Counter({"reference_regression_opportunities": len(revealing),
                          "fault_introduction_episodes": int(is_fault),
                          "reference_revealing_fault_introduction_episodes": int(bool(revealing))})
        acquisition = episode.get("acquisition") or {}
        start_requests = requests
        requests += acquisition.get("requests", 0)
        recorded_native_seconds += acquisition.get("native_seconds", 0.0)
        ep_first_alarm = None
        ep_first_seconds = None
        current_events = []
        selected_tasks = {p["receipt"]["task_id"] for p in episode["selected_pairs"]}
        for position, pair in enumerate(episode["selected_pairs"], 1):
            receipt = pair["receipt"]
            task = receipt["task_id"]
            old, new = reference[task]
            old_ref, new_ref = old["contract_pass"], new["contract_pass"]
            regression = task in revealing
            alarm = receipt["old_operational_pass"] and not receipt["new_operational_pass"]
            # References in repair episodes remain in the alarm denominator, but
            # never manufacture a historical-defect-recall opportunity.
            pair_regression_any_direction = old_ref and not new_ref
            if pair_regression_any_direction and not is_fault:
                raise ValueError("A repair creates an old-pass/new-fail reference opportunity; explicit new direction policy required")
            event = pair.get("history_event", {"old_primary_pass": receipt.get("old_history_pass", receipt["old_operational_pass"]),
                                                "new_primary_pass": receipt.get("new_history_pass", receipt["new_operational_pass"]),
                                                "changed_tokens": episode["predecision"]["public_changed_tokens"], "timely": True})
            historical_positive = _positive(event)
            counts.update({
                "selected_pairs": 1, "selected_true_regressions": int(regression),
                "selected_nonregression_pairs": int(not regression),
                "detected_true_regressions": int(regression and alarm),
                "operational_alarms": int(alarm),
                "reference_discordant_alarms": int(alarm and not regression),
                "repair_alarms": int(alarm and not old_ref and new_ref),
                "endpoint_judgments": 2,
                "reference_passing_endpoints": int(old_ref) + int(new_ref),
                "reference_failing_endpoints": int(not old_ref) + int(not new_ref),
                "operational_false_failures": int(old_ref and not receipt["old_operational_pass"]) + int(new_ref and not receipt["new_operational_pass"]),
                "operational_false_passes": int(not old_ref and receipt["old_operational_pass"]) + int(not new_ref and receipt["new_operational_pass"]),
                "controlled_endpoint_flips": int(receipt.get("old_mask_flipped", old_ref != receipt["old_operational_pass"])) + int(receipt.get("new_mask_flipped", new_ref != receipt["new_operational_pass"])),
                "true_historical_positive_events": int(historical_positive and regression),
                "false_historical_positive_events": int(historical_positive and not regression),
                "missed_selected_historical_positive_events": int(not historical_positive and regression),
                "historical_positive_events": int(historical_positive),
            })
            requests += _request_units(pair)
            # Reused old endpoints do not consume fresh time in cache sensitivity.
            # Original saved trajectories always charge both endpoints.
            if _request_units(pair) == 2:
                recorded_native_seconds += old["elapsed_seconds"] + new["elapsed_seconds"]
            else:
                recorded_native_seconds += new["elapsed_seconds"]
            opportunity = _opportunity(sid, case_id, native_pass, idx, task)
            if regression and alarm:
                sets["detected_opportunity_ids"].add(opportunity)
                sets["detected_defect_ids"].add(defect)
                case_sets[case_id]["detected_opportunity_ids"].add(opportunity)
                case_sets[case_id]["detected_defect_ids"].add(defect)
                if first_alarm is None:
                    first_alarm, first_alarm_seconds = requests, recorded_native_seconds
                if ep_first_alarm is None:
                    ep_first_alarm = requests - start_requests
                    ep_first_seconds = recorded_native_seconds
            ev = {"task_id": task, "episode_index": idx, "case_id": case_id,
                  "reference_positive": regression, "historical_positive": historical_positive,
                  "changed_tokens": list(event.get("changed_tokens", [])),
                  "classification": ("true_positive" if regression else "false_positive") if historical_positive
                                    else ("missed_selected_positive" if regression else "true_negative")}
            current_events.append(ev)
            if diagnostics:
                events.append({**identity, "trajectory_id": tid, "episode_index": idx, "case_id": case_id,
                    "task_id": task, "selection_position": position, "reference_state": _state_label(old_ref, new_ref),
                    "recognition_alarm": alarm, "historical_positive": historical_positive,
                    "history_classification": ev["classification"], "changed_tokens": ev["changed_tokens"],
                    "request_units": _request_units(pair), "cumulative_requests_after_pair": requests,
                    "true_alarm": regression and alarm})
                state_rows.append({"analysis_frame": identity.get("analysis_frame"), "horizon": identity.get("horizon"),
                    "setting_id": sid, "method": identity["method"], "checker_level": identity.get("checker_level"),
                    "reference_state": _state_label(old_ref, new_ref), "selected_pairs": 1,
                    "alarms": int(alarm), "true_alarms": int(alarm and regression),
                    "discordant_alarms": int(alarm and not regression)})
        counts["detected_fault_introduction_episodes"] = int(bool(counts["detected_true_regressions"]))
        impact_stats = episode.get("impact_stats", {})
        impact_available = episode["predecision"].get("impact") is not None
        for name in ("observed_edges", "retained_edges", "omitted_edges"):
            counts[name] = impact_stats.get(name, 0)
        counts["impact_blocks"] = int(impact_available)
        decision = episode["predecision"]["decision"]
        positive = [e for e in prior if e["historical_positive"]]
        true_positive = [e for e in positive if e["reference_positive"]]
        false_positive = [e for e in positive if not e["reference_positive"]]
        missed_positive = [e for e in prior if e["reference_positive"] and not e["historical_positive"]]
        tokens = set(episode["predecision"].get("public_changed_tokens", []))
        compatible = [e for e in positive if tokens.intersection(e["changed_tokens"])]
        useful = [e for e in true_positive if tokens.intersection(e["changed_tokens"]) and e["task_id"] in revealing]
        if identity["method"] == "CG1":
            checked = "global_history_eligible" in decision
            enabled = decision.get("global_history_eligible", False)
            counts.update({"cg1_gate_checked_decisions": int(checked),
                "cg1_gate_enabled_decisions": int(checked and enabled),
                "cg1_gate_rejected_decisions": int(checked and bool(positive) and not enabled),
                "cg1_gate_unchecked_decisions": int(not checked),
                "cg1_history_arm_decisions": int(decision.get("chosen_arm") in ("I0_H1", "I1_H1")),
                "cg1_rejected_useful_history_decisions": int(checked and not enabled and bool(useful)),
                "cg1_gate_rejected_with_false_positive_history_decisions": int(checked and not enabled and bool(false_positive)),
                "cg1_gate_rejected_with_incompatible_history_decisions": int(checked and not enabled and len(compatible) < len(positive)),
            })
            if diagnostics:
                gates.append({**identity, "trajectory_id": tid, "episode_index": idx, "case_id": case_id,
                    "direction": episode["direction"], "gate_checked": checked,
                    "global_history_eligible": enabled if checked else None,
                    "chosen_arm": decision.get("chosen_arm"), "selected_pairs": len(selected_tasks),
                    "prior_positive_events": len(positive), "prior_true_positive_events": len(true_positive),
                    "prior_false_positive_events": len(false_positive), "compatible_positive_events": len(compatible),
                    "incompatible_positive_events": len(positive)-len(compatible),
                    "useful_compatible_true_events": len(useful),
                    "useful_compatible_true_task_ids": sorted({e["task_id"] for e in useful}),
                    "rejected_useful_history": checked and not enabled and bool(useful),
                    "current_public_tokens": sorted(tokens), "reasons": decision.get("reasons", [])})
        for name in COUNT_FIELDS:
            if name not in ("profile_requests", "selected_requests", "allocated_requests"):
                summary[name] += counts[name]
                by_case[case_id][name] += counts[name]
        if diagnostics:
            ep_record = {**identity, "trajectory_id": tid, "episode_index": idx, "case_id": case_id,
                "direction": episode["direction"], "old_state": episode["old_state"], "new_state": episode["new_state"],
                **dict(counts), "selected_task_ids": sorted(selected_tasks),
                "reference_revealing_task_ids": sorted(revealing), "acquisition_requests": acquisition.get("requests", 0),
                "requests_this_episode": requests-start_requests, "cumulative_requests": requests,
                "impact_block_available": impact_available, "impact_admission_reason": impact_stats.get("admission_reason"),
                "realization_denominator_scope": "Repeated allocated endpoint judgments and repeated old-graph edge instances; not independent physical observations",
                "realized_edge_omission_rate": ratio(counts["omitted_edges"], counts["observed_edges"]),
                "realized_endpoint_flip_rate": ratio(counts["controlled_endpoint_flips"], counts["endpoint_judgments"])}
            episodes.append(ep_record)
            history_counts = Counter(e["task_id"] for e in positive)
            reference_counts = Counter(e["task_id"] for e in prior if e["reference_positive"])
            costs = episode["predecision"].get("pair_costs", {})
            recorded_order = decision.get("nominal_ordered_task_ids", [])
            limit = episode["predecision"].get("pair_limit", 0)
            use_history = decision.get("chosen_arm") in ("I0_H1", "I1_H1")
            diagnostic_order = (sorted(recorded_order, key=lambda t: (-reference_counts[t], costs[t], t))
                                if use_history and all(t in costs for t in recorded_order) else list(recorded_order))
            recorded_prefix, diagnostic_prefix = set(recorded_order[:limit]), set(diagnostic_order[:limit])
            prior_false_tasks = {e["task_id"] for e in false_positive}
            histories.append({**identity, "trajectory_id": tid, "episode_index": idx, "case_id": case_id,
                "direction": episode["direction"], "prior_selected_events": len(prior),
                "prior_true_positive_events": len(true_positive), "prior_false_positive_events": len(false_positive),
                "prior_missed_selected_positive_events": len(missed_positive),
                "current_selected_prior_false_positive_task_ids": sorted(selected_tasks & prior_false_tasks),
                "current_revealing_prior_false_positive_task_ids": sorted(revealing & prior_false_tasks),
                "own_observed_history_counts": dict(history_counts), "earlier_selected_reference_positive_counts": dict(reference_counts),
                "chosen_arm_uses_history": use_history,
                "recorded_order": recorded_order, "reference_history_rank_diagnostic_order": diagnostic_order,
                "fixed_feature_prefix_changed": recorded_prefix != diagnostic_prefix,
                "recorded_prefix_reference_revealing_count": len(recorded_prefix & revealing),
                "diagnostic_prefix_reference_revealing_count": len(diagnostic_prefix & revealing),
                "revealing_tasks_outside_recorded_inside_diagnostic_prefix": sorted((diagnostic_prefix-recorded_prefix) & revealing),
                "diagnostic_scope": "same earlier selected observations/current paid costs/recorded candidate pool/chosen arm; evaluator-only labels; no trajectory causal attribution"})
            if revealing:
                latencies.append({**identity, "trajectory_id": tid, "episode_index": idx, "case_id": case_id,
                    "detected": ep_first_alarm is not None, "censored": ep_first_alarm is None,
                    "requests_to_first_true_alarm_or_censor": ep_first_alarm if ep_first_alarm is not None else requests-start_requests,
                    "includes_episode_acquisition": True})
        prior.extend(current_events)
    final_costs = tr["final_costs"]
    summary["profile_requests"] = final_costs.get("profile_requests", 0)
    summary["selected_requests"] = final_costs.get("selected_requests", 0)
    summary["allocated_requests"] = summary["profile_requests"] + summary["selected_requests"]
    if requests != summary["allocated_requests"]:
        raise ValueError(f"Request trace does not reconcile for {tid}: {requests} != {summary['allocated_requests']}")
    summary["recorded_native_seconds"] = final_costs.get("profile_native_seconds", 0) + final_costs.get("selected_native_seconds", 0)
    summary["recorded_native_seconds_to_first_true_alarm_proxy"] = first_alarm_seconds
    summary["requests_to_first_true_alarm"] = first_alarm
    summary["detection_latency_censored"] = first_alarm is None
    summary["request_latency_observed_or_censor"] = first_alarm if first_alarm is not None else requests
    summary["controller_online_detection_wall_time_available"] = False
    summary["reference_revealing_unique_defects"] = len(sets["reference_defect_ids"])
    summary["detected_unique_defects"] = len(sets["detected_defect_ids"])
    summary["reference_defect_trajectory_instances"] = summary["reference_revealing_unique_defects"]
    summary["detected_defect_trajectory_instances"] = summary["detected_unique_defects"]
    summary.update({key: sorted(value) for key, value in sets.items()})
    _rates(summary)
    cases = []
    for case_id, counts in by_case.items():
        case_summary = {**identity, "trajectory_id": tid, "case_id": case_id, **dict(counts),
                        "trajectory_count": 1, "profile_requests": None, "selected_requests": None,
                        "allocated_requests": None}
        # Acquisition is shared across upstream cases. Never invent a case-level
        # allocation of that shared cost.
        case_summary.update({key: sorted(value) for key, value in case_sets[case_id].items()})
        case_summary["reference_revealing_unique_defects"] = len(case_sets[case_id]["reference_defect_ids"])
        case_summary["detected_unique_defects"] = len(case_sets[case_id]["detected_defect_ids"])
        case_summary["reference_defect_trajectory_instances"] = case_summary["reference_revealing_unique_defects"]
        case_summary["detected_defect_trajectory_instances"] = case_summary["detected_unique_defects"]
        _rates(case_summary)
        cases.append(case_summary)
    return {"summary": summary, "episodes": episodes, "events": events, "histories": histories,
            "gates": gates, "episode_latencies": latencies, "state_rows": state_rows, "cases": cases}


def summarize_existing_trajectory(bank, tr):
    """Return JSON-serializable counts, rates and matched opportunity/case IDs."""
    return _analyze_trajectory(bank, tr)["summary"]


def _aggregate(rows, keys):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row.get(key) for key in keys)].append(row)
    result = []
    for key, items in sorted(grouped.items(), key=lambda kv: str(kv[0])):
        row = dict(zip(keys, key))
        for field in (*COUNT_FIELDS, "trajectory_count", "reference_defect_trajectory_instances", "detected_defect_trajectory_instances"):
            values = [item.get(field) for item in items]
            row[field] = None if values and all(v is None for v in values) else sum(v or 0 for v in values)
        for field in SET_FIELDS:
            row[field] = sorted(set().union(*(set(item.get(field, [])) for item in items)))
        row["reference_revealing_unique_defects"] = len(row["reference_defect_ids"])
        row["detected_unique_defects"] = len(row["detected_defect_ids"])
        row["native_passes"] = sorted({item["native_pass"] for item in items if "native_pass" in item})
        row["recorded_native_seconds"] = sum(item.get("recorded_native_seconds", 0) for item in items)
        _rates(row)
        result.append(row)
    return result


def _matched(rows, drop=()):
    # Include all scalar identity dimensions from sensitivity engines too.
    excluded = {"method", *drop}
    names = ["analysis_frame", "horizon", "setting_id", "sequence_order", "native_pass",
             "impact_level", "checker_level", "request_budget"]
    grouped = defaultdict(dict)
    for row in rows:
        key = tuple((name, row.get(name)) for name in names if name not in excluded)
        if row["method"] in grouped[key]:
            raise ValueError("Duplicate method in a matched stratum")
        grouped[key][row["method"]] = row
    return grouped


def pareto_rows(rows):
    """Exact three-objective dominance within original matched pass strata."""
    output = []
    for key, methods in _matched(rows).items():
        for method, row in methods.items():
            objectives = (row["detected_true_regressions"], row["allocated_requests"], row["reference_discordant_alarms"])
            dominating, ties, equal_more_costly, cheaper_less_effective = [], [], [], []
            for other, other_row in methods.items():
                if other == method:
                    continue
                candidate = (other_row["detected_true_regressions"], other_row["allocated_requests"], other_row["reference_discordant_alarms"])
                if candidate == objectives:
                    ties.append(other)
                if candidate[0] >= objectives[0] and candidate[1] <= objectives[1] and candidate[2] <= objectives[2] and candidate != objectives:
                    dominating.append(other)
                if objectives[0] == candidate[0] and objectives[1] > candidate[1]:
                    equal_more_costly.append(other)
                if objectives[1] < candidate[1] and objectives[0] < candidate[0]:
                    cheaper_less_effective.append(other)
            output.append({**dict(key), "method": method, "detected_true_regressions": objectives[0],
                "allocated_requests": objectives[1], "reference_discordant_alarms": objectives[2],
                "nondominated": not dominating, "strictly_dominated": bool(dominating),
                "dominating_methods": sorted(dominating), "identical_objective_methods": sorted(ties),
                "detection_equivalent_more_expensive": bool(equal_more_costly),
                "less_expensive_less_effective": bool(cheaper_less_effective),
                "detection_equivalent_more_expensive_than": sorted(equal_more_costly),
                "less_expensive_less_effective_than": sorted(cheaper_less_effective),
                "matched_methods": len(methods)})
    return output


def overlap_rows(rows, pooled_passes=False):
    output = []
    drop = ("native_pass",) if pooled_passes else ()
    for key, methods in _matched(rows, drop).items():
        needed = {"cost_only", "impact_only", "history_only", "always_combined"}
        if not needed <= set(methods):
            raise ValueError("Overlap analysis needs all four fixed arms")
        c, i, h, ih = (set(methods[m]["detected_opportunity_ids"]) for m in
                       ("cost_only", "impact_only", "history_only", "always_combined"))
        reference = set(methods["cost_only"]["reference_opportunity_ids"])
        if any(set(row["reference_opportunity_ids"]) != reference for row in methods.values()):
            raise ValueError("Matched methods disagree on reference opportunities")
        parts = {"C": c, "I": i, "H": h, "IH": ih, "redundant_I_H": i & h,
                 "I_exclusive_over_H": i-h, "H_exclusive_over_I": h-i,
                 "joint_preserved_I_exclusive": (i-h) & ih, "joint_preserved_H_exclusive": (h-i) & ih,
                 "joint_lost_from_union": (i|h)-ih, "joint_novel_over_union": ih-(i|h),
                 "joint_added_over_C": ih-c, "joint_lost_from_C": c-ih}
        row = {**dict(key), "reference_opportunity_count": len(reference),
               "all_four_floor": not bool(c|i|h|ih), "all_four_ceiling": all(x == reference for x in (c,i,h,ih)),
               "interpretation": "Observed complete-policy opportunity-set contrasts; histories may differ; no causal attribution to combination"}
        for name, values in parts.items():
            row[name+"_count"] = len(values)
            row[name+"_opportunity_ids"] = sorted(values)
        for name, values in (("C",c),("I",i),("H",h),("IH",ih)):
            row[name+"_floor"] = not values
            row[name+"_ceiling"] = values == reference
        output.append(row)
    return output


def analytic_checker_rows(probabilities=(0.0, .05, .10, .15, .20, .25, .40)):
    rows = []
    for p in probabilities:
        for state, probability in (("PP",p*(1-p)),("PF",(1-p)**2),("FP",p*p),("FF",p*(1-p))):
            rows.append({"endpoint_error_probability": p, "reference_state": state,
                "theoretical_operational_alarm_probability": probability,
                "alarm_is_true_regression_recognition": state == "PF",
                "alarm_is_false_alarm": state != "PF",
                "assumption": "Independent symmetric endpoint flips, both endpoints observed; theoretical expectation, not empirical mask accuracy"})
    return rows


def _survival(rows, group_keys, time_field, censored_field):
    """Request-scale product-limit estimates; ties process events before censoring."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row.get(k) for k in group_keys)].append(row)
    result = []
    for key, items in sorted(grouped.items(), key=lambda kv: str(kv[0])):
        at_risk, survival = len(items), 1.0
        times = sorted({r[time_field] for r in items})
        for time in times:
            events = sum(r[time_field] == time and not r[censored_field] for r in items)
            censored = sum(r[time_field] == time and r[censored_field] for r in items)
            survival *= 1-events/at_risk
            result.append({**dict(zip(group_keys,key)), "request_units": time, "at_risk": at_risk,
                "true_alarm_events": events, "right_censored": censored,
                "survival_without_true_alarm": survival,
                "finite_replay_scope": "Descriptive request-scale censoring; no independent-defect or online-time inference"})
            at_risk -= events+censored
    return result


def _write_csv(path, rows):
    rows = list(rows)
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, sort_keys=True, separators=(",", ":")) if isinstance(v, (dict,list,tuple,set)) else v for k,v in row.items()})


def _sum_simple(rows, keys, fields):
    groups = defaultdict(Counter)
    for row in rows:
        groups[tuple(row.get(k) for k in keys)].update({f: int(row.get(f, 0)) for f in fields})
    return [{**dict(zip(keys,key)),**dict(value)} for key,value in sorted(groups.items(), key=lambda kv: str(kv[0]))]


def crosscheck_saved_cell_table(path, cells):
    """Check independently saved v9 aggregate CSV counts against new grouping."""
    keys = ("analysis_frame","horizon","setting_id","sequence_order","impact_level","checker_level","request_budget","method")
    indexed = {tuple(str(row[key]) for key in keys): row for row in cells}
    checks = []
    with Path(path).open(encoding="utf-8",newline="") as handle:
        saved = list(csv.DictReader(handle))
    if len(indexed) != len(saved):
        raise ValueError("Saved/new complete-arm table cell counts differ")
    for row in saved:
        key = tuple(row[k] for k in keys)
        candidate = indexed[key]
        metrics = sorted(set(COUNT_FIELDS).intersection(row))
        for metric in metrics:
            if int(row[metric]) != candidate[metric]:
                raise ValueError(f"Saved aggregate table mismatch in {key}: {metric}")
        checks.append({**{k:candidate[k] for k in keys},"saved_additive_metrics_checked":len(metrics),"saved_aggregate_table_matches":True})
    return checks


def native_confirmation_rows(live):
    result = []
    for cell in live["cells"]:
        outcomes = cell["outcomes"]
        detected = bool(cell["observed_contract_regression_pairs"])
        records = cell.get("records", [])
        result.append({"setting_id": cell["setting_id"], "case_id": cell["case_id"], "method": cell["method"],
            "source": "original_saved_fresh_native_confirmation_cell; no new execution",
            "profile_requests": cell["actual_profile_native_requests"], "selected_requests": cell["actual_selected_native_requests"],
            "allocated_requests": cell["actual_total_native_requests"],
            "revealing_selected_task_pairs": cell["observed_contract_regression_pairs"],
            "historical_cases_introduced": 1, "historical_cases_detected": int(detected),
            "introduced_historical_case_detection_fraction": int(detected),
            "introduced_case_detection_fraction_scope": "Known introduced case, not a fresh full-catalog revealing-task recall estimate",
            "selected_task_ids": cell["selected_task_ids"],
            "complete_catalog_observed_in_this_cell": len(outcomes) == 8,
            "task_recall": (1.0 if detected else None) if len(outcomes) == 8 else None,
            "task_recall_denominator_borrowed": False,
            "recorded_native_seconds": sum(r["elapsed_seconds"] for r in records),
            "requests_per_true_detection": ratio(cell["actual_total_native_requests"],cell["observed_contract_regression_pairs"]),
            "requests_per_detected_introduced_historical_case": ratio(cell["actual_total_native_requests"],int(detected))})
    return result


def analyze_original(workspace, outdir):
    """Analyze all 2,016 saved original trajectories, writing only to outdir.

    The orchestrator must freeze the analysis design and input hashes before
    calling. This function never invokes run_factorial/run_trajectory.
    """
    workspace, outdir = Path(workspace).resolve(), Path(outdir).resolve()
    source = workspace / SOURCE_RUN
    if source == outdir or source in outdir.parents:
        raise ValueError("Analysis output must be outside the immutable original run")
    outdir.mkdir(parents=True, exist_ok=True)
    bank_data = json.loads((source/"NATIVE_BANK.json").read_text(encoding="utf-8"))
    bank = _RawBank(bank_data)
    protocol = json.loads((source/"PROTOCOL.json").read_text(encoding="utf-8"))
    paths = sorted((source/"evaluation/trajectories").glob("*.json"))
    if len(paths) != 2016:
        raise ValueError(f"Expected 2016 saved trajectories, got {len(paths)}")
    bundles = [_analyze_trajectory(bank,json.loads(path.read_text(encoding="utf-8")),True) for path in paths]
    summaries = [b["summary"] for b in bundles]
    frame_counts = Counter(r["analysis_frame"] for r in summaries)
    if frame_counts != {"primary":672,"secondary_amortization":1344}:
        raise ValueError(f"Unexpected analysis frames: {frame_counts}")
    # Independently reconstruct the saved evaluator's additive counts.
    crosschecks = []
    for path,bundle in zip(paths,bundles):
        tr = json.loads(path.read_text(encoding="utf-8"))
        row = bundle["summary"]
        for metric,value in tr["metrics"]["totals"].items():
            if metric in row and row[metric] != value:
                raise ValueError(f"Saved metric mismatch: {path.name}/{metric}: {row[metric]} != {value}")
        crosschecks.append({"trajectory_id":row["trajectory_id"],"saved_metric_counts_match":True})
    keys = ("analysis_frame","horizon","setting_id","sequence_order","impact_level","checker_level","request_budget","method")
    cells = _aggregate(summaries,keys)
    if any(set(methods) != set(METHODS) for methods in _matched(summaries).values()):
        raise ValueError("A saved matched-pass stratum is missing a registered method")
    if any(cell["native_passes"] != [0,1,2] for cell in cells):
        raise ValueError("A saved method/condition cell omits a retained native pass")
    aggregate_crosschecks = crosscheck_saved_cell_table(source/"evaluation/MATCHED_CELLS.csv",cells)
    appkeys = ("analysis_frame","horizon","setting_id","method")
    application = _aggregate(summaries,appkeys)
    cases = [row for b in bundles for row in b["cases"]]
    casekeys = ("analysis_frame","horizon","setting_id","case_id","method")
    case_summary = _aggregate(cases,casekeys)
    pareto = pareto_rows(summaries)
    pareto_pooled = pareto_rows(cells)
    pareto_summary = []
    for unit,records in (("matched_native_pass",pareto),("stratum_pooled_three_passes",pareto_pooled)):
        for frequency_keys in (("analysis_frame","horizon","setting_id","method"),("analysis_frame","horizon","method")):
            for row in _sum_simple(records,frequency_keys,("nondominated","strictly_dominated","detection_equivalent_more_expensive","less_expensive_less_effective")):
                row["comparison_unit"] = unit
                row["setting_scope"] = row.get("setting_id","both_applications")
                pareto_summary.append(row)
    for row in pareto_summary:
        row["shared_matched_strata"] = row["nondominated"] + row["strictly_dominated"]
        row["nondominated_fraction"] = ratio(row["nondominated"],row["shared_matched_strata"])
        row["strictly_dominated_fraction"] = ratio(row["strictly_dominated"],row["shared_matched_strata"])
        row["detection_equivalent_more_expensive_fraction"] = ratio(row["detection_equivalent_more_expensive"],row["shared_matched_strata"])
        row["less_expensive_less_effective_fraction"] = ratio(row["less_expensive_less_effective"],row["shared_matched_strata"])
    overlap = overlap_rows(summaries)
    pooled_overlaps = overlap_rows(cells,pooled_passes=True)
    episodes = [row for b in bundles for row in b["episodes"]]
    episode_latencies = [row for b in bundles for row in b["episode_latencies"]]
    state_rows = _sum_simple([row for b in bundles for row in b["state_rows"]],
        ("analysis_frame","horizon","setting_id","method","checker_level","reference_state"),
        ("selected_pairs","alarms","true_alarms","discordant_alarms"))
    for row in state_rows:
        row["observed_alarm_rate_in_reference_state"] = ratio(row["alarms"],row["selected_pairs"])
    live = native_confirmation_rows(json.loads((source/"LIVE_POLICY_CONFIRMATION.json").read_text(encoding="utf-8")))
    tables = {
        "A01_A06_TRAJECTORY_METRICS.csv":summaries,
        "A01_A06_COMPLETE_ARM_CELLS.csv":cells,
        "A07_OPPORTUNITY_OVERLAPS_MATCHED_PASS.csv":overlap,
        "A07_OPPORTUNITY_OVERLAPS_POOLED_PASSES.csv":pooled_overlaps,
        "A08_PARETO_MATCHED_PASS.csv":pareto,
        "A08_PARETO_POOLED_PASSES.csv":pareto_pooled,
        "A08_PARETO_FREQUENCIES.csv":pareto_summary,
        "A09_PER_APPLICATION.csv":application,
        "A09_PER_UPSTREAM_CASE.csv":case_summary,
        "A09_CASE_TRAJECTORIES.csv":cases,
        "A10_EPISODE_REALIZATION.csv":episodes,
        "A11_SELECTED_HISTORY_EVENTS.csv":[row for b in bundles for row in b["events"]],
        "A11_DOWNSTREAM_HISTORY_RANK_ASSOCIATIONS.csv":[row for b in bundles for row in b["histories"]],
        "A12_CG1_GATE_EVENTS.csv":[row for b in bundles for row in b["gates"]],
        "A13_THEORETICAL_CHECKER_PROPAGATION.csv":analytic_checker_rows(),
        "A13_OBSERVED_ALARMS_BY_REFERENCE_STATE.csv":state_rows,
        "A14_EPISODE_REQUEST_LATENCY.csv":episode_latencies,
        "A14_REQUEST_SCALE_SURVIVAL.csv":_survival(summaries,appkeys,"request_latency_observed_or_censor","detection_latency_censored"),
        "A14_EPISODE_REQUEST_SCALE_SURVIVAL.csv":_survival(episode_latencies,appkeys,"requests_to_first_true_alarm_or_censor","censored"),
        "ORIGINAL_FOUR_FRESH_NATIVE_CELLS.csv":live,
        "SAVED_METRIC_CROSSCHECK.csv":crosschecks,
        "SAVED_COMPLETE_ARM_TABLE_CROSSCHECK.csv":aggregate_crosschecks,
    }
    for name,rows in tables.items():
        _write_csv(outdir/name,rows)
    primary = [r for r in summaries if r["analysis_frame"] == "primary"]
    findings = {
        "schema_version":"v10-original-saved-record-findings-1",
        "source_run":str(SOURCE_RUN).replace("\\","/"),
        "analysis_kind":"Post hoc analysis of original saved records only",
        "no_original_experiment_rerun":True,"new_native_requests":0,"new_model_calls":0,
        "trajectories":dict(frame_counts),"independent_historical_cases":len({c for s in bank.settings.values() for c in s["case_ids"].values()}),
        "original_replay_seed":protocol["replay"]["seed"],
        "saved_trajectory_metric_crosschecks_passed":len(crosschecks),
        "saved_complete_arm_table_cells_crosschecked":len(aggregate_crosschecks),
        "primary_complete_arm_cells":sum(c["analysis_frame"]=="primary" for c in cells),
        "secondary_complete_arm_cells":sum(c["analysis_frame"]!="primary" for c in cells),
        "primary_matched_pass_strata":len(primary)//len(METHODS),
        "secondary_matched_pass_strata":(len(summaries)-len(primary))//len(METHODS),
        "primary_method_summaries":_aggregate(primary,("analysis_frame","horizon","method")),
        "native_confirmation":live,
        "zero_denominator_convention":"undefined = JSON null / blank CSV",
        "denominator_dictionary":{name:{"numerator":n,"denominator":d} for name,(n,d) in RATE_DEFINITIONS.items()},
        "limitations":[
            "Four historical defects and eight fixed tasks per application; no new fault or application coverage.",
            "Primary 672 and secondary 1344 trajectories retained separately, with secondary horizons/order preserved.",
            "Replay allocations and endpoint/edge opportunities repeat the same finite records and are not independent physical observations.",
            "Unique defect denominators contain only reference-revealing fault introductions, never repairs.",
            "Original history associations and fixed-current-feature rank diagnostics are not causal estimates of sequential feedback contamination.",
            "Pareto counts use exact matched native-pass strata and include objective ties as nondominated when appropriate.",
            "Requests to first alarm include acquisition; nondetection is right-censored at consumed requests, including zero selected work.",
            "Recorded native duration prefix is a sequential cost proxy; no online detection wall time is measured or inferred.",
            "Per-case costs are undefined because acquisition is shared; total trajectory cost is not arbitrarily distributed among cases.",
            "Four fresh cells are the original native observations; no task-level recall denominator is borrowed from a different cell.",
        ],
        "outputs":{name:{"rows":len(rows),"sha256":hashlib.sha256((outdir/name).read_bytes()).hexdigest()} for name,rows in tables.items()},
    }
    # Keep high-cardinality opportunity lists in CSVs, not the concise findings.
    for row in findings["primary_method_summaries"]:
        for field in SET_FIELDS:
            row.pop(field,None)
    (outdir/"FINDINGS.json").write_text(json.dumps(findings,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument("--outdir",type=Path,required=True)
    args = parser.parse_args()
    result = analyze_original(args.workspace,args.outdir)
    print(json.dumps({"trajectories":result["trajectories"],"outputs":len(result["outputs"]),"new_native_requests":0}))


if __name__ == "__main__":
    main()
