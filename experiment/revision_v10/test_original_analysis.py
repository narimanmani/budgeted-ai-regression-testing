"""Independent synthetic and retained-record checks; never write analysis output."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location("original_analysis",Path(__file__).with_name("original_analysis.py"))
analysis = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(analysis)


def fixture():
    bank = {"settings":[{"setting_id":"toy","task_ids":["a","b"],"case_ids":{"A":"first","B":"second"}}],"records":[]}
    for case,state in (("first","A"),("second","B")):
        for s in ("H",state):
            for task in ("a","b"):
                bank["records"].append({"setting_id":"toy","case_id":case,"state":s,"task_id":task,"pass_index":0,
                    "contract_pass":s=="H" or (s=="B" and task=="b"),"elapsed_seconds":1.0})
    identity = {"analysis_frame":"primary","horizon":3,"setting_id":"toy","sequence_order":"toy",
                "native_pass":0,"impact_level":"none","checker_level":"noise","request_budget":20,"method":"history_only"}
    episodes=[]
    for idx,case,old,new,direction,task,oldop,newop in (
        (1,"first","H","A","fault","a",True,False),
        (2,"first","A","H","repair","a",True,False),
        (3,"second","H","B","fault","b",True,False)):
        episodes.append({"episode_index":idx,"case_id":case,"old_state":old,"new_state":new,"direction":direction,
            "acquisition":{"requests":3,"native_seconds":3.0} if idx==1 else None,
            "predecision":{"public_changed_tokens":["code:"+case],"pair_costs":{"a":1,"b":2},"pair_limit":1,
                           "impact":None,"decision":{"chosen_arm":"I0_H1","nominal_ordered_task_ids":[task,"b" if task=="a" else "a"]}},
            "selected_pairs":[{"receipt":{"task_id":task,"old_operational_pass":oldop,"new_operational_pass":newop},
                "history_event":{"task_id":task,"old_primary_pass":oldop,"new_primary_pass":newop,"timely":True,
                                 "changed_tokens":["code:"+case]}}]})
    return bank,{"identity":identity,"trajectory_id":"toy-id","episodes":episodes,
                 "final_costs":{"profile_requests":3,"selected_requests":6,"profile_native_seconds":3,"selected_native_seconds":6}}


class Definitions(unittest.TestCase):
    def test_fault_and_episode_denominators_exclude_repairs(self):
        bank,tr=fixture(); result=analysis._analyze_trajectory(bank,tr,True); row=result["summary"]
        self.assertEqual(row["reference_revealing_unique_defects"],2)
        self.assertEqual(row["detected_unique_defects"],1)
        self.assertEqual(row["unique_defect_recall"],.5)
        self.assertEqual(row["reference_regression_opportunities"],3)
        self.assertEqual(row["episode_recall"],.5)
        self.assertEqual(row["selection_recall"],1/3)
        self.assertEqual(row["recognition_recall"],1)
        self.assertEqual(row["task_recall"],1/3)
        self.assertEqual(row["selection_times_recognition"],row["task_recall"])
        self.assertEqual(row["alarm_precision"],1/3)
        self.assertEqual(row["false_alarm_rate"],1)
        self.assertEqual(row["repair_alarms"],1)
        self.assertEqual(row["requests_per_true_detection"],9)
        self.assertEqual(row["requests_per_unique_detected_defect_in_stratum"],9)
        self.assertEqual(row["true_historical_positive_events"],1)
        self.assertEqual(row["false_historical_positive_events"],2)
        self.assertEqual(row["endpoint_false_pass_rate"],.5)
        self.assertEqual(row["endpoint_false_fail_rate"],.5)
        self.assertEqual(row["requests_to_first_true_alarm"],5)
        self.assertEqual(row["recorded_native_seconds_to_first_true_alarm_proxy"],5)
        self.assertEqual(len(result["episode_latencies"]),2)
        self.assertTrue(result["episode_latencies"][1]["censored"])
        self.assertEqual(result["episode_latencies"][1]["requests_to_first_true_alarm_or_censor"],2)
        self.assertIsNone(result["cases"][0]["requests_per_true_detection"])

    def test_no_selected_revealing_pairs_is_undefined_recognition(self):
        bank,tr=fixture()
        for ep in tr["episodes"]:
            ep["selected_pairs"]=[]
        tr["final_costs"]["selected_requests"]=0
        row=analysis.summarize_existing_trajectory(bank,tr)
        self.assertIsNone(row["recognition_recall"])
        self.assertEqual(row["selection_recall"],0)
        self.assertEqual(row["task_recall"],0)
        self.assertIsNone(row["selection_times_recognition"])
        self.assertIsNone(row["requests_per_true_detection"])
        self.assertIsNone(row["requests_per_unique_detected_defect_in_stratum"])
        self.assertEqual(row["allocated_requests"],3)
        self.assertTrue(row["detection_latency_censored"])
        self.assertEqual(row["request_latency_observed_or_censor"],3)

    def test_repair_only_is_not_a_reference_defect(self):
        bank,tr=fixture(); tr["episodes"]=tr["episodes"][1:2]
        tr["final_costs"]["profile_requests"]=0;tr["final_costs"]["selected_requests"]=2
        row=analysis.summarize_existing_trajectory(bank,tr)
        self.assertEqual(row["reference_revealing_unique_defects"],0)
        self.assertEqual(row["detected_unique_defects"],0)
        self.assertIsNone(row["unique_defect_recall"])
        self.assertEqual(row["reference_discordant_alarms"],1)

    def test_defect_union_does_not_multiply_by_passes(self):
        bank,tr=fixture(); row=analysis.summarize_existing_trajectory(bank,tr)
        rows=[copy.deepcopy(row) for _ in range(3)]
        for p,r in enumerate(rows):r["native_pass"]=p
        pooled=analysis._aggregate(rows,("setting_id","method"))[0]
        self.assertEqual(pooled["reference_revealing_unique_defects"],2)
        self.assertEqual(pooled["reference_defect_trajectory_instances"],6)
        self.assertEqual(pooled["detected_defect_trajectory_instances"],3)

    def test_feedback_channel_separated_from_recognition(self):
        bank,tr=fixture()
        tr["episodes"][0]["selected_pairs"][0]["history_event"]["new_primary_pass"]=True
        row=analysis.summarize_existing_trajectory(bank,tr)
        self.assertEqual(row["detected_true_regressions"],1)
        self.assertEqual(row["true_historical_positive_events"],0)
        self.assertEqual(row["missed_selected_historical_positive_events"],1)

    def test_budget_trace_mismatch_rejected(self):
        bank,tr=fixture(); tr["final_costs"]["selected_requests"]=4
        with self.assertRaisesRegex(ValueError,"does not reconcile"):
            analysis.summarize_existing_trajectory(bank,tr)

    def test_cg1_gate_reports_rejected_useful_compatible_history(self):
        bank,tr=fixture(); tr["identity"]["method"]="CG1"
        final=copy.deepcopy(tr["episodes"][0]); final["episode_index"]=4;final["acquisition"]=None
        tr["episodes"].append(final);tr["final_costs"]["selected_requests"]=8
        for ep,enabled in zip(tr["episodes"],(False,True,False,False)):
            ep["predecision"]["decision"]["global_history_eligible"]=enabled
        result=analysis._analyze_trajectory(bank,tr,True)
        row=result["summary"]
        self.assertEqual(row["cg1_gate_checked_decisions"],4)
        self.assertEqual(row["cg1_gate_enabled_decisions"],1)
        self.assertEqual(row["cg1_rejected_useful_history_decisions"],1)
        gate=result["gates"][-1]
        self.assertEqual(gate["useful_compatible_true_task_ids"],["a"])
        self.assertEqual(gate["incompatible_positive_events"],1)
        self.assertEqual(gate["prior_false_positive_events"],2)
        self.assertEqual(gate["current_public_tokens"],["code:first"])

    def test_theoretical_four_reference_states(self):
        rows={r["reference_state"]:r for r in analysis.analytic_checker_rows((.25,))}
        self.assertEqual(rows["PF"]["theoretical_operational_alarm_probability"],.5625)
        self.assertEqual(rows["PP"]["theoretical_operational_alarm_probability"],.1875)
        self.assertEqual(rows["FP"]["theoretical_operational_alarm_probability"],.0625)
        self.assertEqual(rows["FF"]["theoretical_operational_alarm_probability"],.1875)

    def test_pareto_ties_and_strictness(self):
        rows=[]
        for method,detections,cost,alarms in (("one",2,5,0),("tie",2,5,0),("waste",2,6,0),("tradeoff",3,7,1)):
            rows.append({"method":method,"detected_true_regressions":detections,"allocated_requests":cost,"reference_discordant_alarms":alarms})
        result={r["method"]:r for r in analysis.pareto_rows(rows)}
        self.assertTrue(result["one"]["nondominated"])
        self.assertTrue(result["tie"]["nondominated"])
        self.assertEqual(result["one"]["identical_objective_methods"],["tie"])
        self.assertFalse(result["waste"]["nondominated"])
        self.assertEqual(result["waste"]["dominating_methods"],["one","tie"])
        self.assertTrue(result["tradeoff"]["nondominated"])

    def test_overlap_identities(self):
        sets={"cost_only":{"z"},"impact_only":{"a","b"},"history_only":{"b","c"},"always_combined":{"a","b","d"}}
        rows=[{"method":method,"detected_opportunity_ids":sorted(ids),"reference_opportunity_ids":["a","b","c","d","z"]} for method,ids in sets.items()]
        row=analysis.overlap_rows(rows)[0]
        self.assertEqual(row["redundant_I_H_opportunity_ids"],["b"])
        self.assertEqual(row["joint_lost_from_union_opportunity_ids"],["c"])
        self.assertEqual(row["joint_novel_over_union_opportunity_ids"],["d"])
        self.assertEqual(row["IH_count"],row["I_count"]+row["H_count"]-row["redundant_I_H_count"]-row["joint_lost_from_union_count"]+row["joint_novel_over_union_count"])

    def test_survival_handles_same_request_events_before_censoring(self):
        rows=[{"t":2,"c":False},{"t":2,"c":True},{"t":4,"c":False}]
        result=analysis._survival(rows,(),"t","c")
        self.assertAlmostEqual(result[0]["survival_without_true_alarm"],2/3)
        self.assertEqual(result[1]["survival_without_true_alarm"],0)


class RetainedRecordInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=Path(__file__).resolve().parents[2]/analysis.SOURCE_RUN
        cls.bank=analysis._RawBank(json.loads((cls.source/"NATIVE_BANK.json").read_text(encoding="utf-8")))

    def test_four_original_fresh_cells_and_rasa_case_detection(self):
        rows=analysis.native_confirmation_rows(json.loads((self.source/"LIVE_POLICY_CONFIRMATION.json").read_text(encoding="utf-8")))
        self.assertEqual(len(rows),4)
        rasa={r["method"]:r for r in rows if r["setting_id"]=="rasa"}
        self.assertEqual(rasa["CG1"]["historical_cases_detected"],1)
        self.assertEqual(rasa["budgeted_retest_all"]["historical_cases_detected"],1)
        self.assertEqual(rasa["CG1"]["revealing_selected_task_pairs"],1)
        self.assertEqual(rasa["budgeted_retest_all"]["revealing_selected_task_pairs"],2)
        self.assertIsNone(rasa["CG1"]["task_recall"])
        self.assertFalse(rasa["CG1"]["task_recall_denominator_borrowed"])

    def test_all_saved_2016_trajectory_counts_and_rates(self):
        paths=sorted((self.source/"evaluation/trajectories").glob("*.json"))
        self.assertEqual(len(paths),2016)
        frames={"primary":0,"secondary_amortization":0}
        for path in paths:
            tr=json.loads(path.read_text(encoding="utf-8")); row=analysis.summarize_existing_trajectory(self.bank,tr)
            frames[row["analysis_frame"]]+=1
            for field,value in tr["metrics"]["totals"].items():
                if field in row:
                    self.assertEqual(row[field],value,(path.name,field))
            self.assertLessEqual(row["detected_unique_defects"],row["reference_revealing_unique_defects"])
            self.assertLessEqual(row["allocated_requests"],row["request_budget"])
            self.assertEqual(len(row["detected_opportunity_ids"]),row["detected_true_regressions"])
            self.assertEqual(len(row["reference_opportunity_ids"]),row["reference_regression_opportunities"])
            if row["selection_times_recognition"] is not None:
                self.assertAlmostEqual(row["selection_times_recognition"],row["task_recall"])
            self.assertEqual(row["operational_alarms"],row["detected_true_regressions"]+row["reference_discordant_alarms"])
        self.assertEqual(frames,{"primary":672,"secondary_amortization":1344})

    def test_all_672_saved_aggregate_cells_match_new_grouping(self):
        summaries=[]
        for path in sorted((self.source/"evaluation/trajectories").glob("*.json")):
            summaries.append(analysis.summarize_existing_trajectory(self.bank,json.loads(path.read_text(encoding="utf-8"))))
        cells=analysis._aggregate(summaries,("analysis_frame","horizon","setting_id","sequence_order","impact_level","checker_level","request_budget","method"))
        checks=analysis.crosscheck_saved_cell_table(self.source/"evaluation/MATCHED_CELLS.csv",cells)
        self.assertEqual(len(checks),672)
        self.assertTrue(all(c["saved_aggregate_table_matches"] for c in checks))
        self.assertTrue(all(c["native_passes"]==[0,1,2] for c in cells))


if __name__=="__main__":
    unittest.main(verbosity=2)
