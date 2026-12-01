"""Recompute finite interaction contrasts from saved summaries, without GZIP/native work."""
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime,timezone
import csv
import json
import hashlib

ROOT=Path(__file__).resolve().parents[3]
PHASE=ROOT/'experiment/comparison_v13_20261201/replay_results'
TABLES=ROOT/'analysis/comparison_v13/interpretation'
CONTEXT=('case_id','codebase','native_pass','frame','budget_level','impact_level','judgment_channel',
         'profile_reuse','endpoint_reuse','mask_seed','ranking_seed','episodes')
METRICS=('detected_true_regressions','reference_discordant_alarms','cost_native_requests')

def rows(path):
    with path.open(newline='',encoding='utf-8') as handle:return list(csv.DictReader(handle))
def require(ok,message):
    if not ok:raise ValueError(message)
def number(row,name):return float(row.get(name) or 0)
def key(row,names):return tuple(row[name] for name in names)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def near(value,wanted):require(abs(float(value)-wanted)<=1e-9*max(1,abs(wanted)),'Interaction numeric difference')
def sign(value):return 'positive' if value>1e-12 else 'negative' if value< -1e-12 else 'zero'

def audit():
    source=rows(PHASE/'TRAJECTORY_METRICS.csv');worlds=defaultdict(dict);channels=defaultdict(dict)
    channel_names=tuple(name for name in CONTEXT if name!='judgment_channel')+('method',)
    for row in source:
        worlds[key(row,CONTEXT)][row['method']]=row
        channels[key(row,channel_names)][row['judgment_channel']]=row
    fixed={};current_feedback={};sign_values=defaultdict(list)
    for ident,methods in worlds.items():
        require(len(methods)==9,'Incomplete fixed-arm comparison')
        item={metric:number(methods['always_combined'],metric)-number(methods['impact_only'],metric)
                      -number(methods['history_only'],metric)+number(methods['cost_only'],metric) for metric in METRICS}
        fixed[ident]=item
        frame=dict(zip(CONTEXT,ident))['frame']
        for metric,value in item.items():sign_values[('I_by_H_',frame,'',metric)].append(value)
    for ident,values in channels.items():
        require(set(values)=={'exact','noisy_current_exact_feedback','noisy_feedback_exact_current','noisy_current_and_feedback'},'Incomplete error-channel comparison')
        item={metric:number(values['noisy_current_and_feedback'],metric)-number(values['noisy_current_exact_feedback'],metric)
                      -number(values['noisy_feedback_exact_current'],metric)+number(values['exact'],metric) for metric in METRICS}
        current_feedback[ident]=item
        context=dict(zip(channel_names,ident))
        for metric,value in item.items():sign_values[('current_by_feedback_',context['frame'],context['method'],metric)].append(value)
    checked={}
    for filename,prefix,expected,fields in [('FIXED_ARM_INTERACTION_CONTRASTS.csv','I_by_H_',fixed,CONTEXT),
                                         ('CURRENT_FEEDBACK_INTERACTION_CONTRASTS.csv','current_by_feedback_',current_feedback,channel_names)]:
        values=rows(PHASE/'analysis'/filename);seen=set()
        for row in values:
            ident=key(row,fields);require(ident in expected and ident not in seen,'Duplicate/unregistered interaction row');seen.add(ident)
            for metric,value in expected[ident].items():near(row[prefix+metric],value)
        require(seen==set(expected),'Missing finite interaction contrast')
        checked[filename]=len(values)
    sign_rows=rows(TABLES/'INTERACTION_SIGN_COUNTS.csv');seen=set()
    for row in sign_rows:
        ident=key(row,('contrast','frame','method','metric'));require(ident in sign_values and ident not in seen,'Duplicate/unregistered interaction sign group');seen.add(ident)
        values=sign_values[ident];tally=Counter(sign(value) for value in values)
        near(row['condition_cells'],len(values));near(row['mean_contrast'],sum(values)/len(values))
        for name in ('positive','zero','negative'):near(row[name],tally[name])
    require(seen==set(sign_values),'Missing positive/zero/negative interaction strata')
    return {'status':'PASS_INDEPENDENT_FINITE_INTERACTION_CSV_RECONSTRUCTION','checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'summary_rows_read':len(source),'contrast_rows_recomputed':checked,'interaction_sign_groups_recomputed':len(sign_rows),
            'source_sha256':{'summary_csv':sha(PHASE/'TRAJECTORY_METRICS.csv'),'independent_auditor':sha(Path(__file__)),
                             **{name:sha(PHASE/'analysis'/name) for name in checked},'INTERACTION_SIGN_COUNTS.csv':sha(TABLES/'INTERACTION_SIGN_COUNTS.csv')},
            'gzip_trajectories_read':False,'reviewer_application_imports_native_or_model_calls':0,
            'scope':'Finite sequential-policy regime contrasts and controlled current/feedback error-channel contrasts. Own acquired histories can differ between policies. No population interaction estimate or natural checker accuracy is inferred.'}

if __name__=='__main__':
    result=audit()
    with Path(__file__).with_name('FINITE_INTERACTIONS_CSV_AUDIT.json').open('x',encoding='utf-8') as handle:
        json.dump(result,handle,indent=2,sort_keys=True);handle.write('\n')
    print(json.dumps(result,indent=2))
