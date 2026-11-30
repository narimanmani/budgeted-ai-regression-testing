"""Bounded orchestrator checks; never execute the complete extension grid."""
import copy
import importlib.util
import inspect
import json
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parent


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


runner=load("test_offline_runner",HERE/"run_offline_revision.py")
engine=load("test_offline_engine",HERE/"replay_extensions.py")
analysis=load("test_offline_analysis",HERE/"original_analysis.py")


class Orchestration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank,cls.protocol,cls.guidance=engine.load_inputs()
        cls.configs,cls.memberships,cls.manifest=runner.collect_grid(engine,cls.bank,cls.protocol)

    def test_declared_grid_and_membership_dedup(self):
        self.assertEqual(len(self.configs),10920)
        self.assertEqual(len(self.memberships),11976)
        self.assertEqual(set(self.manifest["extension_memberships"]),set(runner._REQUIRED_EXTENSIONS))
        self.assertEqual(len({(m["extension_id"],m["configuration_id"]) for m in self.memberships}),11976)
        self.assertTrue(any(len(c["extension_ids"])>1 for c in self.configs.values()))
        self.assertEqual(runner.canonical_digest([self.configs[k]["config"] for k in sorted(self.configs)]),self.manifest["configurations_sha256"])

    def test_audit_guard_rejects_dispatch_classes_without_executing_them(self):
        guard=runner.OfflineAuditGuard()
        for event in ("socket.connect","socket.getaddrinfo","socket.gethostbyname","subprocess.Popen","os.system","os.spawn","os.posix_spawn","os.exec","pty.spawn"):
            with self.assertRaises(runner.OfflineDispatchError):guard.hook(event,())
        self.assertEqual(guard.receipt()["blocked_dispatch_attempts"],9)
        guard.hook("open",("saved.json",))
        guard.hook("import",("json",))
        self.assertEqual(guard.receipt()["blocked_dispatch_attempts"],9)

    def test_input_bindings_are_relative_and_cover_saved2016(self):
        bindings=runner.input_bindings(HERE.parents[1])
        trajectories=[key for key in bindings if "/evaluation/trajectories/" in key]
        self.assertEqual(len(trajectories),2016)
        self.assertTrue(all(not Path(key).is_absolute() and ":" not in key and "\\" not in key for key in bindings))
        self.assertIn("experiment/revision_v10/run_offline_revision.py",bindings)
        self.assertIn("experiment/revision_v10/ORIGINAL_ANALYSIS_DESIGN.json",bindings)
        self.assertIn("experiment/revision_v10/REPLAY_DESIGN.json",bindings)

    def test_exact_quantiles_and_sign_counts(self):
        result=runner.distribution([-2,0,0,1,3])
        self.assertEqual((result["negative"],result["zero"],result["positive"]),(1,2,2))
        self.assertEqual(result["median"],0)
        self.assertEqual(result["q25"],0)
        self.assertEqual(result["q75"],1)

    def test_mask_summary_counts_exact_signs_over_twenty_matched_masks(self):
        rows=[];configs={}
        for seed in range(20):
            for native_pass in range(3):
                for method in ("cost_only","impact_only","history_only","always_combined","CG1"):
                    cid=f"{seed}-{native_pass}-{method}"
                    configs[cid]={"extension_ids":{"R04"}}
                    # C=1, I=2, H=2; joint=2/3/4 yields -1/0/+1.
                    detected={"cost_only":1,"impact_only":2,"history_only":2,"always_combined":2+(seed%3),"CG1":3}[method]
                    rows.append({"configuration_id":cid,"setting_id":"toy","sequence_order":"authored","request_budget":128,
                                 "judgment_probability":.25,"omission_probability":.25,"mask_seed":seed,"native_pass":native_pass,
                                 "method":method,"detected_true_regressions":detected,"reference_discordant_alarms":0,"allocated_requests":128})
        contrasts,summary=runner.mask_interactions(rows,configs)
        self.assertEqual(len(contrasts),20)
        detection=next(r for r in summary if r["metric"]=="detected_true_regressions")
        self.assertEqual((detection["negative"],detection["zero"],detection["positive"]),(7,7,6))
        self.assertEqual((detection["minimum"],detection["maximum"]),(-3,3))

    def test_duration_comparator_matches_profile_free_and_paid_methods(self):
        rows=[];configs={}
        for method,intensity in (("budgeted_retest_all",3),("CG1",3),("profile_free_history",0)):
            identity={"setting_id":"toy","native_pass":0,"sequence_order":"authored","request_budget":None,
                      "method":method,"profile_intensity":intensity,"budget_kind":"recorded_duration","duration_budget":20}
            row={**identity,"_identity":identity,"configuration_id":method,"detected_true_regressions":1,
                 "allocated_requests":10,"reference_discordant_alarms":0,"detected_unique_defects":1}
            rows.append(row);configs[method]={"extension_ids":{"R14"}}
        _,comparisons=runner.resource_comparisons(rows,configs)
        self.assertEqual(len(comparisons),2)
        self.assertEqual({r["alternative_method"] for r in comparisons},{"CG1","profile_free_history"})

    def test_full_grid_matching_topology_without_running_grid(self):
        defaults={k:v.default for k,v in inspect.signature(engine.run_trajectory).parameters.items()
                  if v.default is not inspect.Parameter.empty}
        rows=[]
        for cid,member in self.configs.items():
            identity={**defaults,**member["config"]}
            row={**identity,"_identity":identity,"configuration_id":cid,
                 **{k:0 for k in analysis.COUNT_FIELDS},"detected_unique_defects":0,
                 "recorded_native_seconds":0,"recorded_allocated_component_seconds":0,
                 "selected_task_order_sha256":"same-static-topology-placeholder"}
            rows.append(row)
        self.assertEqual(len({runner.canonical_digest(row["_identity"]) for row in rows}),10608)
        self.assertEqual(len(runner.channel_decomposition(rows,self.configs)),168)
        profile_free,local=runner.baseline_comparisons(rows,self.configs)
        self.assertEqual(len(profile_free),576)
        self.assertEqual(len(local),48)
        interactions,distributions=runner.mask_interactions(rows,self.configs)
        self.assertEqual(len(interactions),480)
        self.assertEqual(len(distributions),72)
        _,resource_pairs=runner.resource_comparisons(rows,self.configs)
        counts={extension:sum(r["extension_id"]==extension for r in resource_pairs) for extension in ("R09","R10","R11","R12","R13","R14")}
        self.assertEqual(counts,{"R09":24,"R10":168,"R11":480,"R12":456,"R13":240,"R14":264})

    def _row(self,config):
        tr=engine.run_trajectory(self.bank,self.protocol,self.guidance,**config)
        row=analysis.summarize_existing_trajectory(self.bank,tr)
        row["_identity"]=tr["identity"]
        row["configuration_id"]=runner.canonical_digest(config)
        row["recorded_allocated_component_seconds"]=tr["final_costs"]["total_allocated_wall_seconds"]
        row["selected_task_order_sha256"]=runner.canonical_digest([[p["receipt"]["task_id"] for p in ep["selected_pairs"]] for ep in tr["episodes"]])
        return row

    def test_four_channel_matching_and_recognition_selection_invariance(self):
        configs=[member["config"] for member in self.configs.values() if "R01" in member["extension_ids"]
                 and member["config"]["setting_id"]=="rasa" and member["config"]["sequence_order"]=="mechanism_interleaved"
                 and member["config"]["native_pass"]==0 and member["config"]["request_budget"]==128 and member["config"]["method"]=="history_only"]
        self.assertEqual(len(configs),4)
        rows=[self._row(c) for c in configs]
        results=runner.channel_decomposition(rows,self.configs)
        self.assertEqual(len(results),1)
        self.assertTrue(results[0]["recognition_only_preserves_selection"])
        self.assertEqual(results[0]["recognition_only_delta_selected_true_regressions"],0)
        self.assertEqual(results[0]["recognition_only_delta_allocated_requests"],0)

    def test_exact_config_cells_sum_three_passes_and_keep_union_distinct(self):
        configs=[member["config"] for member in self.configs.values() if "R07" in member["extension_ids"]
                 and member["config"]["setting_id"]=="rasa" and member["config"]["sequence_order"]=="mechanism_interleaved"
                 and member["config"]["request_budget"]==128 and member["config"]["method"]=="CG1_local"
                 and member["config"]["recognition_mode"]=="exact"]
        self.assertEqual(len(configs),3)
        rows=[self._row(c) for c in configs]
        cells=[r for r in runner.extension_cells(rows,self.configs,analysis) if r["extension_id"]=="R07"]
        self.assertEqual(len(cells),1)
        self.assertEqual(cells[0]["native_passes_in_cell"],[0,1,2])
        self.assertEqual(cells[0]["reference_revealing_unique_defects"],2)
        self.assertEqual(cells[0]["reference_defect_trajectory_instances"],6)
        self.assertEqual(cells[0]["trajectory_count"],3)

    def test_profile_free_and_paid_local_matched_comparisons(self):
        choose=lambda config:config["setting_id"]=="rasa" and config["sequence_order"]=="mechanism_interleaved" and config["native_pass"]==0 and config["request_budget"]==128 and config["recognition_mode"]==config["history_mode"]=="exact"
        members=[m for m in self.configs.values() if choose(m["config"]) and (
            ("R01" in m["extension_ids"] and m["config"]["method"] in ("history_only","CG1","budgeted_retest_all"))
            or ("R07" in m["extension_ids"] and m["config"]["method"] in ("CG1_local","local_compatible_history")))]
        rows=[self._row(m["config"]) for m in members]
        free,local=runner.baseline_comparisons(rows,self.configs)
        self.assertEqual(len(free),3)
        self.assertEqual(len(local),1)
        self.assertEqual(local[0]["delta_profile_requests"],0)
        self.assertTrue(all(r["alternative_profile_requests"]==0 for r in free))

    def test_recorded_duration_ratio_is_pass_specific_but_recoverable(self):
        configs=[member["config"] for member in self.configs.values() if "R14" in member["extension_ids"]
                 and member["config"]["setting_id"]=="rasa" and member["config"]["sequence_order"]=="mechanism_interleaved"
                 and member["config"]["native_pass"]==0 and member["config"]["method"]=="budgeted_retest_all"]
        self.assertEqual(sorted(runner._duration_fraction(self.bank,engine,c) for c in configs),[.5,1.0])

    def test_nonempty_output_refused_before_guard_or_execution(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder);(path/"FINDINGS.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"new or empty"):
                runner.run_revision(HERE.parents[1],path)

    def test_csv_null_and_private_values(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"result.csv"
            runner.write_csv(path,[{"ratio":None,"zero":0,"_private":"no","ids":[1,2]}])
            text=path.read_text()
            self.assertNotIn("_private",text)
            self.assertNotIn("no",text)
            self.assertIn("ratio,zero,ids",text)
            self.assertIn(',0,"[1,2]"',text)


if __name__=="__main__":unittest.main(verbosity=2)
