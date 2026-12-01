"""Independent arithmetic audit of saved three-granularity interpretation CSVs.

This reads only the summary CSV and small interpretation tables; no trajectory
GZIP, application import, timing measurement or native/model execution occurs.
"""
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import hashlib
import json
import argparse

WORKSPACE=Path(__file__).resolve().parents[3]
PHASE=WORKSPACE/'experiment/comparison_v13_20261201'
TABLES=WORKSPACE/'analysis/comparison_v13/interpretation'
CONTEXT=('case_id','codebase','native_pass','frame','budget_level','impact_level','judgment_channel',
         'profile_reuse','endpoint_reuse','mask_seed','ranking_seed','episodes')
CONDITION=tuple(name for name in CONTEXT if name not in ('case_id','codebase','native_pass'))
LEVELS={'pair':'detected_true_regressions','introduction':'detected_fault_introductions','case_once':'distinct_case_detected'}


def require(value,message):
    if not value:raise ValueError(message)
def read_csv(path):
    with path.open(newline='',encoding='utf-8') as handle:return list(csv.DictReader(handle))
def number(row,key):return float(row.get(key) or 0)
def sign(value):return 'win' if value>1e-12 else 'loss' if value< -1e-12 else 'tie'
def average(values):return sum(values)/len(values)
def near(value,expected,name):require(abs(float(value)-expected)<=1e-8*max(1,abs(expected)),'Table arithmetic differs: '+name)
def resource(row):return number(row,'cost_native_requests' if row['frame']=='requests' else 'cost_budget_charged_seconds')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def key(row,fields):return tuple(row[name] for name in fields)


