"""Invariants on SAVED records; never invoke a model/native application."""
import copy
import importlib.util
import itertools
import math
from pathlib import Path
import unittest
from unittest.mock import patch

_spec = importlib.util.spec_from_file_location("replay_extensions", Path(__file__).with_name("replay_extensions.py"))
ext = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ext)


class ReplayExtensionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank, cls.protocol, cls.guidance = ext.load_inputs()

    def run_one(self, **changes):
        config = dict(setting_id="vanna", sequence_order="mechanism_interleaved",
            native_pass=0, request_budget=128, method="CG1", horizon=16)
        config.update(changes)
        return ext.run_trajectory(self.bank, self.protocol, self.guidance, **config)

    def test_original_seven_arms_all_primary_factor_levels(self):
        # Both settings/orders/checkers/impact levels/budgets, all seven arms;
        # pass0 is a bounded unit test. Root separately checks all 2016 saved runs.
        for sid, order, impact, checker, budget, method in itertools.product(
                ("rasa", "vanna"), ("recurrence_blocked", "mechanism_interleaved"),
                ("observed_native_edges", "seeded_edge_omission"),
                ("contract_exact", "seeded_symmetric_flip_p25"), (128, 256), ext.ORIGINAL_METHODS):
            config = dict(setting_id=sid, sequence_order=order, native_pass=0,
                impact_level=impact, checker_level=checker, request_budget=budget,
                method=method, horizon=16, analysis_frame="primary")
            expected = ext.v9.run_trajectory(self.bank, self.protocol, self.guidance, **config)
            actual = ext.run_trajectory(self.bank, self.protocol, self.guidance, **config)
            self.assertEqual(ext.original_signature(expected), ext.original_signature(actual), config)

    def test_original_mask_anchor_and_nested_probabilities(self):
        for seed, idx, task, endpoint in itertools.product(ext.MASK_SEEDS[:2], range(1, 17),
                self.bank.settings["vanna"]["task_ids"], ("old", "new")):
            u = ext.v9.hash_fraction(seed, "operational_flip", "vanna", "mechanism_interleaved", 0, idx, task, endpoint)
            flags = []
            for probability in ext.JUDGMENT_PROBABILITIES:
                flag = ext.endpoint_mask(seed, "vanna", "mechanism_interleaved", 0, idx, task, endpoint, probability)
                self.assertEqual(flag, u < probability)
                flags.append(flag)
            self.assertEqual(flags, sorted(flags))

    def test_both_perturbed_channels_share_masks(self):
        result = self.run_one(recognition_mode="perturbed", history_mode="perturbed")
        for row in result["episodes"]:
            for pair in row["selected_pairs"]:
                r = pair["receipt"]
                for endpoint in ("old", "new"):
                    self.assertEqual(r[endpoint + "_operational_pass"], r[endpoint + "_history_pass"])
                    self.assertEqual(r[endpoint + "_mask_flipped"], r[endpoint + "_history_mask_flipped"])

    def test_recognition_only_cannot_change_selection_or_history(self):
        for method in ("history_only", "always_combined", "CG1", "profile_free_history", "CG1_local"):
            control = self.run_one(method=method, recognition_mode="exact", history_mode="exact")
            recognition = self.run_one(method=method, recognition_mode="perturbed", history_mode="exact")
            for a, b in zip(control["episodes"], recognition["episodes"]):
                self.assertEqual([p["receipt"]["task_id"] for p in a["selected_pairs"]],
                                 [p["receipt"]["task_id"] for p in b["selected_pairs"]])
                self.assertEqual(a["predecision"]["decision"]["chosen_arm"], b["predecision"]["decision"]["chosen_arm"])
                self.assertEqual([(p["history_event"]["old_primary_pass"], p["history_event"]["new_primary_pass"]) for p in a["selected_pairs"]],
                                 [(p["history_event"]["old_primary_pass"], p["history_event"]["new_primary_pass"]) for p in b["selected_pairs"]])

    def test_feedback_only_has_exact_recognition(self):
        result = self.run_one(recognition_mode="exact", history_mode="perturbed")
        self.assertEqual(result["metrics"]["totals"].get("controlled_endpoint_flips", 0), 0)
        self.assertEqual(result["metrics"]["totals"].get("reference_discordant_alarms", 0), 0)

    def test_strict_own_history_schema_and_future_boundary(self):
        args = self.choice_args()
        event = self.event("VS01", 1, ["code:src/a.py"])
        for bad in ({**event, "trajectory_id": "foreign"}, {**event, "episode_index": 3},
                    {**event, "selected": False}, {**event, "reference_pass": True}):
            with self.assertRaises(self.guidance.GuidanceProtocolError):
                ext.choose_policy(self.guidance, **{**args, "history": [bad]})

    def test_reference_outcomes_cannot_change_first_choice(self):
        original = self.run_one()
        poisoned = copy.deepcopy(self.bank)
        for record in poisoned.records.values():
            record["contract_pass"] = not record["contract_pass"]
        changed = ext.run_trajectory(poisoned, self.protocol, self.guidance, setting_id="vanna",
            sequence_order="mechanism_interleaved", native_pass=0, request_budget=128, method="CG1")
        a, b = original["episodes"][0], changed["episodes"][0]
        self.assertEqual(a["predecision"]["decision"]["nominal_ordered_task_ids"],
                         b["predecision"]["decision"]["nominal_ordered_task_ids"])
        self.assertEqual(a["predecision"]["pair_costs"], b["predecision"]["pair_costs"])
        self.assertEqual(a["predecision"]["impact"]["admitted_task_ids"], b["predecision"]["impact"]["admitted_task_ids"])

    def test_first_m_records_bound_costs_and_dependency_traces(self):
        public, costs = ext._profile(self.bank, self.guidance, "vanna", "H", 1)
        for task, rows in public.items():
            self.assertEqual(len(rows), 1)
            self.assertEqual(costs[task], 2 * rows[0]["elapsed_seconds"])
        poisoned = copy.deepcopy(self.bank)
        for key, record in poisoned.records.items():
            if key[-1] > 0:
                record["elapsed_seconds"] = 1e30
                record["observed_dependency_tokens"] = ["code:unpaid/poison.py"]
        a = ext._profile(self.bank, self.guidance, "vanna", "H", 1)
        b = ext._profile(poisoned, self.guidance, "vanna", "H", 1)
        self.assertEqual(a, b)
        for m in (1, 2, 3):
            result = self.run_one(profile_intensity=m)
            for episode in result["episodes"]:
                if episode["acquisition"]:
                    self.assertEqual(len(episode["acquisition"]["record_ids"]), 8*m)
                    self.assertEqual(episode["acquisition"]["requests"], 8*m)

    def test_profile_free_methods_never_read_profile_costs(self):
        with patch.object(self.bank, "profile_observations", side_effect=AssertionError("Unpaid profile read")):
            for method in ext.HISTORY_METHODS + ("seeded_random", "budgeted_retest_all"):
                result = self.run_one(method=method, profile_intensity=0)
                self.assertEqual(result["final_costs"]["profile_requests"], 0)
                self.assertTrue(all(not row["predecision"]["pair_costs"] for row in result["episodes"]))
        with self.assertRaises(ext.ReplayProtocolError):
            self.run_one(method="CG1", profile_intensity=0)

    def event(self, task, idx, tokens):
        return {"source": "own_observed_paired_execution", "trajectory_id": "test-own",
            "task_id": task, "episode_index": idx, "selected": True, "timely": True,
            "old_primary_pass": True, "new_primary_pass": False,
            "changed_tokens": tokens, "receipt_sha256": ext.digest([task, idx, tokens])}

    def choice_args(self):
        return dict(method="profile_free_history", task_ids=["VS01", "VS02", "VS03"],
            pair_costs={"VS01": 2., "VS02": 2., "VS03": 2.}, impact=None, history=[],
            trajectory_id="test-own", feature_block_id="feature", episode_index=3,
            changed_tokens=["code:src/a.py"], pair_limit=1, ranking_seed=1,
            setting_id="vanna", sequence_order="mechanism_interleaved", native_pass=0, recency_decay=.5)

    def test_local_gate_isolates_incompatible_positive_history(self):
        history = [self.event("VS01", 1, ["code:src/a.py"]), self.event("VS02", 2, ["code:src/b.py"])]
        args = {**self.choice_args(), "history": history}
        global_decision = ext.choose_policy(self.guidance, **{**args, "method": "CG1"})
        local_decision = ext.choose_policy(self.guidance, **{**args, "method": "CG1_local"})
        self.assertFalse(global_decision["global_history_eligible"])
        self.assertTrue(local_decision["global_history_eligible"])
        self.assertEqual(local_decision["filtered_incompatible_positive_history_count"], 1)
        self.assertEqual(local_decision["all_positive_history_count"], 2)

    def test_history_baselines_use_catalog_ties_and_declared_recency(self):
        args = self.choice_args()
        self.assertEqual(ext.choose_policy(self.guidance, **args)["nominal_ordered_task_ids"], args["task_ids"])
        history = [self.event("VS01", 1, ["code:src/a.py"]),
                   self.event("VS01", 1, ["code:src/a.py"]), self.event("VS02", 2, ["code:src/b.py"])]
        args.update(history=history, recency_decay=1.)
        self.assertEqual(ext.choose_policy(self.guidance, **args)["nominal_ordered_task_ids"][0], "VS01")
        for method in ("recent_failure_first", "recency_weighted_history"):
            self.assertEqual(ext.choose_policy(self.guidance, **{**args, "method": method})["nominal_ordered_task_ids"][0], "VS02")
        self.assertEqual(ext.choose_policy(self.guidance, **{**args, "method": "local_compatible_history"})["nominal_ordered_task_ids"][0], "VS01")

    def test_request_budget_bounds_all_methods_and_reuse(self):
        for method, budget, reuse, allocation in itertools.product(ext.METHODS,
                (0, 20, 128), ("always", "none", "partial"), ("uniform", "reserve_acquisition")):
            result = self.run_one(method=method, request_budget=budget, reuse_policy=reuse, allocation_policy=allocation)
            self.assertLessEqual(result["final_costs"]["profile_requests"] + result["final_costs"]["selected_requests"], budget)
            self.assertTrue(all(row["remaining_request_units"] >= 0 for row in result["episodes"]))

    def test_duration_bounds_and_zero_budget_after_setup(self):
        setup = self.bank.settings["vanna"]["common_setup_seconds"]
        for method, extra in itertools.product(ext.METHODS, (0., 15., 250.)):
            result = self.run_one(method=method, request_budget=None,
                budget_kind="recorded_duration", duration_budget=setup+extra)
            self.assertLessEqual(result["final_costs"]["total_allocated_wall_seconds"], setup+extra+1e-9)
            if not extra:
                self.assertEqual(result["final_costs"]["selected_requests"], 0)
                self.assertEqual(result["final_costs"]["profile_requests"], 0)

    def test_cached_endpoint_state_output_and_judgment_validity(self):
        setting = self.bank.settings["vanna"]
        self.assertNotEqual(ext._cache_key(setting, "H", "VS01", 0), ext._cache_key(setting, "A", "VS01", 0))
        self.assertNotEqual(ext._cache_key(setting, "H", "VS01", 0), ext._cache_key(setting, "H", "VS01", 1))
        record = next(iter(self.bank.records.values()))
        self.assertTrue(ext._cache_matches({"record": record}, record))
        self.assertFalse(ext._cache_matches({"record": record}, {**record, "raw_sha256": "0"*64}))
        self.assertFalse(ext._cache_matches({"record": record}, {**record, "contract_pass": not record["contract_pass"]}))
        result = self.run_one(method="budgeted_retest_all", cache_old_endpoints=True)
        cached = [p for e in result["episodes"] for p in e["selected_pairs"] if p["receipt"]["old_endpoint_cached"]]
        self.assertTrue(cached)
        for pair in cached:
            receipt = pair["receipt"]
            self.assertEqual(pair["request_units"], 1)
            self.assertLess(receipt["cache_source_episode"], receipt["episode_index"])
            self.assertTrue(receipt["same_raw_output_identity_verified"])
        with self.assertRaises(ext.ReplayProtocolError):
            self.run_one(cache_old_endpoints=True, history_mode="perturbed")

    def test_mask_seed_and_random_ranking_seed_are_separate(self):
        self.assertEqual(len(set(ext.MASK_SEEDS)), 20)
        self.assertEqual(len(set(ext.RANKING_SEEDS)), 20)
        a = self.run_one(method="seeded_random", ranking_seed=ext.RANKING_SEEDS[0], mask_seed=ext.MASK_SEEDS[0])
        b = self.run_one(method="seeded_random", ranking_seed=ext.RANKING_SEEDS[1], mask_seed=ext.MASK_SEEDS[0])
        self.assertNotEqual(a["episodes"][0]["predecision"]["decision"]["nominal_ordered_task_ids"],
                            b["episodes"][0]["predecision"]["decision"]["nominal_ordered_task_ids"])
        self.assertEqual(a["identity"]["mask_seed"], b["identity"]["mask_seed"])

    def test_seeded_omission_uses_original_state_edge_anchor(self):
        setting = self.bank.settings["vanna"]
        public, _ = ext._profile(self.bank, self.guidance, "vanna", "H", 3)
        old, _, stats = ext.v9._impact_block(self.guidance, setting, "H", public,
            setting["states"]["A"]["changed_tokens"], "seeded_edge_omission", ext.MASK_SEEDS[0], "x", 1)
        new, newstats = ext._impact(self.guidance, setting, "H", public,
            setting["states"]["A"]["changed_tokens"], .25, ext.MASK_SEEDS[0], "x", 1)
        self.assertEqual(old["admitted_task_ids"], new["admitted_task_ids"])
        self.assertEqual(stats, newstats)

    def test_reserved_acquisition_has_no_unpaid_duration_estimates(self):
        result = self.run_one(allocation_policy="reserve_acquisition")
        first = result["episodes"][0]
        self.assertEqual(first["predecision"]["reserved_future_acquisition_requests"], 48)
        self.assertFalse(first["predecision"]["uses_current_or_future_reference"])
        for row in result["episodes"]:
            self.assertEqual(set(row["predecision"]["pair_costs"]), set(self.bank.settings["vanna"]["task_ids"]))

    def test_zero_denominators_and_invalid_inputs(self):
        result = self.run_one(request_budget=0)
        self.assertIsNone(result["metrics"]["rates"]["recognition_recall"])
        self.assertIsNone(result["metrics"]["rates"]["alarm_precision"])
        self.assertIsNone(result["metrics"]["rates"]["requests_per_true_detection"])
        self.assertIsNone(ext.safe_ratio(0, 0))
        for probability in (-1, 1.1, math.nan, True):
            with self.assertRaises(ext.ReplayProtocolError):
                self.run_one(judgment_probability=probability)

    def test_grid_covers_all_extensions_without_full_seed_cross_product(self):
        manifest = ext.config_manifest(self.bank, self.protocol)
        self.assertEqual(set(manifest["extension_memberships"]), {"R%02d" % i for i in range(1, 15)})
        self.assertEqual(manifest["unique_configurations"], 10920)
        masks, ranking = set(), set()
        for row in ext.iter_extension_configs(self.bank, self.protocol):
            if row["extension_id"] == "R04":
                masks.add(row["config"]["mask_seed"])
                self.assertEqual(row["config"]["ranking_seed"], ext.RANKING_SEEDS[0])
            if row["extension_id"] == "R12":
                ranking.add(row["config"]["ranking_seed"])
                self.assertEqual(row["config"]["mask_seed"], ext.MASK_SEEDS[0])
        self.assertEqual(len(masks), 20)
        self.assertEqual(len(ranking), 20)


if __name__ == "__main__":
    unittest.main()
