"""Reconstruct fresh confirmation outcomes/costs from saved actual callback rows."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,timezone
import csv
import json
import hashlib

ROOT=Path(__file__).resolve().parents[3]/'experiment/comparison_v13_20261201'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def require(value,message):
    if not value:raise ValueError(message)
def near(value,expected,label):require(abs(float(value)-expected)<1e-8*max(1,abs(expected)),'Fresh mismatch: '+label)
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read_csv(path):
    with path.open(newline='',encoding='utf-8') as handle:return list(csv.DictReader(handle))

def audit():
    bank=read(ROOT/'NATIVE_BANK.json');cases={case['case_id']:case for case in bank['cases']}
    truth={(row['case_id'],row['state'],row['task_id'],row['pass_index']):row['contract_pass'] for row in bank['records']}
    expected={};methods=read(ROOT/'EFFECTIVE_PROTOCOL.json')['fresh_confirmation']['methods'];summaries=defaultdict(Counter)
    for path in sorted((ROOT/'fresh_confirmation').glob('*/*/TRAJECTORY.json')):
        tr=read(path);ident=tr['identity'];cid=ident['case_id'];method=ident['method'];n=len(cases[cid]['task_ids'])
        require((cid,method) not in expected and method in methods,'Duplicate/unregistered fresh policy cell')
        require(ident['fresh_native_bridge'] and ident['frame']=='requests' and ident['episodes']==4 and ident['endpoint_reuse']=='none'
                and ident['judgment_channel']=='exact' and ident['impact_level']=='observed_native_edges' and ident['profile_reuse']=='exact_state','Fresh intervention differs')
        require(tr['trajectory_id']==digest(ident) and tr['budget']==ident['resource_budget']==8*n,'Fresh identity/budget differs')
        require(tr['processing_measurements_sha256']==digest({'identity':ident,'charges':tr['processing_measurements'],'bindings':tr['processing_charge_bindings']}),'Unsealed fresh processing tape')
        live={observation['record']['record_id']:observation['record'] for observation in tr['live_observations']}
        require(len(live)==len(tr['live_observations'])==tr['live_callback_calls']<=8*n,'Fresh callback count differs')
        require(all(truth[(cid,row['state'],row['task_id'],row['pass_index'])]==row['contract_pass'] for row in live.values()),'Fresh output contract drifted from reference bank')
        counts=Counter();costs=Counter();profile_native=0;selected_native=0
        for number,episode in enumerate(tr['episodes'],1):
            old,new=('fixed','buggy') if number%2 else ('buggy','fixed')
            require((episode['old_state'],episode['new_state'])==(old,new),'Fresh episode direction differs')
            opportunities=sum(truth[(cid,old,task,0)] and not truth[(cid,new,task,0)] for task in cases[cid]['task_ids'])
            counts['reference_regression_opportunities']+=opportunities;counts['fault_introductions']+=int(number%2==1)
            counts['revealing_fault_introductions']+=int(opportunities>0);detected=False
            for pair in episode['selected_pairs']:
                a,b=pair['endpoints'];task=pair['task_id'];require((a['state'],b['state'])==(old,new),'Fresh selected direction differs')
                for endpoint in (a,b):
                    row=live[endpoint['record_id']]
                    require((row['case_id'],row['task_id'],row['state'])==(cid,task,endpoint['state']),'Fresh selected source identity differs')
                    require(row['contract_pass']==endpoint['reference_pass']==endpoint['current_pass']==endpoint['feedback_pass'] and not endpoint['cache_hit'],'Fresh exact judgment/reuse differs')
                    require(row['receipt_sha256']==endpoint['receipt_sha256'],'Fresh selected receipt differs')
                regression=a['reference_pass'] and not b['reference_pass'];alarm=a['current_pass'] and not b['current_pass']
                counts['selected_pairs']+=1;counts['endpoint_judgments']+=2;counts['selected_true_regressions']+=int(regression)
                counts['detected_true_regressions']+=int(regression and alarm);counts['reference_discordant_alarms']+=int(alarm and not regression)
                counts['selected_nonregression_pairs']+=int(not regression);counts['repair_alarms']+=int(alarm and not a['reference_pass'] and b['reference_pass'])
                detected|=bool(regression and alarm)
            counts['detected_fault_introductions']+=int(detected)
            for event in episode['cost_events']:
                require(event['completed_before_deadline'] and event['charged_seconds']==event['recorded_seconds'],'Fresh request frame has censored time')
                costs[event['kind']+'_seconds']+=event['recorded_seconds'];costs['budget_charged_seconds']+=event['charged_seconds']
                if event['native_request']:costs['native_requests']+=1;costs[event['kind']+'_requests']+=1
        counts['distinct_case_detected']=int(counts['detected_true_regressions']>0)
        counts['missed_reference_regressions']=counts['reference_regression_opportunities']-counts['detected_true_regressions']
        require(all(counts.get(name,0)==value for name,value in tr['metrics']['totals'].items()),'Fresh independent outcome totals differ')
        require(costs['native_requests']==len(live),'Fresh actual callbacks differ from request ledger')
        require(len(tr['live_reserved_operation_log'])==len(live),'Fresh reservation log differs')
        by_operation={item['operation_id']:item['record'] for item in tr['live_observations']}
        source_native=Counter()
        for item in tr['live_reserved_operation_log']:
            row=by_operation[item['operation_id']];kind=item['purpose'];require(kind in ('profile','selected') and item['reserved_before_callback'],'Invalid callback reservation')
            source_native[kind+'_seconds']+=row['elapsed_seconds']+row.get('native_setup_seconds',0)+row.get('native_cleanup_seconds',0)
            source_native[kind+'_requests']+=1
        for name,value in source_native.items():near(costs[name],value,'source-measured '+name)
        warm_native=sum(row['elapsed_seconds']+row.get('native_setup_seconds',0)+row.get('native_cleanup_seconds',0) for row in live.values())
        startup=sum(row.get('startup_seconds',0) for row in live.values())
        non_native=sum(value for name,value in costs.items() if name.endswith('_seconds') and name not in ('selected_seconds','profile_seconds','budget_charged_seconds'))
        costs['measured_native_entry_setup_seconds']=warm_native;costs['measured_native_startup_seconds']=startup
        costs['total_recorded_warm_component_seconds']=warm_native+non_native
        costs['total_recorded_cold_component_seconds']=warm_native+non_native+startup
        for name,value in tr['costs'].items():near(value,costs.get(name,0),name)
        item={**counts,**{'cost_'+name:value for name,value in costs.items()},'physical_calls':len(live),
              'matching_bank_observations':len(live),'unused_request_budget':8*n-len(live),
              'missed_fault_introductions':counts['revealing_fault_introductions']-counts['detected_fault_introductions']}
        expected[(cid,method)]=item;summaries[method].update(item)
    require(set(expected)=={(cid,method) for cid in cases for method in methods},'Incomplete 18-cell fresh matrix')
    source_csv=ROOT/'results/FRESH_POLICY_CONFIRMATION.csv';csv_rows=read_csv(source_csv);seen=set()
    for row in csv_rows:
        ident=(row['case_id'],row['method']);require(ident in expected and ident not in seen,'Duplicate/unknown fresh CSV cell');seen.add(ident)
        for name,value in expected[ident].items():near(row.get(name) or 0,value,'CSV '+name)
        for name,value in row.items():
            if name.startswith('cost_'):near(value or 0,expected[ident].get(name,0),'CSV '+name)
    require(seen==set(expected),'Missing fresh CSV cell')
    return {'status':'PASS_INDEPENDENT_FRESH_OUTCOME_AND_NATIVE_COST_RECONSTRUCTION','checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'live_policy_cells_reconstructed':len(expected),'actual_callback_rows_reconstructed':sum(value['physical_calls'] for value in expected.values()),
            'method_totals_independently_reconstructed':dict(summaries),
            'source_sha256':{'fresh_summary_csv':sha(source_csv),'independent_auditor':sha(Path(__file__))},
            'new_application_imports_native_or_model_calls':0,
            'scope':'Fresh recorded actual callbacks from the same six known cases, exact contracts, four authored episodes, common 8N request ceiling and no raw reuse. Reference opportunities come from the frozen bank, selected contract stability is verified. Not external validation.'}

if __name__=='__main__':
    result=audit()
    with Path(__file__).with_name('FRESH_OUTCOME_AND_COST_AUDIT.json').open('x',encoding='utf-8') as handle:
        json.dump(result,handle,indent=2,sort_keys=True);handle.write('\n')
    print(json.dumps(result,indent=2))