def audit():
    source=PHASE/'replay_results/TRAJECTORY_METRICS.csv'
    rows=read_csv(source);worlds=defaultdict(dict)
    for row in rows:
        world=key(row,CONTEXT);require(row['method'] not in worlds[world],'Duplicate summary cell')
        worlds[world][row['method']]=row
        require(row['fresh_native_bridge']=='False','Unexpected fresh row in recorded comparison')
    require(len(rows)==46656 and len(worlds)==5184,'Wrong summary coverage')
    require(all(len(methods)==9 for methods in worlds.values()),'Incomplete matched nine-method world')
    expected={};cases=defaultdict(list);conditions=defaultdict(lambda:defaultdict(list));pareto=defaultdict(Counter)
    strata=defaultdict(list)
    for world,methods in worlds.items():
        context=dict(zip(CONTEXT,world));a=methods['CG1']
        for baseline,b in methods.items():
            if baseline=='CG1':continue
            item={label+'_delta':number(a,metric)-number(b,metric) for label,metric in LEVELS.items()}
            item.update(alarm_delta=number(a,'reference_discordant_alarms')-number(b,'reference_discordant_alarms'),
                        native_request_delta=number(a,'cost_native_requests')-number(b,'cost_native_requests'),
                        frame_resource_delta=resource(a)-resource(b))
            vector=(item['introduction_delta'],-item['alarm_delta'],-item['frame_resource_delta'])
            if all(x>=-1e-12 for x in vector) and any(x>1e-12 for x in vector):item['pareto']='CG1_dominates'
            elif all(x<=1e-12 for x in vector) and any(x< -1e-12 for x in vector):item['pareto']='baseline_dominates'
            elif all(abs(x)<=1e-12 for x in vector):item['pareto']='identical'
            else:item['pareto']='tradeoff'
            expected[(*world,baseline)]=item
            case=(context['case_id'],context['codebase'],context['frame'],baseline)
            cases[case].append(item);pareto[case][item['pareto']]+=1
            conditions[tuple(context[name] for name in CONDITION)+(baseline,)][context['case_id']].append(item)
            strata[(context['frame'],baseline,context['profile_reuse'],context['endpoint_reuse'])].append(item)
    matched=read_csv(TABLES/'MATCHED_OUTCOMES_ALL_THREE_LEVELS.csv');seen=set()
    for row in matched:
        ident=(*key(row,CONTEXT),row['baseline']);require(ident not in seen and ident in expected,'Unregistered/duplicate companion world');seen.add(ident)
        item=expected[ident]
        for name,value in item.items():
            if name=='pareto':require(row[name]==value,'Wrong dominance category')
            else:near(row[name],value,name)
        for label in LEVELS:require(row[label+'_outcome']==sign(item[label+'_delta']),'Wrong world outcome sign')
    require(seen==set(expected),'Missing matched companion worlds')
    companion_cases=read_csv(TABLES/'CASE_COMPARISONS_ALL_THREE_LEVELS.csv');seen=set();wtl=defaultdict(Counter)
    for row in companion_cases:
        ident=key(row,('case_id','codebase','frame','baseline'));require(ident not in seen and ident in cases,'Duplicate/unknown case companion');seen.add(ident)
        values=cases[ident];near(row['matched_worlds'],len(values),'matched case worlds')
        for label in LEVELS:
            delta=average([item[label+'_delta'] for item in values]);tally=Counter(sign(item[label+'_delta']) for item in values)
            near(row[label+'_mean_delta'],delta,label+' case mean')
            require(row[label+'_case_mean_outcome']==sign(delta),'Wrong case mean outcome')
            for suffix,outcome in [('wins','win'),('ties','tie'),('losses','loss')]:near(row[label+'_world_'+suffix],tally[outcome],label+' world count')
            wtl[(row['frame'],row['baseline'],label)][sign(delta)]+=1
        for name in ('alarm_delta','native_request_delta','frame_resource_delta'):near(row[name+'_mean'],average([item[name] for item in values]),name)
    require(seen==set(cases),'Missing case companions')
    wtl_rows=read_csv(TABLES/'WTL_BY_CASE_ALL_THREE_LEVELS.csv');seen=set()
    for row in wtl_rows:
        ident=key(row,('frame','baseline','outcome_level'));require(ident not in seen and ident in wtl,'Duplicate/unknown WTL row');seen.add(ident)
        for suffix,outcome in [('wins','win'),('ties','tie'),('losses','loss')]:near(row['case_'+suffix],wtl[ident][outcome],'case WTL')
        near(row['distinct_case_count'],6,'WTL independent cases')
    require(seen==set(wtl),'Missing WTL granularity')
    conditional=read_csv(TABLES/'CONDITIONAL_WTL_ALL_THREE_LEVELS.csv');seen=set()
    for row in conditional:
        ident=(*key(row,CONDITION),row['baseline']);require(ident not in seen and ident in conditions,'Duplicate/unknown conditional companion');seen.add(ident)
        bycase=conditions[ident];near(row['distinct_cases'],len(bycase),'conditional independent cases')
        require(len(bycase)==6 and all(len(items)==3 for items in bycase.values()),'Conditional aggregation must average three passes within each of six cases')
        for label in LEVELS:
            deltas=[average([item[label+'_delta'] for item in values]) for values in bycase.values()]
            near(row[label+'_mean_case_delta'],average(deltas),label+' equal-case condition mean')
            tally=Counter(sign(value) for value in deltas)
            for suffix,outcome in [('wins','win'),('ties','tie'),('losses','loss')]:near(row[label+'_case_'+suffix],tally[outcome],label+' conditional WTL')
    require(seen==set(conditions),'Missing registered condition groups')
    pareto_rows=read_csv(TABLES/'PARETO_INTRODUCTION_ALARM_RESOURCE.csv');seen=set()
    for row in pareto_rows:
        ident=key(row,('case_id','codebase','frame','baseline'));require(ident not in seen and ident in pareto,'Duplicate/unknown resource dominance row');seen.add(ident)
        for name in ('CG1_dominates','baseline_dominates','tradeoff','identical'):near(row[name+'_worlds'],pareto[ident][name],'joint introduction/alarm/resource category')
    require(seen==set(pareto),'Missing resource dominance case')
    sizes={case['case_id']:len(case['task_ids']) for case in json.loads((PHASE/'NATIVE_BANK.json').read_text())['cases']}
    anchors=defaultdict(list)
    for row in rows:
        if (row['impact_level'],row['judgment_channel'],row['profile_reuse'],row['endpoint_reuse'])==('observed_native_edges','exact','exact_state','none'):
            anchors[key(row,('case_id','codebase','frame','budget_level','method'))].append(row)
    anchor_rows=read_csv(TABLES/'PRESPECIFIED_EXACT_INTACT_NO_RAW_REUSE_ANCHORS.csv');seen=set()
    for row in anchor_rows:
        ident=key(row,('case_id','codebase','frame','budget_level','method'));require(ident not in seen and ident in anchors,'Duplicate/unknown prespecified anchor');seen.add(ident)
        values=anchors[ident];near(row['recorded_passes'],len(values),'anchor passes');require(len(values)==3,'Anchor dropped a native pass')
        ratios={'mean_pair_recall':('detected_true_regressions','reference_regression_opportunities'),
                'mean_introduction_recall':('detected_fault_introductions','revealing_fault_introductions')}
        for name,(numerator,denominator) in ratios.items():near(row[name],average([number(item,numerator)/number(item,denominator) for item in values]),name)
        fields={'mean_case_once_detection':'distinct_case_detected','mean_discordant_alarms':'reference_discordant_alarms',
                'mean_native_requests':'cost_native_requests','mean_profile_requests':'cost_profile_requests',
                'mean_selected_requests':'cost_selected_requests','mean_censored_operations':'cost_censored_operations'}
        for name,field in fields.items():near(row[name],average([number(item,field) for item in values]),name)
        near(row['mean_native_requests_per_task'],average([number(item,'cost_native_requests')/sizes[row['case_id']] for item in values]),'anchor requests per task')
    require(seen==set(anchors) and len(anchors)==486,'Missing anchor cases/budgets/frames/methods')
    return {'status':'PASS_INDEPENDENT_THREE_GRANULARITY_CSV_ARITHMETIC_AUDIT','checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'checks':{'summary_rows':len(rows),'matched_worlds':len(worlds),'matched_three_level_comparisons':len(matched),
                  'case_companion_rows':len(companion_cases),'WTL_rows':len(wtl_rows),'conditional_equal_case_rows':len(conditional),'prespecified_anchor_rows':len(anchor_rows),'joint_resource_dominance_rows':len(pareto_rows)},
        'separate_detection_granularities':LEVELS,'independently_verified_WTL_by_case':wtl_rows,
        'all_reuse_strata_descriptive_deltas':[{'frame':f,'baseline':b,'profile_reuse':p,'endpoint_reuse':e,'worlds':len(values),
            **{'mean_'+name:average([item[name] for item in values]) for name in ('pair_delta','introduction_delta','case_once_delta','alarm_delta','native_request_delta','frame_resource_delta')}}
            for (f,b,p,e),values in sorted(strata.items())],
        'source_sha256':{'summary_csv':sha(source),'independent_auditor':sha(Path(__file__)),
            **{name:sha(TABLES/name) for name in ('MATCHED_OUTCOMES_ALL_THREE_LEVELS.csv','CASE_COMPARISONS_ALL_THREE_LEVELS.csv','WTL_BY_CASE_ALL_THREE_LEVELS.csv','CONDITIONAL_WTL_ALL_THREE_LEVELS.csv','PRESPECIFIED_EXACT_INTACT_NO_RAW_REUSE_ANCHORS.csv','PARETO_INTRODUCTION_ALARM_RESOURCE.csv')}},
        'application_imports_native_or_model_calls':0,'gzip_trajectories_read':False,
        'scope':'Arithmetic consistency against sealed summary CSV only. Full independent native-output/trajectory metric audit is separate. Grid means and all-three-level WTL are descriptive; they are not population probabilities or six missed bugs.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=Path(__file__).with_name('THREE_GRANULARITY_CSV_AUDIT.json'));args=parser.parse_args()
    require(not args.output.exists(),'Preserve existing audit snapshots')
    result=audit()
    with args.output.open('x',encoding='utf-8') as handle:
        json.dump(result,handle,indent=2,sort_keys=True);handle.write('\n')
    print(json.dumps({k:v for k,v in result.items() if not isinstance(v,list)},indent=2))
