"""Post hoc OFFLINE diagnostics on the frozen v9 observation bank.

No application, model, network, shell, or native dispatch is implemented here.
Repeated requests below are allocated recorded observations, not fresh requests.
The chooser receives public change tokens, paid old profiles, and earlier own
selected feedback only. Reference truth is accessed after selection/evaluation.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
import importlib.util
import itertools
import json
import math
from pathlib import Path
import statistics

WORKSPACE = Path(__file__).resolve().parents[2]
V9_PATH = WORKSPACE / "experiment/transfer_v9/design/replay.py"
_spec = importlib.util.spec_from_file_location("revision_v10_frozen_v9", V9_PATH)
v9 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v9)
BankIndex = v9.BankIndex
ReplayProtocolError = v9.ReplayProtocolError
digest = v9.digest
file_digest = v9.file_digest
ORIGINAL_METHODS = tuple(v9.METHODS)
HISTORY_METHODS = ("profile_free_history", "recent_failure_first",
                   "local_compatible_history", "recency_weighted_history")
METHODS = ORIGINAL_METHODS + HISTORY_METHODS + ("CG1_local",)
PROFILE_METHODS = set(v9.PROFILE_METHODS) | {"CG1_local"}
IMPACT_METHODS = set(v9.IMPACT_METHODS) | {"CG1_local"}
MASK_SEEDS = tuple(2026110109 + i for i in range(20))
RANKING_SEEDS = (2026110109,) + tuple(2026111109 + i for i in range(19))
JUDGMENT_PROBABILITIES = (0.0, .05, .10, .15, .25, .40)
OMISSION_PROBABILITIES = (0.0, .10, .25, .40)
RECORDED_COMPONENTS = ("profile_native_seconds", "selected_native_seconds",
                       "feature_seconds", "checker_seconds", "common_setup_seconds")
CPU_FIELDS = {"decision_cpu_seconds", "operational_mask_cpu_seconds",
              "total_allocated_native_wall_plus_controller_cpu_proxy_seconds"}


def load_inputs(workspace=None):
    root = Path(workspace) if workspace else WORKSPACE
    run = root / "experiment/runs/transfer_v9_20261101"
    guidance = v9.load_guidance(root / "experiment/validation_v7/guidance/policy.py")
    raw = json.loads((run / "NATIVE_BANK.json").read_text(encoding="utf-8-sig"))
    protocol = json.loads((run / "PROTOCOL.json").read_text(encoding="utf-8-sig"))
    return BankIndex(raw, guidance), protocol, guidance


def safe_ratio(numerator, denominator):
    """Undefined denominators remain JSON null, including zero detections."""
    return numerator / denominator if denominator else None


@lru_cache(maxsize=500_000)
def _fraction(seed, kind, *identity):
    # Exact original potential-mask anchor; no method/budget/truth/channel key.
    return v9.hash_fraction(seed, kind, *identity)


def endpoint_mask(seed, setting_id, sequence_order, native_pass, episode_index,
                  task, endpoint, probability):
    return _fraction(seed, "operational_flip", setting_id, sequence_order,
                     native_pass, episode_index, task, endpoint) < probability


def _validate_probability(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ReplayProtocolError(name + " must be finite in [0,1]")


def _profile(bank, guidance, setting_id, state, intensity):
    # Only the first m records cross the boundary, for both costs AND traces.
    public = {task: rows[:intensity] for task, rows in
              bank.profile_observations(setting_id, state).items()}
    samples = {task: [r["elapsed_seconds"] for r in rows] for task, rows in public.items()}
    costs = (guidance.paired_cost_profile(samples) if intensity == 3 else
             {task: 2.0 * statistics.median(values) for task, values in samples.items()})
    return public, costs


def _impact(guidance, setting, state, public, changed, probability, seed, feature_id, idx):
    admitted, observed, retained = [], 0, 0
    for task in setting["task_ids"]:
        edges = set().union(*(set(r["observed_dependency_tokens"]) for r in public[task]))
        observed += len(edges)
        edges = {edge for edge in edges if _fraction(seed, "edge_omission",
                 setting["setting_id"], setting["states"][state]["state_digest"], task, edge) >= probability}
        retained += len(edges)
        if set(changed).intersection(edges):
            admitted.append(task)
    evidence = {"source": "paid_old_native_contexts", "feature_block_id": feature_id,
        "episode_index": idx, "predecision": True, "current_or_future_outcomes_used": False,
        "provenance_verified": True, "task_ids": list(setting["task_ids"]),
        "admitted_task_ids": admitted, "changed_tokens": list(changed),
        "evidence_receipt_sha256": digest({"public_profile": public,
            "omission_probability": probability, "seed": seed})}
    _, reason = guidance.checked_impact(evidence, setting["task_ids"], changed, feature_id, idx)
    return evidence, {"observed_edges": observed, "retained_edges": retained,
                      "omitted_edges": observed - retained, "admission_reason": reason}


def _reuse_allowed(policy, seed, sid, state_digest, episode_index):
    if policy == "always":
        return True
    if policy == "none":
        return False
    # Target half of eligible reuse EVENTS; states and outputs remain identical.
    return _fraction(seed, "partial_profile_reuse", sid, state_digest, episode_index) < .5


def _future_acquisitions(setting, episodes, next_offset, profiles, intensity, policy, seed):
    available = set(profiles)
    count = 0
    for row in episodes[next_offset:]:
        state = setting["states"][row["old_state"]]["state_digest"]
        key = digest([state, setting["task_ids"]])
        if key not in available or not _reuse_allowed(policy, seed, setting["setting_id"], state, row["episode_index"]):
            count += intensity * len(setting["task_ids"])
            available.add(key)
    return count


def choose_policy(guidance, *, method, task_ids, pair_costs, impact, history,
                  trajectory_id, feature_block_id, episode_index, changed_tokens,
                  pair_limit, ranking_seed, setting_id, sequence_order, native_pass,
                  recency_decay):
    """Sealed pure chooser: no bank, reference outcomes, or new endpoint data."""
    if method not in METHODS:
        raise ReplayProtocolError("Unknown method")
    positive = guidance.checked_history(history, task_ids, trajectory_id, episode_index)
    if pair_limit < 1:
        return {"chosen_arm": None, "nominal_ordered_task_ids": [],
            "nominal_prefix_task_ids": [], "reasons": ["no_affordable_pair_after_required_acquisition"],
            "uses_reference_or_current_new_outcomes": False}
    if method == "CG1_local":
        compatible = [event for event in history if set(event["changed_tokens"]).intersection(changed_tokens)]
        result = guidance.choose(task_ids, pair_costs, impact, compatible,
            trajectory_id=trajectory_id, feature_block_id=feature_block_id,
            episode_index=episode_index, changed_tokens=changed_tokens, pair_limit=pair_limit)
        result.update({"exploratory_local_history_filter": True,
            "all_positive_history_count": len(positive),
            "local_positive_history_count": sum(bool(set(e["changed_tokens"]).intersection(changed_tokens)) for e in positive),
            "filtered_incompatible_positive_history_count": sum(not bool(set(e["changed_tokens"]).intersection(changed_tokens)) for e in positive)})
        return result
    if method not in HISTORY_METHODS:
        return v9.select_policy(guidance, method=method, task_ids=task_ids, pair_costs=pair_costs,
            impact=impact, history=history, trajectory_id=trajectory_id,
            feature_block_id=feature_block_id, episode_index=episode_index,
            changed_tokens=changed_tokens, pair_limit=pair_limit, seed=ranking_seed,
            setting_id=setting_id, sequence_order=sequence_order, native_pass=native_pass)
    usable = positive
    if method == "local_compatible_history":
        usable = [e for e in positive if set(e["changed_tokens"]).intersection(changed_tokens)]
    scores = Counter()
    for event in usable:
        task = event["task_id"]
        if method == "recent_failure_first":
            scores[task] = max(scores[task], event["episode_index"])
        elif method == "recency_weighted_history":
            scores[task] += math.exp(-recency_decay * (episode_index - event["episode_index"]))
        else:
            scores[task] += 1
    catalog_order = {task: i for i, task in enumerate(task_ids)}
    ordered = sorted(task_ids, key=lambda task: (-scores[task], catalog_order[task]))
    return {"chosen_arm": None, "nominal_ordered_task_ids": ordered,
        "nominal_prefix_task_ids": ordered[:pair_limit], "history_scores": dict(scores),
        "positive_history_events_used": len(usable), "catalog_order_tie_breaking": True,
        "no_latency_profile_or_cost_estimates": True, "reasons": [method],
        "uses_reference_or_current_new_outcomes": False}


def _duration(costs):
    return sum(costs[key] for key in RECORDED_COMPONENTS)


def _cache_key(setting, state, task, native_pass):
    return (setting["setting_id"], setting["states"][state]["state_digest"], task,
            native_pass, "contract_exact_judgment")


def _cache_matches(cached, old):
    # Called only after rank closure. Raw response and exact contract judgment
    # identities must BOTH agree; receipt reuse alone does not prove validity.
    return bool(cached and cached["record"]["raw_sha256"] == old["raw_sha256"]
                and cached["record"]["contract_pass"] == old["contract_pass"])


def run_trajectory(bank, protocol, guidance, *, setting_id, sequence_order,
                   native_pass, request_budget, method, impact_level="observed_native_edges",
                   checker_level="contract_exact", horizon=16, analysis_frame="posthoc_revision_v10",
                   recognition_mode=None, history_mode=None, judgment_probability=None,
                   omission_probability=None, mask_seed=None, ranking_seed=None,
                   profile_intensity=3, reuse_policy="always", reuse_seed=None,
                   allocation_policy="uniform", cache_old_endpoints=False,
                   budget_kind="requests", duration_budget=None, recency_decay=.5):
    """Run one finite policy regime using saved observations only.

    Duration feasibility is an explicitly idealized offline accountant: ranking
    closes first; only its next chosen pair's recorded duration is then inspected.
    An unaffordable pair stops that episode, exposes no truth to the chooser, and
    contributes no history. It is not an online timeout/throughput experiment.
    """
    setting = bank.settings[setting_id]
    task_ids = setting["task_ids"]
    if method not in METHODS or native_pass not in range(3) or type(native_pass) is not int:
        raise ReplayProtocolError("Unknown method or recorded pass")
    if type(profile_intensity) is not int or profile_intensity not in (0, 1, 2, 3):
        raise ReplayProtocolError("Only m=0/1/2/3 retained observations exist")
    if method in PROFILE_METHODS and profile_intensity == 0:
        raise ReplayProtocolError("m=0 is supported only for profile-free methods")
    if reuse_policy not in ("always", "none", "partial") or allocation_policy not in ("uniform", "reserve_acquisition"):
        raise ReplayProtocolError("Unknown reuse or allocation intervention")
    if checker_level not in ("contract_exact", "seeded_symmetric_flip_p25", "separated_channels"):
        raise ReplayProtocolError("Unknown checker level")
    recognition_mode = recognition_mode or ("exact" if checker_level == "contract_exact" else "perturbed")
    history_mode = history_mode or recognition_mode
    if recognition_mode not in ("exact", "perturbed") or history_mode not in ("exact", "perturbed"):
        raise ReplayProtocolError("Channels must be exact or perturbed")
    probability = protocol["replay"]["operational_error_probability"] if judgment_probability is None else judgment_probability
    if omission_probability is None:
        if impact_level not in ("observed_native_edges", "seeded_edge_omission"):
            raise ReplayProtocolError("Unknown impact level")
        omission_probability = protocol["replay"]["impact_omission_probability"] if impact_level == "seeded_edge_omission" else 0.0
    for val, label in ((probability, "judgment probability"), (omission_probability, "omission probability")):
        _validate_probability(val, label)
    if type(recency_decay) not in (int, float) or not math.isfinite(recency_decay) or recency_decay <= 0:
        raise ReplayProtocolError("Recency decay must be finite and positive")
    if budget_kind not in ("requests", "recorded_duration"):
        raise ReplayProtocolError("Unknown budget kind")
    if request_budget is not None and (type(request_budget) is not int or request_budget < 0):
        raise ReplayProtocolError("Request budget must be nonnegative integer or null")
    if budget_kind == "requests" and request_budget is None:
        raise ReplayProtocolError("Request-count replay requires a request budget")
    if budget_kind == "recorded_duration":
        if (type(duration_budget) not in (int, float) or not math.isfinite(duration_budget)
                or duration_budget < setting.get("common_setup_seconds", 0.0)):
            raise ReplayProtocolError("Duration budget must cover the recorded common setup")
        if allocation_policy != "uniform":
            raise ReplayProtocolError("Duration sensitivity supports uniform allocation only")
    elif duration_budget is not None:
        raise ReplayProtocolError("Duration budget is valid only in recorded-duration sensitivity")
    if cache_old_endpoints and (recognition_mode != "exact" or history_mode != "exact"):
        raise ReplayProtocolError("Cached sensitivity requires identical exact judgments in both channels")
    mask_seed = protocol["replay"]["seed"] if mask_seed is None else mask_seed
    ranking_seed = protocol["replay"]["seed"] if ranking_seed is None else ranking_seed
    reuse_seed = protocol["replay"]["seed"] if reuse_seed is None else reuse_seed
    if any(type(s) is not int for s in (mask_seed, ranking_seed, reuse_seed)):
        raise ReplayProtocolError("Seeds must be integers")
    identity = {"setting_id": setting_id, "sequence_order": sequence_order,
        "native_pass": native_pass, "impact_level": impact_level, "checker_level": checker_level,
        "request_budget": request_budget, "method": method, "horizon": horizon,
        "analysis_frame": analysis_frame, "recognition_mode": recognition_mode,
        "history_mode": history_mode, "judgment_probability": probability,
        "omission_probability": omission_probability, "mask_seed": mask_seed,
        "ranking_seed": ranking_seed, "profile_intensity": profile_intensity,
        "reuse_policy": reuse_policy, "reuse_seed": reuse_seed,
        "allocation_policy": allocation_policy, "cache_old_endpoints": cache_old_endpoints,
        "budget_kind": budget_kind, "duration_budget": duration_budget,
        "recency_decay": recency_decay}
    trajectory_id = digest(identity)
    history, profiles, rows, endpoint_cache = [], {}, [], {}
    costs = {"profile_requests": 0, "selected_requests": 0,
        "profile_native_seconds": 0.0, "selected_native_seconds": 0.0,
        "feature_seconds": 0.0, "checker_seconds": 0.0,
        "decision_cpu_seconds": 0.0, "operational_mask_cpu_seconds": 0.0,
        "common_setup_seconds": setting.get("common_setup_seconds", 0.0)}
    episodes = v9.sequence_episodes(sequence_order, horizon)
    for offset, episode in enumerate(episodes):
        idx, old_state, new_state = episode["episode_index"], episode["old_state"], episode["new_state"]
        case_key = episode["case_key"]
        remaining = (request_budget - costs["profile_requests"] - costs["selected_requests"]
                     if request_budget is not None else 10 ** 15)
        changed = guidance.tokens(setting["states"][case_key]["changed_tokens"])
        state_digest = setting["states"][old_state]["state_digest"]
        profile_key = digest([state_digest, task_ids])
        profile_exists = profile_key in profiles
        reuse_eligible = profile_exists and _reuse_allowed(reuse_policy, reuse_seed, setting_id, state_digest, idx)
        acquisition, acquisition_denied = None, False
        if method in PROFILE_METHODS and not reuse_eligible:
            needed = profile_intensity * len(task_ids)
            if remaining < needed:
                acquisition_denied = True
            else:
                public, pair_costs = _profile(bank, guidance, setting_id, old_state, profile_intensity)
                native_seconds = sum(r["elapsed_seconds"] for rr in public.values() for r in rr)
                feature_seconds = (sum(r["feature_seconds"] for rr in public.values() for r in rr)
                                   if method in IMPACT_METHODS else 0.0)
                if budget_kind == "recorded_duration" and _duration(costs) + native_seconds + feature_seconds > duration_budget + 1e-12:
                    acquisition_denied = True
                else:
                    profiles[profile_key] = {"public": public, "pair_costs": pair_costs}
                    costs["profile_requests"] += needed
                    costs["profile_native_seconds"] += native_seconds
                    costs["feature_seconds"] += feature_seconds
                    remaining -= needed
                    acquisition = {"profile_key": profile_key, "old_state": old_state,
                        "requests": needed, "native_seconds": native_seconds,
                        "feature_seconds": feature_seconds, "profile_intensity": profile_intensity,
                        "record_ids": [r["record_id"] for rr in public.values() for r in rr],
                        "same_recorded_states_counterfactual": True}
        reserve = (_future_acquisitions(setting, episodes, offset + 1, profiles, profile_intensity,
                                       reuse_policy, reuse_seed)
                   if method in PROFILE_METHODS and allocation_policy == "reserve_acquisition" else 0)
        spendable = max(0, remaining - reserve)
        episodes_left = horizon - offset
        request_allowance = spendable // episodes_left
        if budget_kind == "recorded_duration":
            pair_limit = len(task_ids) if request_budget is None else min(len(task_ids), request_allowance // (1 if cache_old_endpoints else 2))
            duration_allowance = max(0.0, duration_budget - _duration(costs)) / episodes_left
        else:
            pair_limit = min(len(task_ids), request_allowance // (1 if cache_old_endpoints else 2))
            duration_allowance = None
        if acquisition_denied:
            pair_limit = 0
        feature_id = digest([trajectory_id, idx, profile_key])
        pair_costs, impact = {}, None
        impact_stats = {"observed_edges": 0, "retained_edges": 0, "omitted_edges": 0}
        if method in PROFILE_METHODS and not acquisition_denied:
            pair_costs = profiles[profile_key]["pair_costs"]
            if method in IMPACT_METHODS:
                impact, impact_stats = _impact(guidance, setting, old_state,
                    profiles[profile_key]["public"], changed, omission_probability, mask_seed, feature_id, idx)
        positive = guidance.checked_history(history, task_ids, trajectory_id, idx)
        inputs = {"method": method, "task_ids": task_ids, "pair_costs": pair_costs,
            "impact": impact, "history": history, "trajectory_id": trajectory_id,
            "feature_block_id": feature_id, "episode_index": idx, "changed_tokens": changed,
            "pair_limit": pair_limit, "ranking_seed": ranking_seed, "setting_id": setting_id,
            "sequence_order": sequence_order, "native_pass": native_pass, "recency_decay": recency_decay}
        decision = choose_policy(guidance, **inputs)
        predecision = {"input_sha256": digest(inputs), "feature_block_id": feature_id,
            "pair_limit": pair_limit, "remaining_requests_after_acquisition": None if request_budget is None else remaining,
            "reserved_future_acquisition_requests": reserve, "episode_request_allowance": None if request_budget is None else request_allowance,
            "episode_recorded_duration_allowance": duration_allowance,
            "history_event_count": len(history), "positive_history_count": len(positive),
            "pair_costs": pair_costs, "impact": impact, "public_changed_tokens": changed,
            "decision": decision, "uses_current_or_future_reference": False,
            "profile_reused": bool(method in PROFILE_METHODS and reuse_eligible),
            "profile_reuse_eligible": bool(method in PROFILE_METHODS and profile_exists)}
        # Close the ranking and its digest before looking up ANY selected truth.
        candidates = list(decision["nominal_prefix_task_ids"])
        pair_rows, scheduler_denials = [], []
        episode_requests, episode_duration = 0, 0.0
        for task in candidates:
            case_id = setting["case_ids"][case_key]
            old = bank.record(setting_id, case_id, old_state, task, native_pass)
            new = bank.record(setting_id, case_id, new_state, task, native_pass)
            key_old = _cache_key(setting, old_state, task, native_pass)
            cached = endpoint_cache.get(key_old) if cache_old_endpoints else None
            valid_cache = _cache_matches(cached, old)
            request_units = 1 if valid_cache else 2
            native_seconds = new["elapsed_seconds"] + (0.0 if valid_cache else old["elapsed_seconds"])
            checker_seconds = new["checker_seconds"] + (0.0 if valid_cache else old["checker_seconds"])
            actual_duration = native_seconds + checker_seconds
            denial = ("episode_request_allowance" if episode_requests + request_units > request_allowance else
                "recorded_duration_accountant" if duration_allowance is not None and episode_duration + actual_duration > duration_allowance + 1e-12 else None)
            if denial:
                scheduler_denials.append({"task_id": task, "reason": denial,
                    "rank_was_sealed_before_duration_lookup": True, "reference_truth_exposed_to_policy": False})
                break
            flip_old = endpoint_mask(mask_seed, setting_id, sequence_order, native_pass, idx, task, "old", probability)
            flip_new = endpoint_mask(mask_seed, setting_id, sequence_order, native_pass, idx, task, "new", probability)
            rec_old_flip, rec_new_flip = ((flip_old, flip_new) if recognition_mode == "perturbed" else (False, False))
            hist_old_flip, hist_new_flip = ((flip_old, flip_new) if history_mode == "perturbed" else (False, False))
            old_op, new_op = old["contract_pass"] != rec_old_flip, new["contract_pass"] != rec_new_flip
            old_hist, new_hist = old["contract_pass"] != hist_old_flip, new["contract_pass"] != hist_new_flip
            costs["selected_requests"] += request_units
            costs["selected_native_seconds"] += native_seconds
            costs["checker_seconds"] += checker_seconds
            episode_requests += request_units
            episode_duration += actual_duration
            receipt = {"source": "counterfactual_selected_native_record_pair", "trajectory_id": trajectory_id,
                "episode_index": idx, "task_id": task, "old_record_id": old["record_id"],
                "new_record_id": new["record_id"], "old_native_receipt_sha256": old["receipt_sha256"],
                "new_native_receipt_sha256": new["receipt_sha256"],
                "old_operational_pass": old_op, "new_operational_pass": new_op,
                "old_mask_flipped": rec_old_flip, "new_mask_flipped": rec_new_flip,
                "old_history_pass": old_hist, "new_history_pass": new_hist,
                "old_history_mask_flipped": hist_old_flip, "new_history_mask_flipped": hist_new_flip,
                "request_units": request_units, "old_endpoint_cached": valid_cache,
                "old_state_digest": state_digest,
                "new_state_digest": setting["states"][new_state]["state_digest"],
                "cache_source_episode": cached["episode_index"] if valid_cache else None,
                "cache_source_record_id": cached["record"]["record_id"] if valid_cache else None,
                "cache_judgment_identity": "contract_exact" if valid_cache else None,
                "same_raw_output_identity_verified": valid_cache}
            receipt_sha = digest(receipt)
            event = {"source": "own_observed_paired_execution", "trajectory_id": trajectory_id,
                "task_id": task, "episode_index": idx, "selected": True, "timely": True,
                "old_primary_pass": old_hist, "new_primary_pass": new_hist,
                "changed_tokens": changed, "receipt_sha256": receipt_sha}
            history.append(event)
            pair_rows.append({"receipt": receipt, "receipt_sha256": receipt_sha,
                "history_event": event, "request_units": request_units,
                "recorded_native_seconds": native_seconds, "recorded_checker_seconds": checker_seconds})
            if cache_old_endpoints:
                if not valid_cache:
                    endpoint_cache[key_old] = {"record": old, "episode_index": idx}
                endpoint_cache[_cache_key(setting, new_state, task, native_pass)] = {"record": new, "episode_index": idx}
        used = costs["profile_requests"] + costs["selected_requests"]
        if request_budget is not None and used > request_budget:
            raise ReplayProtocolError("Hard request budget exceeded")
        if budget_kind == "recorded_duration" and _duration(costs) > duration_budget + 1e-9:
            raise ReplayProtocolError("Hard recorded-duration budget exceeded")
        rows.append({**episode, "case_id": setting["case_ids"][case_key], "acquisition": acquisition,
            "acquisition_denied": acquisition_denied, "predecision": predecision,
            "impact_stats": impact_stats, "selected_pairs": pair_rows,
            "scheduler_denials": scheduler_denials, "cumulative_costs": dict(costs),
            "remaining_request_units": request_budget - used if request_budget is not None else None,
            "remaining_recorded_duration": duration_budget - _duration(costs) if duration_budget is not None else None})
    costs["total_allocated_wall_seconds"] = _duration(costs)
    costs["total_allocated_native_wall_plus_controller_cpu_proxy_seconds"] = _duration(costs)
    result = {"trajectory_id": trajectory_id, "identity": identity, "episodes": rows,
        "final_costs": costs, "no_live_native_dispatch": True, "posthoc_diagnostic": True,
        "no_independent_new_defects_or_native_evidence": True,
        "controller_cpu_measured": False,
        "duration_interpretation": "sum_of_saved_exclusive_components_not_actual_online_wall_time",
        "cache_assumption": ("same_state_task_pass_raw_output_and_exact_judgment_identity; empty_initial_cache; own_selected_endpoints_only" if cache_old_endpoints else None),
        "reuse_interpretation": "counterfactual_reacquisition_of_the_same_three_saved_states_not_genuinely_new_versions"}
    result["metrics"] = v9.evaluate_trajectory(bank, result)
    total = result["metrics"]["totals"]
    result["metrics"]["rates"] = {
        "task_recall": safe_ratio(total.get("detected_true_regressions", 0), total.get("reference_regression_opportunities", 0)),
        "selection_recall": safe_ratio(total.get("selected_true_regressions", 0), total.get("reference_regression_opportunities", 0)),
        "recognition_recall": safe_ratio(total.get("detected_true_regressions", 0), total.get("selected_true_regressions", 0)),
        "alarm_precision": safe_ratio(total.get("detected_true_regressions", 0), total.get("detected_true_regressions", 0) + total.get("reference_discordant_alarms", 0)),
        "requests_per_true_detection": safe_ratio(costs["profile_requests"] + costs["selected_requests"], total.get("detected_true_regressions", 0))}
    return result


def original_signature(trajectory):
    """Compare outcomes, selections, acquisitions, and costs; exclude CPU/IDs."""
    return {"costs": {k: v for k, v in trajectory["final_costs"].items() if k not in CPU_FIELDS},
        "totals": trajectory["metrics"]["totals"],
        "by_upstream_case": trajectory["metrics"]["by_upstream_case"],
        "episodes": [{"selected": [(p["receipt"]["task_id"], p["receipt"]["old_operational_pass"],
            p["receipt"]["new_operational_pass"], p["receipt"]["old_mask_flipped"],
            p["receipt"]["new_mask_flipped"]) for p in row["selected_pairs"]],
            "acquisition_ids": row["acquisition"]["record_ids"] if row["acquisition"] else None,
            "chosen_arm": row["predecision"]["decision"].get("chosen_arm"),
            "ordered": row["predecision"]["decision"]["nominal_ordered_task_ids"],
            "impact_stats": row["impact_stats"]} for row in trajectory["episodes"]]}


def verify_original_saved(bank, protocol, guidance, evaluation=None):
    """Recompute every saved v9 trajectory; raises on ANY non-CPU difference."""
    folder = Path(evaluation) if evaluation else WORKSPACE / "experiment/runs/transfer_v9_20261101/evaluation"
    paths = sorted((folder / "trajectories").glob("*.json"))
    if not paths:
        raise ReplayProtocolError("No original trajectories found for equivalence check")
    checked = Counter()
    for path in paths:
        saved = json.loads(path.read_text(encoding="utf-8-sig"))
        actual = run_trajectory(bank, protocol, guidance, **saved["identity"])
        if original_signature(saved) != original_signature(actual):
            raise ReplayProtocolError("Original v9 equivalence failed: " + path.name)
        checked[saved["identity"]["method"]] += 1
    if set(checked) != set(ORIGINAL_METHODS):
        raise ReplayProtocolError("Equivalence check did not cover all original seven methods")
    return {"status": "PASS", "trajectories_checked": len(paths), "by_method": dict(checked),
        "compared": "episode selections, operational outcomes and flips, acquisition IDs, chosen arms, impact statistics, reference metrics, all recorded non-CPU costs",
        "cpu_fields_excluded": sorted(CPU_FIELDS), "saved_results_modified": False}


def _anchor(setting_id, sequence_order, native_pass, budget, method):
    return {"setting_id": setting_id, "sequence_order": sequence_order, "native_pass": native_pass,
        "request_budget": budget, "method": method, "horizon": 16,
        "analysis_frame": "posthoc_revision_v10", "impact_level": "seeded_edge_omission",
        "checker_level": "separated_channels", "recognition_mode": "perturbed", "history_mode": "perturbed",
        "judgment_probability": .25, "omission_probability": .25,
        "mask_seed": MASK_SEEDS[0], "ranking_seed": RANKING_SEEDS[0],
        "profile_intensity": 0 if method in HISTORY_METHODS else 3}


def iter_extension_configs(bank, protocol=None):
    """Bounded one-factor/anchor grids. Duplicate configs may have multiple IDs.

    The root orchestrator should deduplicate canonical config digests, retain
    membership in every extension, aggregate online, and never save all traces.
    """
    contexts = list(itertools.product(sorted(bank.settings),
        ("recurrence_blocked", "mechanism_interleaved"), range(3), (128, 256)))
    def row(extension, config):
        return {"extension_id": extension, "config": config}
    for sid, order, p, budget in contexts:
        for method in ORIGINAL_METHODS:
            base = _anchor(sid, order, p, budget, method)
            for rec, hist in itertools.product(("exact", "perturbed"), repeat=2):
                yield row("R01", {**base, "recognition_mode": rec, "history_mode": hist})
            for probability in JUDGMENT_PROBABILITIES:
                yield row("R02", {**base, "judgment_probability": probability})
            for allocation in ("uniform", "reserve_acquisition"):
                yield row("R10", {**base, "allocation_policy": allocation})
        for method in ("impact_only", "always_combined", "CG1"):
            for probability in OMISSION_PROBABILITIES:
                yield row("R03", {**_anchor(sid, order, p, budget, method), "omission_probability": probability})
        # Twenty masks at three fixed one-factor/combined anchors, no full grid.
        for method in ("cost_only", "impact_only", "history_only", "always_combined", "CG1"):
            for judgment, omission in ((.25, 0.0), (0.0, .25), (.25, .25)):
                for seed in MASK_SEEDS:
                    yield row("R04", {**_anchor(sid, order, p, budget, method),
                        "judgment_probability": judgment, "omission_probability": omission, "mask_seed": seed})
        for extension, method in zip(("R05", "R06", "R07", "R08"), HISTORY_METHODS):
            for mode in ("exact", "perturbed"):
                yield row(extension, {**_anchor(sid, order, p, budget, method),
                    "recognition_mode": mode, "history_mode": mode})
        for method in ("CG1", "CG1_local"):
            for mode in ("exact", "perturbed"):
                yield row("R07", {**_anchor(sid, order, p, budget, method),
                    "recognition_mode": mode, "history_mode": mode})
        for cached in (False, True):
            yield row("R09", {**_anchor(sid, order, p, budget, "budgeted_retest_all"),
                "recognition_mode": "exact", "history_mode": "exact", "cache_old_endpoints": cached})
        for method in ORIGINAL_METHODS + HISTORY_METHODS:
            intensities = (1, 2, 3) if method in PROFILE_METHODS else (0,)
            for intensity, mode in itertools.product(intensities, ("exact", "perturbed")):
                yield row("R11", {**_anchor(sid, order, p, budget, method), "profile_intensity": intensity,
                    "recognition_mode": mode, "history_mode": mode})
        for seed in RANKING_SEEDS:
            yield row("R12", {**_anchor(sid, order, p, budget, "seeded_random"), "ranking_seed": seed})
        for method in ORIGINAL_METHODS:
            if method in PROFILE_METHODS:
                for reuse in ("always", "none", "partial"):
                    yield row("R13", {**_anchor(sid, order, p, budget, method), "reuse_policy": reuse})
    # Recorded budgets are a saved-data-derived diagnostic anchor, identical for
    # all methods in a setting/order/pass/ratio cell. No selectors see this bank sum.
    for sid, order, p in itertools.product(sorted(bank.settings),
            ("recurrence_blocked", "mechanism_interleaved"), range(3)):
        setting = bank.settings[sid]
        full = setting.get("common_setup_seconds", 0.0)
        for ep in v9.sequence_episodes(order):
            case = setting["case_ids"][ep["case_key"]]
            for task in setting["task_ids"]:
                for state in (ep["old_state"], ep["new_state"]):
                    rec = bank.record(sid, case, state, task, p)
                    full += rec["elapsed_seconds"] + rec["checker_seconds"]
        setup = setting.get("common_setup_seconds", 0.0)
        for ratio, method in itertools.product((.5, 1.0), METHODS):
            yield row("R14", {**_anchor(sid, order, p, None, method),
                "recognition_mode": "exact", "history_mode": "exact", "budget_kind": "recorded_duration",
                "duration_budget": setup + ratio * (full - setup)})


def config_manifest(bank, protocol=None):
    memberships, configs = Counter(), {}
    for row in iter_extension_configs(bank, protocol):
        memberships[row["extension_id"]] += 1
        configs[digest(row["config"])] = row["config"]
    return {"extension_memberships": dict(sorted(memberships.items())),
        "unique_configurations": len(configs), "total_extension_memberships": sum(memberships.values()),
        "configurations_sha256": digest([configs[key] for key in sorted(configs)])}
