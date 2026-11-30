"""Single-command, stdlib-only reconstruction of the post hoc v10 revision.

python experiment/revision_v10/run_offline_revision.py --outdir experiment/runs/revision_v10_new

This command verifies 2,016 saved v9 replay trajectories, analyzes those existing
records, and executes the bounded offline diagnostic grid. It never launches an
application/model, connects to a network, or invokes a subprocess. A process-wide
audit hook rejects those dispatch paths. An input-bound plan is the first output.
All computed request/time amounts are allocations of saved observations.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import sys
import time


WORKSPACE = Path(__file__).resolve().parents[2]
CODE_FOLDER = Path("experiment/revision_v10")
SOURCE_RUN = Path("experiment/runs/transfer_v9_20261101")
EXPECTED_UNIQUE = 10920
EXPECTED_MEMBERSHIPS = 11976
EXPECTED_ORIGINALS = 2016
_REQUIRED_EXTENSIONS = tuple(f"R{i:02d}" for i in range(1,15))


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("utf-8")).hexdigest()


def file_digest(path):
    value=hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda:handle.read(1024*1024),b""):
            value.update(block)
    return value.hexdigest()


class OfflineDispatchError(RuntimeError):
    pass


class OfflineAuditGuard:
    """Reject socket operations and child-process execution before dispatch."""
    def __init__(self):
        self.attempts=Counter()
        self.installed=False

    @staticmethod
    def blocks(event):
        return (event.startswith("socket.") or event=="subprocess.Popen" or event=="os.system"
                or event.startswith("os.spawn") or event.startswith("os.posix_spawn")
                or event.startswith("os.exec") or event=="pty.spawn")

    def hook(self,event,args):
        if self.blocks(event):
            self.attempts[event]+=1
            raise OfflineDispatchError("Offline-only run rejected dispatch audit event: "+event)

    def install(self):
        if not self.installed:
            sys.addaudithook(self.hook)
            self.installed=True

    def receipt(self):
        return {"installed":self.installed,"blocked_dispatch_attempts":sum(self.attempts.values()),
                "attempts_by_event":dict(sorted(self.attempts.items())),
                "blocked_classes":["all socket audit events, including connection and DNS","subprocess.Popen","os.system","os.spawn/posix_spawn/exec","pty.spawn"]}


def _load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_json(path,value):
    Path(path).write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")


def _csv_value(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")) if isinstance(value,(list,dict,tuple)) else value


def write_csv(path,rows):
    rows=list(rows)
    fields=list(dict.fromkeys(k for row in rows for k in row if not k.startswith("_")))
    with Path(path).open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=fields)
        writer.writeheader()
        writer.writerows({k:_csv_value(row.get(k)) for k in fields} for row in rows)


def collect_grid(engine,bank,protocol):
    configurations={}
    memberships=[]
    seen_memberships=set()
    for member in engine.iter_extension_configs(bank,protocol):
        extension,config=member["extension_id"],member["config"]
        cid=canonical_digest(config)
        if cid in configurations and configurations[cid]["config"]!=config:
            raise ValueError("Canonical configuration digest collision")
        configurations.setdefault(cid,{"config":config,"extension_ids":set()})["extension_ids"].add(extension)
        pair=(extension,cid)
        if pair in seen_memberships:
            raise ValueError("An extension repeats the same canonical configuration")
        seen_memberships.add(pair)
        memberships.append({"extension_id":extension,"configuration_id":cid})
    manifest=engine.config_manifest(bank,protocol)
    expected_digest=canonical_digest([configurations[cid]["config"] for cid in sorted(configurations)])
    if (manifest["unique_configurations"]!=len(configurations)
            or manifest["total_extension_memberships"]!=len(memberships)
            or manifest["configurations_sha256"]!=expected_digest):
        raise ValueError("Config generator and manifest disagree")
    if len(configurations)!=EXPECTED_UNIQUE or len(memberships)!=EXPECTED_MEMBERSHIPS:
        raise ValueError(f"Frozen grid expected {EXPECTED_UNIQUE}/{EXPECTED_MEMBERSHIPS}, got {len(configurations)}/{len(memberships)}")
    if set(manifest["extension_memberships"])!=set(_REQUIRED_EXTENSIONS):
        raise ValueError("Grid does not cover all R01--R14 extensions")
    return configurations,memberships,manifest


def input_bindings(workspace):
    workspace=Path(workspace)
    paths=list((workspace/CODE_FOLDER).glob("*.py"))
    paths+=list((workspace/CODE_FOLDER).glob("*DESIGN.json"))
    paths += [workspace/"experiment/validation_v7/guidance/policy.py",
              workspace/"experiment/transfer_v9/design/replay.py",
              workspace/SOURCE_RUN/"NATIVE_BANK.json",workspace/SOURCE_RUN/"PROTOCOL.json",
              workspace/SOURCE_RUN/"LIVE_POLICY_CONFIRMATION.json",
              workspace/SOURCE_RUN/"evaluation/MATCHED_CELLS.csv"]
    originals=sorted((workspace/SOURCE_RUN/"evaluation/trajectories").glob("*.json"))
    if len(originals)!=EXPECTED_ORIGINALS:
        raise ValueError(f"Expected exactly {EXPECTED_ORIGINALS} saved original trajectory files")
    paths+=originals
    return {path.relative_to(workspace).as_posix():file_digest(path) for path in sorted(set(paths))}


def quantile(values,fraction):
    values=sorted(values)
    if not values:return None
    location=(len(values)-1)*fraction
    low=int(location); high=min(low+1,len(values)-1)
    return values[low]+(values[high]-values[low])*(location-low)


def distribution(values):
    values=list(values)
    return {"n":len(values),"negative":sum(v<0 for v in values),"zero":sum(v==0 for v in values),
            "positive":sum(v>0 for v in values),"minimum":min(values) if values else None,
            "q25":quantile(values,.25),"median":quantile(values,.5),"q75":quantile(values,.75),
            "maximum":max(values) if values else None,"mean":statistics.fmean(values) if values else None}


def _public_row(row,analysis):
    return {k:v for k,v in row.items() if k not in analysis.SET_FIELDS and not k.startswith("_")}


def _context(row,omit=()):
    names=("setting_id","sequence_order","native_pass","request_budget","recognition_mode","history_mode")
    return tuple(row.get(k) for k in names if k not in omit)


def _difference(alternative,baseline):
    fields=("detected_true_regressions","selected_true_regressions","reference_discordant_alarms",
            "allocated_requests","profile_requests","selected_requests","detected_unique_defects",
            "recorded_native_seconds","recorded_allocated_component_seconds")
    result={"baseline_method":baseline["method"],"alternative_method":alternative["method"],
            "baseline_configuration_id":baseline["configuration_id"],"alternative_configuration_id":alternative["configuration_id"]}
    for field in fields:
        if field in alternative and field in baseline:
            result["baseline_"+field]=baseline[field]
            result["alternative_"+field]=alternative[field]
            result["delta_"+field]=alternative[field]-baseline[field]
    return result


def extension_cells(rows,configurations,analysis):
    groups=defaultdict(list)
    configs={}
    for row in rows:
        config=configurations[row["configuration_id"]]["config"]
        without_pass={k:v for k,v in config.items() if k!="native_pass"}
        group_id=canonical_digest(without_pass)
        configs[group_id]=without_pass
        for extension in configurations[row["configuration_id"]]["extension_ids"]:
            groups[(extension,group_id)].append(row)
    result=[]
    for (extension,group_id),items in sorted(groups.items()):
        aggregate=analysis._aggregate(items,())[0]
        native_budgets=sorted({item.get("duration_budget") for item in items if item.get("duration_budget") is not None})
        result.append({"extension_id":extension,"config_group_id":group_id,**configs[group_id],
            **_public_row(aggregate,analysis),"recorded_allocated_component_seconds":sum(r["recorded_allocated_component_seconds"] for r in items),
            "ever_union_reference_revealing_defects_in_cell":aggregate["reference_revealing_unique_defects"],
            "ever_union_detected_defects_in_cell":aggregate["detected_unique_defects"],
            "defect_trajectory_instance_recall":analysis.ratio(aggregate["detected_defect_trajectory_instances"],aggregate["reference_defect_trajectory_instances"]),
            "mean_trajectory_unique_defect_recall":statistics.fmean(r["unique_defect_recall"] for r in items if r["unique_defect_recall"] is not None) if any(r["unique_defect_recall"] is not None for r in items) else None,
            "native_passes_in_cell":sorted({item["native_pass"] for item in items}),
            "configurations_in_cell":len(items),"duration_budgets_in_cell":native_budgets,
            "aggregation_scope":"Exact canonical input config except native_pass; R14 pass-derived duration budgets may keep cells separate",
            "unique_defect_scope":"ever detected union within this cell; trajectory-instance counts are separately reported"})
    return result


def channel_decomposition(rows,configurations):
    groups=defaultdict(dict)
    contexts={}
    for row in rows:
        if "R01" not in configurations[row["configuration_id"]]["extension_ids"]:continue
        raw=configurations[row["configuration_id"]]["config"]
        context={k:v for k,v in raw.items() if k not in ("recognition_mode","history_mode")}
        key=canonical_digest(context)
        channel=(row["recognition_mode"],row["history_mode"])
        if channel in groups[key]:raise ValueError("R01 duplicate matched channel")
        groups[key][channel]=row;contexts[key]=context
    result=[]
    for key,channels in sorted(groups.items()):
        if set(channels)!={("exact","exact"),("perturbed","exact"),("exact","perturbed"),("perturbed","perturbed")}:
            raise ValueError("R01 incomplete four-channel group")
        control=channels["exact","exact"];recognition=channels["perturbed","exact"]
        feedback=channels["exact","perturbed"];both=channels["perturbed","perturbed"]
        if (control["selected_task_order_sha256"]!=recognition["selected_task_order_sha256"]
                or feedback["selected_task_order_sha256"]!=both["selected_task_order_sha256"]):
            raise ValueError("R01 recognition-only perturbation changed selection")
        out={"matched_context_id":key,**contexts[key],"recognition_only_preserves_selection":True,
             "interpretation":"Finite matched-mask diagnostic channel intervention on retained outcomes; not new native validation"}
        for metric in ("detected_true_regressions","selected_true_regressions","reference_discordant_alarms","allocated_requests","false_historical_positive_events","missed_selected_historical_positive_events"):
            values=(control[metric],recognition[metric],feedback[metric],both[metric])
            for label,value in zip(("control_exact_exact","recognition_only","feedback_only","both_perturbed"),values):out[label+"_"+metric]=value
            out["recognition_only_delta_"+metric]=values[1]-values[0]
            out["feedback_only_delta_"+metric]=values[2]-values[0]
            out["combined_delta_"+metric]=values[3]-values[0]
            out["channel_interaction_"+metric]=values[3]-values[1]-values[2]+values[0]
        result.append(out)
    return result


def baseline_comparisons(rows,configurations):
    originals={(_context(row),row["method"]):row for row in rows if "R01" in configurations[row["configuration_id"]]["extension_ids"]}
    profile_free=[];local=[]
    paid_local={_context(row):row for row in rows if row["method"]=="CG1" and "R07" in configurations[row["configuration_id"]]["extension_ids"]}
    for row in rows:
        memberships=configurations[row["configuration_id"]]["extension_ids"]
        if row["method"] in ("profile_free_history","recent_failure_first","local_compatible_history","recency_weighted_history") and memberships.intersection(("R05","R06","R07","R08")):
            for method in ("history_only","CG1","budgeted_retest_all"):
                baseline=originals.get((_context(row),method))
                if baseline is None:raise ValueError("Missing paid original comparator for profile-free method")
                profile_free.append({**{k:row.get(k) for k in ("setting_id","sequence_order","native_pass","request_budget","recognition_mode","history_mode")},
                    "extension_memberships":sorted(memberships.intersection(("R05","R06","R07","R08"))),
                    **_difference(row,baseline),"interpretation":"Complete end-to-end policies; profiling/impact/ranking differences are not isolated gate effects"})
        if row["method"]=="CG1_local" and "R07" in memberships:
            baseline=paid_local[_context(row)]
            local.append({**{k:row.get(k) for k in ("setting_id","sequence_order","native_pass","request_budget","recognition_mode","history_mode")},
                **_difference(row,baseline),"interpretation":"Exploratory paid local-versus-global history gate, with matched acquisition, impact, budget, and masks"})
    return profile_free,local


def mask_interactions(rows,configurations):
    groups=defaultdict(dict)
    for row in rows:
        if "R04" not in configurations[row["configuration_id"]]["extension_ids"]:continue
        context={k:row[k] for k in ("setting_id","sequence_order","request_budget","judgment_probability","omission_probability","mask_seed")}
        key=tuple(context.items())
        groups[key].setdefault(row["method"],[]).append(row)
    interactions=[]
    for context,methods in sorted(groups.items()):
        if not {"cost_only","impact_only","history_only","always_combined"}<=set(methods):raise ValueError("R04 missing fixed arm")
        row=dict(context)
        for method,items in methods.items():
            if sorted(r["native_pass"] for r in items)!=[0,1,2]:raise ValueError("R04 arm/mask does not contain three recorded passes")
        for metric in ("detected_true_regressions","reference_discordant_alarms","allocated_requests"):
            value={m:sum(r[metric] for r in items) for m,items in methods.items()}
            row["I_by_H_contrast_"+metric]=value["always_combined"]-value["impact_only"]-value["history_only"]+value["cost_only"]
        row["native_passes_per_mask"]=3
        interactions.append(row)
    distributions=[]
    strata=defaultdict(list)
    for row in interactions:
        key=tuple((k,v) for k,v in row.items() if k in ("setting_id","sequence_order","request_budget","judgment_probability","omission_probability"))
        strata[key].append(row)
    for context,items in sorted(strata.items()):
        if len(items)!=20:raise ValueError("R04 distribution does not contain 20 masks")
        for metric in ("detected_true_regressions","reference_discordant_alarms","allocated_requests"):
            distributions.append({**dict(context),"metric":metric,**distribution(r["I_by_H_contrast_"+metric] for r in items),
                "interpretation":"20 authored mask realizations, each summing three retained passes; not independent defects"})
    return interactions,distributions


def resource_comparisons(rows,configurations):
    resource=[];comparisons=[]
    for extension in (f"R{i:02d}" for i in range(9,15)):
        members=[row for row in rows if extension in configurations[row["configuration_id"]]["extension_ids"]]
        resource.extend({"extension_id":extension,**row} for row in members)
        groups=defaultdict(list)
        altered={"R09":("cache_old_endpoints",),"R10":("allocation_policy",),"R11":("profile_intensity",),
                 "R12":("ranking_seed",),"R13":("reuse_policy",),"R14":("method","profile_intensity")}[extension]
        for row in members:
            # Use all resolved identity dimensions. This never matches across
            # seeds, recognition/feedback channels, omissions or reuse policies.
            identity=row["_identity"]
            key=canonical_digest({k:v for k,v in identity.items() if k not in altered})
            groups[key].append(row)
        for group_id,items in sorted(groups.items()):
            if extension=="R09":baseline=next((r for r in items if not r["cache_old_endpoints"]),None)
            elif extension=="R10":baseline=next((r for r in items if r["allocation_policy"]=="uniform"),None)
            elif extension=="R11":baseline=next((r for r in items if r["profile_intensity"]==3),None)
            elif extension=="R12":baseline=next((r for r in items if r["ranking_seed"]==2026110109),None)
            elif extension=="R13":baseline=next((r for r in items if r["reuse_policy"]=="always"),None)
            else:baseline=next((r for r in items if r["method"]=="budgeted_retest_all"),None)
            if baseline is None:continue
            for row in items:
                if row["configuration_id"]==baseline["configuration_id"]:continue
                comparisons.append({"extension_id":extension,"matched_group_id":group_id,
                    **{k:row.get(k) for k in ("setting_id","sequence_order","native_pass","request_budget","recognition_mode","history_mode","budget_kind","duration_budget")},
                    "intervention_fields":list(altered),"baseline_intervention":{k:baseline.get(k) for k in altered},
                    "alternative_intervention":{k:row.get(k) for k in altered},**_difference(row,baseline),
                    "duration_scope":"Sum of saved exclusive components; never actual online wall time"})
    return resource,comparisons


def _summary_deltas(rows,keys):
    groups=defaultdict(list)
    for row in rows:groups[tuple(row.get(k) for k in keys)].append(row)
    output=[]
    for key,items in sorted(groups.items(),key=lambda kv:str(kv[0])):
        result={**dict(zip(keys,key)),"matched_comparisons":len(items)}
        for metric in ("detected_true_regressions","allocated_requests","reference_discordant_alarms","detected_unique_defects","recorded_allocated_component_seconds"):
            field="delta_"+metric
            values=[row[field] for row in items if field in row]
            if values:
                result[field+"_sum"]=sum(values)
                for name,value in distribution(values).items():result[field+"_"+name]=value
        output.append(result)
    return output


def _channel_summary(rows):
    groups=defaultdict(list)
    for row in rows:groups[row["method"]].append(row)
    output=[]
    for method,items in sorted(groups.items()):
        result={"method":method,"matched_contexts":len(items)}
        for field in items[0]:
            if field.endswith(("detected_true_regressions","selected_true_regressions","reference_discordant_alarms","allocated_requests")):
                result[field+"_sum"]=sum(row[field] for row in items)
        for effect in ("recognition_only","feedback_only","combined"):
            for name,value in distribution(r[effect+"_delta_detected_true_regressions"] for r in items).items():
                result[effect+"_detection_delta_"+name]=value
        output.append(result)
    return output


def _duration_fraction(bank,engine,row):
    if row.get("budget_kind")!="recorded_duration":return None
    setting=bank.settings[row["setting_id"]]
    setup=setting.get("common_setup_seconds",0.0)
    full=0.0
    for ep in engine.v9.sequence_episodes(row["sequence_order"]):
        case_id=setting["case_ids"][ep["case_key"]]
        for task in setting["task_ids"]:
            for state in (ep["old_state"],ep["new_state"]):
                record=bank.record(row["setting_id"],case_id,state,task,row["native_pass"])
                full+=record["elapsed_seconds"]+record["checker_seconds"]
    return round((row["duration_budget"]-setup)/full,12)


def run_revision(workspace,outdir):
    workspace,outdir=Path(workspace).resolve(),Path(outdir).resolve()
    if outdir.exists() and any(outdir.iterdir()):
        raise ValueError("Output directory must be new or empty; choose a fresh --outdir")
    if outdir==workspace or (workspace/CODE_FOLDER)==outdir or (workspace/CODE_FOLDER) in outdir.parents:
        raise ValueError("Output directory cannot contain or be inside revision source code")
    original=workspace/SOURCE_RUN
    if outdir==original or original in outdir.parents:
        raise ValueError("Output directory cannot be inside the immutable original run")
    guard=OfflineAuditGuard();guard.install()
    engine=_load_module("v10_revision_engine",workspace/CODE_FOLDER/"replay_extensions.py")
    analysis=_load_module("v10_original_analysis",workspace/CODE_FOLDER/"original_analysis.py")
    bank,protocol,guidance=engine.load_inputs(workspace)
    configurations,memberships,manifest=collect_grid(engine,bank,protocol)
    bindings=input_bindings(workspace)
    plan={"schema_version":"v10-offline-reanalysis-plan-1","status":"POST_HOC_DIAGNOSTIC_PLAN_BOUND_BEFORE_ANY_RESULT_OUTPUT",
        "written_at_utc":datetime.now(timezone.utc).isoformat(),"input_bindings":bindings,
        "input_bindings_sha256":canonical_digest(bindings),"grid":manifest,
        "canonicalization":"sha256 of sorted-key compact ASCII JSON; config digest retains explicitly provided defaults",
        "raw_config_identity_notice":"Distinct raw canonical configs may resolve to the same engine identity when explicit defaults are present; both IDs and an alias ledger are reported",
        "original_saved_trajectories":EXPECTED_ORIGINALS,"new_unique_configurations":len(configurations),
        "extension_memberships":len(memberships),"execution_order":["verify all original saved equivalence","analyze original records","stream unique extension configurations"],
        "scope":"Existing finite recorded outcomes and costs only; no native/model executions or new independent defects",
        "guard":guard.receipt(),"profiling_intensity_scope":"First m retained old observations, m<=3; no new profiling observations",
        "aggregation":"Exact raw config except native_pass within each extension; union unique defects and defect-trajectory instances separately",
        "r14_aggregation_notice":"Pass-derived absolute duration budgets can keep exact cells separate; fraction-normalized resource table also provided",
        "overwrite_policy":"Refuse any nonempty output directory"}
    outdir.mkdir(parents=True,exist_ok=True)
    _write_json(outdir/"REANALYSIS_PLAN.json",plan)
    started=time.perf_counter()
    try:
        print(f"Plan frozen: {EXPECTED_ORIGINALS} saved originals; {len(configurations)} unique offline configs; {len(memberships)} R memberships",flush=True)
        original_runner=engine.run_trajectory
        verified=0
        def verification_runner(*args,**kwargs):
            nonlocal verified
            result=original_runner(*args,**kwargs);verified+=1
            if verified%500==0:print(f"Original equivalence: {verified}/{EXPECTED_ORIGINALS}",flush=True)
            return result
        engine.run_trajectory=verification_runner
        try:verification=engine.verify_original_saved(bank,protocol,guidance,workspace/SOURCE_RUN/"evaluation")
        finally:engine.run_trajectory=original_runner
        if verification["trajectories_checked"]!=EXPECTED_ORIGINALS:raise ValueError("Original equivalence coverage is incomplete")
        _write_json(outdir/"ORIGINAL_EQUIVALENCE.json",verification)
        print("Original equivalence PASS: 2016/2016; analyzing saved original records",flush=True)
        old_findings=analysis.analyze_original(workspace,outdir/"original_saved_analysis")
        write_csv(outdir/"EXTENSION_MEMBERSHIPS.csv",memberships)
        rows=[];writer=None
        with (outdir/"EXTENSION_TRAJECTORY_METRICS.csv").open("w",encoding="utf-8",newline="") as handle:
            for ordinal,cid in enumerate(sorted(configurations),1):
                member=configurations[cid]
                tr=engine.run_trajectory(bank,protocol,guidance,**member["config"])
                row=analysis.summarize_existing_trajectory(bank,tr)
                # Full normalized identity is retained internally for matching;
                # config membership/dedup follows exact generator input bytes.
                row["_identity"]=dict(tr["identity"])
                row["normalized_engine_identity_id"]=canonical_digest(tr["identity"])
                row["configuration_id"]=cid
                row["extension_ids"]=sorted(member["extension_ids"])
                row["recorded_allocated_component_seconds"]=tr["final_costs"]["total_allocated_wall_seconds"]
                row["recorded_duration_budget_fraction"]=_duration_fraction(bank,engine,row)
                row["selected_task_order_sha256"]=canonical_digest([[p["receipt"]["task_id"] for p in ep["selected_pairs"]] for ep in tr["episodes"]])
                row["controller_cpu_measured"]=False
                row["duration_scope"]="Recorded exclusive component allocation; not measured online wall time"
                # Opportunity sets can be large. Retain only four-case sets in
                # memory for ever-union metrics; save no trajectory trace.
                for field in ("reference_opportunity_ids","detected_opportunity_ids"):row.pop(field,None)
                public=_public_row(row,analysis)
                if writer is None:
                    writer=csv.DictWriter(handle,fieldnames=list(public));writer.writeheader()
                writer.writerow({k:_csv_value(public.get(k)) for k in writer.fieldnames})
                rows.append(row)
                if ordinal%500==0 or ordinal==len(configurations):
                    handle.flush();print(f"Offline extension configs: {ordinal}/{len(configurations)}; native/model calls 0",flush=True)
                del tr
        cells=extension_cells(rows,configurations,analysis)
        write_csv(outdir/"EXTENSION_CELL_METRICS.csv",cells)
        identity_groups=defaultdict(list)
        for row in rows:identity_groups[row["normalized_engine_identity_id"]].append(row)
        aliases=[{"normalized_engine_identity_id":identity_id,"raw_canonical_config_count":len(items),
                  "raw_configuration_ids":sorted(r["configuration_id"] for r in items),
                  "extension_memberships":sorted(set().union(*(configurations[r["configuration_id"]]["extension_ids"] for r in items))),
                  "scope":"Explicit-default input aliases; same normalized engine policy identity, not independent evidence"}
                 for identity_id,items in sorted(identity_groups.items()) if len(items)>1]
        write_csv(outdir/"NORMALIZED_IDENTITY_ALIASES.csv",aliases)
        channels=channel_decomposition(rows,configurations)
        write_csv(outdir/"ERROR_CHANNEL_DECOMPOSITION.csv",channels)
        channel_summary=_channel_summary(channels)
        write_csv(outdir/"ERROR_CHANNEL_SUMMARY.csv",channel_summary)
        profile_free,local=baseline_comparisons(rows,configurations)
        write_csv(outdir/"PROFILE_FREE_BASELINES.csv",profile_free)
        write_csv(outdir/"R07_PAID_LOCAL_GATE_COMPARISONS.csv",local)
        mask_rows,mask_distributions=mask_interactions(rows,configurations)
        write_csv(outdir/"R04_MASK_INTERACTIONS.csv",mask_rows)
        write_csv(outdir/"R04_MASK_INTERACTION_DISTRIBUTIONS.csv",mask_distributions)
        resources,resource_pairs=resource_comparisons(rows,configurations)
        write_csv(outdir/"RESOURCE_SENSITIVITIES_R09_R14.csv",[_public_row(row,analysis) for row in resources])
        write_csv(outdir/"RESOURCE_MATCHED_COMPARISONS.csv",resource_pairs)
        for extension in _REQUIRED_EXTENSIONS:
            members=[_public_row(row,analysis) for row in rows if extension in configurations[row["configuration_id"]]["extension_ids"]]
            write_csv(outdir/(extension+"_METRICS.csv"),members)
        # Rate counts are not independent physical samples: several extension
        # memberships and mask worlds deliberately reuse the same observations.
        realization_keys=("setting_id","method","judgment_probability","omission_probability")
        realized=analysis._aggregate([row for row in rows if configurations[row["configuration_id"]]["extension_ids"].intersection(("R02","R03","R04"))],realization_keys)
        write_csv(outdir/"PERTURBATION_REALIZATION_SUMMARY.csv",[_public_row(r,analysis) for r in realized])
        r14=[row for row in rows if "R14" in configurations[row["configuration_id"]]["extension_ids"]]
        r14_groups=defaultdict(list)
        for row in r14:r14_groups[(row["setting_id"],row["sequence_order"],row["method"],row["recorded_duration_budget_fraction"])].append(row)
        r14_summary=[]
        for key,items in sorted(r14_groups.items()):
            aggregate=analysis._aggregate(items,())[0]
            r14_summary.append({"setting_id":key[0],"sequence_order":key[1],"method":key[2],"recorded_duration_budget_fraction":key[3],
                **_public_row(aggregate,analysis),"native_passes":sorted(r["native_pass"] for r in items),
                "pass_specific_duration_budgets":[r["duration_budget"] for r in sorted(items,key=lambda r:r["native_pass"])],
                "recorded_allocated_component_seconds":sum(r["recorded_allocated_component_seconds"] for r in items),
                "scope":"Ratio-normalized idealized recorded-duration allowance; no online deadline behavior"})
        write_csv(outdir/"R14_RATIO_NORMALIZED_CELLS.csv",r14_summary)
        if guard.receipt()["blocked_dispatch_attempts"]:raise ValueError("Audit guard recorded a prohibited dispatch attempt")
        final_bindings=input_bindings(workspace)
        if final_bindings!=bindings:raise ValueError("Bound code/design/original input bytes changed during reanalysis")
        counts=Counter(extension for row in rows for extension in configurations[row["configuration_id"]]["extension_ids"])
        if dict(sorted(counts.items()))!=manifest["extension_memberships"]:raise ValueError("Executed membership coverage differs from plan")
        findings={"schema_version":"v10-offline-revision-findings-1","status":"COMPLETE_OFFLINE_RECORDED_OUTCOME_REANALYSIS",
            "original_saved_trajectories_analyzed":EXPECTED_ORIGINALS,"original_equivalence":verification,
            "new_unique_offline_trajectories":len(rows),"total_extension_memberships":len(memberships),
            "new_unique_offline_trajectories_counting_unit":"Exact raw canonical input-config executions, including explicit-default aliases",
            "distinct_normalized_engine_identities":len(identity_groups),
            "explicit_default_alias_config_executions":len(rows)-len(identity_groups),
            "extension_memberships":dict(sorted(counts.items())),"grid_sha256":manifest["configurations_sha256"],
            "plan_input_bindings_sha256":plan["input_bindings_sha256"],"input_bytes_unchanged":True,
            "new_native_requests":0,"new_model_calls":0,"guard":guard.receipt(),
            "original_primary_seven_method_table":old_findings["primary_method_summaries"],
            "original_four_fresh_cells":old_findings["native_confirmation"],
            "R01_channel_decomposition_summary":channel_summary,
            "R07_paid_local_gate_summary":_summary_deltas(local,("recognition_mode","history_mode")),
            "profile_free_policy_summary":_summary_deltas(profile_free,("alternative_method","baseline_method","recognition_mode","history_mode")),
            "resource_sensitivity_summary":_summary_deltas(resource_pairs,("extension_id",)),
            "R04_distribution_rows":len(mask_distributions),"R04_twenty_mask_pooled_pass_worlds":len(mask_rows),
            "undefined_ratio_convention":"JSON null / blank CSV; cost remains reported when detection is zero",
            "unique_defect_convention":"ever-union within declared cell separately from reference/detected defect-trajectory instances; no new faults",
            "limitations":["Four upstream cases and fixed eight-task catalogs are unchanged.",
                "Raw canonical config counts retain explicit-default aliases; the separate normalized-identity count does not treat these aliases as distinct worlds.",
                "Every extension is a post hoc finite diagnostic, not prospective native validation or an independent replication.",
                "Error probabilities, mask seeds, allocation rules and the local history rule are authored interventions.",
                "Native request allocations are counterfactual recorded observations, never additional physical requests.",
                "Recorded native/checker/feature/setup duration sums are not observed online wall time, deadlines or performance.",
                "Cached endpoints require exact state/task/pass/output identity and exact judgment; the initial cache is empty.",
                "Profile reuse sensitivities revisit the same three saved states, not new independent maintenance states.",
                "Mask distributions and repeated passes do not increase the number of independent upstream defects.",
                "A07 overlap and original A11 associations remain descriptive; R01 separates channels only within the finite offline design."],
            "runtime_receipt_seconds":time.perf_counter()-started,
            "determinism_notice":"Runtime receipt/written_at timestamps are non-scientific bookkeeping; canonical input/config hashes exclude them"}
        outputs={p.relative_to(outdir).as_posix():{"sha256":file_digest(p),"bytes":p.stat().st_size} for p in sorted(outdir.rglob("*")) if p.is_file() and p.name not in ("FINDINGS.json","RUN_RECEIPT.json")}
        findings["outputs"]=outputs
        _write_json(outdir/"FINDINGS.json",findings)
        _write_json(outdir/"RUN_RECEIPT.json",{"status":"COMPLETE","original_saved_trajectories":EXPECTED_ORIGINALS,
            "new_unique_offline_trajectories":len(rows),"extension_memberships":len(memberships),
            "distinct_normalized_engine_identities":len(identity_groups),
            "explicit_default_alias_config_executions":len(rows)-len(identity_groups),
            "new_native_requests":0,"new_model_calls":0,"guard":guard.receipt(),
            "findings_sha256":file_digest(outdir/"FINDINGS.json"),"input_bindings_sha256":plan["input_bindings_sha256"]})
        print(f"COMPLETE: original {EXPECTED_ORIGINALS}, new unique {len(rows)}, memberships {len(memberships)}, native/model 0, blocked attempts 0",flush=True)
        return findings
    except BaseException as error:
        _write_json(outdir/"RUN_FAILURE.json",{"status":"INCOMPLETE","error_type":type(error).__name__,
            "error":str(error),"guard":guard.receipt(),"new_native_requests":0,"new_model_calls":0})
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=WORKSPACE)
    parser.add_argument("--outdir",type=Path,required=True,help="Fresh output directory; nonempty directories are refused")
    args=parser.parse_args()
    run_revision(args.workspace,args.outdir)


if __name__=="__main__":main()
