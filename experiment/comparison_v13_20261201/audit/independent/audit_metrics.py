"""Recompute comparison outcomes and resource totals from sealed trajectories.

Independent of the engine's evaluator and analyzer. Reads JSON only; no native,
application, model or fresh processing-time measurements are performed.
"""
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone
import argparse
import csv
import gzip
import hashlib
import itertools
import json
import math


def require(ok, message):
    if not ok: raise ValueError(message)


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda:handle.read(1024*1024),b''):value.update(chunk)
    return value.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def audit(bank_path, protocol_path, trajectories, complete_factorial=True, analysis_path=None):
    bank, protocol = read(bank_path), read(protocol_path)
    cases = {case['case_id']:case for case in bank['cases']}
    truth = {(r['case_id'],r['state'],r['task_id'],r['pass_index']):r['contract_pass'] for r in bank['records']}
    source_rows = {r['record_id']:r for r in bank['records']}
    seen = set(); factors = set(); worlds = defaultdict(dict); stats = Counter(); by_case = defaultdict(Counter); case_worlds=Counter()
    diagnostics=defaultdict(Counter);episode_signatures=defaultdict(dict)
    opener = gzip.open if str(trajectories).endswith('.gz') else open
    with opener(trajectories,'rt',encoding='utf-8') as handle:
        for line in handle:
            tr=json.loads(line); ident=tr['identity']; tid=tr['trajectory_id']
            require(tid==digest(ident) and tid not in seen,'Duplicate/unbound trajectory identity'); seen.add(tid)
            cid,p=ident['case_id'],ident['native_pass']; case=cases[cid]; count=Counter(); prior_allocation=0
            diag_key=(cid,ident['frame'],ident['profile_reuse'],ident['endpoint_reuse'])
            diag=diagnostics[diag_key] if ident['method']=='CG1' else None
            if diag is not None:diag['trajectories']+=1
            signature=[];all_fault_selected=set();first_fault_prefix=None
            require(len(tr['episodes'])==ident['episodes'],'Wrong authored horizon')
            n=len(case['task_ids']); design=protocol['replay']
            if not ident['fresh_native_bridge']:
                if ident['frame']=='requests':expected_budget=design['request_budget_multipliers'][ident['budget_level']]*n
                else:
                    anchor=sum(r['elapsed_seconds']+r.get('native_setup_seconds',0)+r.get('native_cleanup_seconds',0)+r.get('checker_seconds',0)
                        +(r.get('startup_seconds',0) if ident['frame']=='duration_cold' else 0)
                        for r in bank['records'] if r['case_id']==cid and r['pass_index']==p)*ident['episodes']
                    expected_budget=design['duration_budget_fractions'][ident['budget_level']]*anchor
                require(abs(tr['budget']-expected_budget)<1e-8,'Shared budget anchor differs from frozen complete-suite model')
            require(ident['resource_budget']==tr['budget'],'Budget differs from sealed identity')
            event_native=0; event_charged=0; complete_pairs=0; event_kinds=Counter(); request_kinds=Counter(); censored=0
            for number,episode in enumerate(tr['episodes'],1):
                before_episode=count.copy()
                require(episode['episode_index']==number,'Episode order differs')
                wanted_direction='fault' if number%2 else 'repair'
                require(episode['direction']==wanted_direction,'Wrong fault/repair order')
                old,new=('fixed','buggy') if number%2 else ('buggy','fixed')
                require((episode['old_state'],episode['new_state'])==(old,new),'Wrong exact source pair direction')
                opportunities={task for task in case['task_ids'] if truth[(cid,old,task,p)] and not truth[(cid,new,task,p)]}
                count['reference_regression_opportunities']+=len(opportunities)
                count['fault_introductions']+=int(number%2==1)
                count['revealing_fault_introductions']+=int(bool(opportunities))
                detected=False; task_seen=set()
                for pair in episode['selected_pairs']:
                    task=pair['task_id']; require(task in case['task_ids'] and task not in task_seen,'Duplicate/unregistered selected task'); task_seen.add(task)
                    endpoints=pair['endpoints']; require(len(endpoints)==2,'Incomplete pair promoted as selected')
                    a,b=endpoints
                    require((a['endpoint'],a['state'],b['endpoint'],b['state'])==('old',old,'new',new),'Selected endpoint direction differs')
                    for endpoint in endpoints:
                        if not ident['fresh_native_bridge']:
                            source=source_rows[endpoint['record_id']]
                            require((source['case_id'],source['task_id'],source['state'],source['pass_index'])==(cid,task,endpoint['state'],p),'Replay selected wrong native row')
                            require(endpoint['reference_pass']==source['contract_pass'] and endpoint['receipt_sha256']==source['receipt_sha256'],'Selected truth/provenance differs')
                        count['endpoint_judgments']+=1
                        count['operational_false_failures']+=int(endpoint['reference_pass'] and not endpoint['current_pass'])
                        count['operational_false_passes']+=int(not endpoint['reference_pass'] and endpoint['current_pass'])
                    regression=a['reference_pass'] and not b['reference_pass']; alarm=a['current_pass'] and not b['current_pass']
                    count['selected_pairs']+=1; count['selected_true_regressions']+=int(regression)
                    count['detected_true_regressions']+=int(regression and alarm)
                    count['reference_discordant_alarms']+=int(alarm and not regression)
                    count['repair_alarms']+=int(alarm and not a['reference_pass'] and b['reference_pass'])
                    count['selected_nonregression_pairs']+=int(not regression)
                    detected|=bool(regression and alarm); complete_pairs+=1
                count['detected_fault_introductions']+=int(detected)
                episode_expected={name:value-before_episode[name] for name,value in count.items()}
                episode_expected['missed_reference_regressions']=len(opportunities)-episode_expected.get('detected_true_regressions',0)
                episode_saved=tr['metrics']['per_episode'][number-1]
                require(episode_saved['episode_index']==number,'Wrong saved metric episode identity')
                for name in (set(episode_expected)|set(episode_saved))-{'episode_index'}:
                    require(episode_expected.get(name,0)==episode_saved.get(name,0),'Independent per-episode metric mismatch: '+name)
                if ident['method'] in ('CG1','always_combined'):
                    pre=episode['predecision'];nominal=pre['nominal_order'];prefix=nominal[:pre['pair_limit']]
                    selected=[pair['task_id'] for pair in episode['selected_pairs']]
                    signature.append((digest(nominal),digest(prefix),digest(selected)))
                    if diag is not None:
                        acquisition=episode['acquisition'];diag['decisions']+=1
                        diag['chosen_arm_'+str(pre['chosen_arm'])]+=1
                        for reason in pre['reason']:diag['reason_'+reason]+=1
                        diag['acquisition_required_decisions']+=int(acquisition['required'])
                        diag['incomplete_acquisition_decisions']+=int(not acquisition['completed'])
                        diag['exact_profile_reused_decisions']+=int(acquisition['reused_exact_profile'])
                        diag['completed_profile_observations_at_acquisition']+=acquisition['fresh_native_requests']
                        diag['paid_profile_native_attempts']+=sum(int(event['native_request']) for event in episode['cost_events'] if event['kind']=='profile')
                        diag['decisions_with_zero_selected_pairs']+=int(not selected)
                        diag['zero_pair_limit_decisions']+=int(pre['pair_limit']==0)
                        diag['order_shorter_than_pair_limit_decisions']+=int(bool(nominal) and len(nominal)<pre['pair_limit'])
                        diag['nonempty_nominal_prefix_fully_completed_decisions']+=int(bool(prefix) and selected==prefix)
                        diag['nonempty_nominal_prefix_incompletely_executed_decisions']+=int(bool(prefix) and selected!=prefix)
                        diag['entire_nonempty_nominal_order_selected_with_resource_remaining_decisions']+=int(bool(nominal) and selected==nominal and episode['allocated_resource_so_far']<tr['budget']-1e-10)
                        if number%2:
                            all_fault_selected.update(selected)
                            if first_fault_prefix is None:first_fault_prefix=prefix
                            else:diag['later_fault_episodes_with_same_first_fault_prefix']+=int(prefix==first_fault_prefix)
                for event in episode['cost_events']:
                    require(math.isfinite(event['recorded_seconds']) and event['recorded_seconds']>=0,'Invalid recorded cost')
                    require(0<=event['charged_seconds']<=event['recorded_seconds']+1e-12,'Invalid charged segment')
                    event_native+=int(event['native_request']); event_charged+=event['charged_seconds']
                    event_kinds[event['kind']+'_seconds']+=event['recorded_seconds']
                    request_kinds[event['kind']+'_requests']+=int(event['native_request'])
                    censored+=int(not event['completed_before_deadline'])
                    if not event['completed_before_deadline']:
                        require(ident['frame']!='requests' and event['charged_seconds']<event['recorded_seconds'],'Bad deadline censor flag')
                allocation=episode['allocated_resource_so_far']
                require(prior_allocation<=allocation<=tr['budget']+1e-10,'Invalid cumulative resource use'); prior_allocation=allocation
            count['missed_reference_regressions']=count['reference_regression_opportunities']-count['detected_true_regressions']
            count['distinct_case_detected']=int(count['detected_true_regressions']>0)
            if diag is not None:
                revealing={task for task in case['task_ids'] if truth[(cid,'fixed',task,p)] and not truth[(cid,'buggy',task,p)]}
                diag['sum_distinct_task_ids_selected_on_fault_episodes']+=len(all_fault_selected)
                diag['sum_distinct_revealing_variant_ids_ever_selected']+=len(revealing&all_fault_selected)
                diag['sum_distinct_revealing_variant_ids_never_selected']+=len(revealing-all_fault_selected)
                diag['trajectories_with_no_revealing_variant_ever_selected']+=int(not revealing.intersection(all_fault_selected))
            require(count['missed_reference_regressions']>=0,'More detected than reference opportunities')
            totals=tr['metrics']['totals']
            for name,value in count.items():require(totals.get(name,0)==value,'Independent outcome mismatch: '+name)
            require(event_native==tr['costs'].get('native_requests',0)<=tr['request_ceiling'],'Native budget ledger mismatch')
            require(abs(event_charged-tr['costs'].get('budget_charged_seconds',0))<1e-8,'Charged time ledger mismatch')
            for key,value in event_kinds.items():require(abs(tr['costs'].get(key,0)-value)<1e-8,'Exclusive recorded cost category mismatch '+key)
            for key,value in request_kinds.items():require(tr['costs'].get(key,0)==value,'Native request category mismatch '+key)
            require(tr['costs'].get('censored_operations',0)==censored,'Wrong count of censored cost segments')
            native_recorded=event_kinds['profile_seconds']+event_kinds['selected_seconds']
            startup=tr['costs'].get('measured_native_startup_seconds',0)
            native_warm=native_recorded-(startup if ident['frame']=='duration_cold' else 0)
            non_native_recorded=sum(event_kinds.values())-native_recorded
            require(abs(native_warm-tr['costs'].get('measured_native_entry_setup_seconds',0))<1e-8,'Recorded native warm/cold components differ')
            require(abs(native_warm+non_native_recorded-tr['costs']['total_recorded_warm_component_seconds'])<1e-8,'Warm component sum differs')
            require(abs(native_warm+non_native_recorded+startup-tr['costs']['total_recorded_cold_component_seconds'])<1e-8,'Cold component sum differs')
            if ident['method'] in ('seeded_random','budgeted_retest_all','profile_free_history','recent_failure'):
                require(tr['costs'].get('profile_requests',0)==0,'Profile-free control acquired paid profiles')
            require((event_native if ident['frame']=='requests' else event_charged)<=tr['budget']+1e-8,'Budget exceeded')
            require(tr['processing_measurements_sha256']==digest({'identity':ident,'charges':tr['processing_measurements'],'bindings':tr['processing_charge_bindings']}),'Unbound processing tape')
            factor=(cid,p,ident['frame'],ident['budget_level'],ident['impact_level'],ident['profile_reuse'],ident['endpoint_reuse'],ident['judgment_channel'],ident['mask_seed'],ident['ranking_seed'],ident['method'])
            require(factor not in factors,'Duplicate factorial cell'); factors.add(factor)
            count.update({'cost_native_requests':event_native,'cost_profile_requests':request_kinds['profile_requests'],
                'cost_selected_requests':request_kinds['selected_requests'],
                'cost_raw_endpoint_cache_hits':tr['costs'].get('raw_endpoint_cache_hits',0),
                'cost_budget_charged_seconds':event_charged,
                'cost_total_recorded_warm_component_seconds':tr['costs']['total_recorded_warm_component_seconds'],
                'cost_total_recorded_cold_component_seconds':tr['costs']['total_recorded_cold_component_seconds']})
            world=factor[:-1]; worlds[world][ident['method']]=count
            if ident['method'] in ('CG1','always_combined'):episode_signatures[world][ident['method']]=signature
            by_case[(cid,ident['frame'],ident['method'])].update(count)
            case_worlds[(cid,ident['frame'],ident['method'])]+=1
            stats['trajectories_audited']+=1; stats['episodes_audited']+=len(tr['episodes']); stats['selected_pairs_recomputed']+=complete_pairs
    if complete_factorial:
        r=protocol['replay']
        wanted=set(itertools.product(cases,range(3),r['frames'],range(len(r['request_budget_multipliers'])),r['impact_levels'],r['profile_reuse'],r['endpoint_reuse'],r['judgment_channels'],r['mask_seeds'],r['ranking_seeds'],r['methods']))
        require(factors==wanted,'Missing/unregistered factorial cells')
    pair_counts=Counter(); case_deltas=defaultdict(list); level_world_wtl=Counter();level_case_deltas=defaultdict(list)
    for world,methods in worlds.items():
        require(set(methods)==set(protocol['replay']['methods']),'Incomplete matched-method world')
        for baseline,value in methods.items():
            if baseline=='CG1':continue
            delta=methods['CG1']['detected_true_regressions']-value['detected_true_regressions']
            outcome='win' if delta>0 else 'loss' if delta<0 else 'tie'
            pair_counts[(world[2],baseline,outcome)]+=1;case_deltas[(world[0],world[2],baseline)].append(delta)
            for metric in ('detected_true_regressions','detected_fault_introductions','distinct_case_detected'):
                value=methods['CG1'][metric]-methods[baseline][metric]
                level_world_wtl[(metric,world[2],baseline,'win' if value>0 else 'loss' if value<0 else 'tie')]+=1
                level_case_deltas[(metric,world[0],world[2],baseline)].append(value)
    case_wtl=Counter()
    for (cid,frame,baseline),values in case_deltas.items():
        total=sum(values);case_wtl[(frame,baseline,'win' if total>0 else 'loss' if total<0 else 'tie')]+=1
    level_case_wtl=Counter()
    for (metric,cid,frame,baseline),values in level_case_deltas.items():
        value=sum(values);level_case_wtl[(metric,frame,baseline,'win' if value>0 else 'loss' if value<0 else 'tie')]+=1
    order_agreement=defaultdict(Counter)
    for world,methods in episode_signatures.items():
        require(set(methods)=={'CG1','always_combined'},'Missing matched diagnostic episode traces')
        target=order_agreement[(world[0],world[2])];target['matched_trajectory_worlds']+=1
        require(len(methods['CG1'])==len(methods['always_combined']),'Unequal matched diagnostic horizons')
        for a,b in zip(methods['CG1'],methods['always_combined']):
            target['matched_episode_decisions']+=1
            for index,name in enumerate(('full_nominal_order_equal','nominal_K_prefix_equal','actual_selected_task_sequence_equal')):target[name]+=int(a[index]==b[index])
    analysis_checks={}
    if analysis_path is not None:
        directory=Path(analysis_path)
        def rows(name):
            with (directory/name).open(newline='',encoding='utf-8') as handle:return list(csv.DictReader(handle))
        def near(value,expected,label):
            require(abs(float(value)-expected)<=1e-8*max(1,abs(expected)),'Analyzer table differs: '+label)
        case_rows=rows('CASE_SUMMARY.csv')
        require(len(case_rows)==len(by_case),'Analyzer case-table coverage differs')
        for row in case_rows:
            key=(row['case_id'],row['frame'],row['method']);values=by_case[key];n=case_worlds[key]
            require(int(row['recorded_condition_worlds'])==n,'Case summary world count differs')
            for name,value in row.items():
                if name.startswith('mean_'):near(value,values[name[5:]]/n,name)
            for name,a,b in [('opportunity_detection_fraction','detected_true_regressions','reference_regression_opportunities'),
                             ('selection_fraction','selected_true_regressions','reference_regression_opportunities'),
                             ('recognition_given_selection_fraction','detected_true_regressions','selected_true_regressions'),
                             ('discordant_alarm_fraction','reference_discordant_alarms','selected_nonregression_pairs'),
                             ('requests_per_true_detection','cost_native_requests','detected_true_regressions')]:
                if values[b]:near(row[name],values[a]/values[b],name)
                else:require(row[name]=='','Undefined ratio was presented as a number')
        case_comparisons=rows('CASE_COMPARISONS.csv')
        require(len(case_comparisons)==len(case_deltas),'Case comparison coverage differs')
        for row in case_comparisons:
            values=case_deltas[(row['case_id'],row['frame'],row['baseline'])]
            near(row['mean_detection_delta'],sum(values)/len(values),'mean detection delta')
            expected='win' if sum(values)>0 else 'loss' if sum(values)<0 else 'tie'
            require(row['case_mean_outcome']==expected,'Case mean W/T/L differs')
            tally=Counter('win' if value>0 else 'loss' if value<0 else 'tie' for value in values)
            for label,key in [('world_wins','win'),('world_ties','tie'),('world_losses','loss')]:near(row[label],tally[key],label)
        wtl=rows('WINS_TIES_LOSSES_BY_CASE.csv')
        require(len(wtl)==len(protocol['replay']['frames'])*(len(protocol['replay']['methods'])-1),'W/T/L coverage differs')
        for row in wtl:
            for name,key in [('case_wins','win'),('case_ties','tie'),('case_losses','loss')]:
                near(row[name],case_wtl[(row['frame'],row['baseline'],key)],name)
        matched=rows('MATCHED_COMPARISONS.csv')
        require(len(matched)==sum(pair_counts.values()),'Matched comparison coverage differs')
        def worldkey(row):
            return (row['case_id'],int(row['native_pass']),row['frame'],int(row['budget_level']),row['impact_level'],
                    row['profile_reuse'],row['endpoint_reuse'],row['judgment_channel'],int(row['mask_seed']),int(row['ranking_seed']))
        for row in matched:
            methods=worlds[worldkey(row)];a,b=methods['CG1'],methods[row['baseline']]
            near(row['detection_delta_CG1_minus_baseline'],a['detected_true_regressions']-b['detected_true_regressions'],'world detection delta')
            near(row['discordant_alarm_delta_CG1_minus_baseline'],a['reference_discordant_alarms']-b['reference_discordant_alarms'],'world alarm delta')
            near(row['native_request_delta_CG1_minus_baseline'],a['cost_native_requests']-b['cost_native_requests'],'world request delta')
        codebase_rows=rows('CODEBASE_SUMMARY.csv')
        for row in codebase_rows:
            keys=[key for key in by_case if cases[key[0]]['codebase']==row['codebase'] and key[1:]==(row['frame'],row['method'])]
            near(row['distinct_cases'],len(keys),'equal-case codebase coverage')
            require(row['weighting']=='equal_weight_per_upstream_case','Codebase weighting differs')
            for name,value in row.items():
                if name.startswith('case_average_mean_'):
                    metric=name[len('case_average_mean_'):]
                    near(value,sum(by_case[key][metric]/case_worlds[key] for key in keys)/len(keys),'equal-case '+metric)
        analysis_checks={'case_summaries':len(case_rows),'case_comparisons':len(case_comparisons),
            'matched_CG1_comparisons':len(matched),'case_WTL_rows':len(wtl),'codebase_summaries':len(codebase_rows)}
    return {'status':'PASS_INDEPENDENT_COMPARISON_METRIC_RECONSTRUCTION','checked_at_utc':datetime.now(timezone.utc).isoformat(),
        **stats,'matched_worlds':len(worlds),'distinct_new_cases':len(cases),'complete_factorial_required_and_verified':complete_factorial,
        'independently_reaggregated_analyzer_rows':analysis_checks,
        'matched_CG1_baseline_comparisons':sum(pair_counts.values()),
        'world_detection_wins_ties_losses':[{'frame':f,'baseline':b,'outcome':o,'count':n} for (f,b,o),n in sorted(pair_counts.items())],
        'case_mean_detection_wins_ties_losses':[{'frame':f,'baseline':b,'outcome':o,'count':n} for (f,b,o),n in sorted(case_wtl.items())],
        'all_granularities_world_wins_ties_losses':[{'metric':m,'frame':f,'baseline':b,'outcome':o,'count':n} for (m,f,b,o),n in sorted(level_world_wtl.items())],
        'all_granularities_case_mean_wins_ties_losses':[{'metric':m,'frame':f,'baseline':b,'outcome':o,'count':n} for (m,f,b,o),n in sorted(level_case_wtl.items())],
        'CG1_trace_diagnostics':[{'case_id':cid,'frame':frame,'profile_reuse':profile,'endpoint_reuse':endpoint,**dict(values)}
            for (cid,frame,profile,endpoint),values in sorted(diagnostics.items())],
        'CG1_always_combined_direct_order_agreement':[{'case_id':cid,'frame':frame,**dict(values)} for (cid,frame),values in sorted(order_agreement.items())],
        'trace_diagnostic_definitions':{'None_arm':'No affordable selected pair; not a fifth testing arm.',
            'paid_profile_native_attempts':'Native profile cost events, including a final duration-censored attempt if present.',
            'completed_profile_observations_at_acquisition':'Acquisition receipt count; a duration-censored endpoint need not enter the public profile.',
            'order_shorter_than_pair_limit_decisions':'Nonempty admitted nominal order is shorter than the scheduler\'s pair limit.',
            'entire_nonempty_nominal_order_selected_with_resource_remaining_decisions':'All admitted nominal tasks selected and global modeled resource remains; does not prove another task was affordable within episode quota.',
            'nominal_K_prefix_equal':'Exact task-ID sequence agreement with always-combined under the two policies\' own histories; does not assert equal processing latency.',
            'never_selected':'Known reference-revealing task IDs not selected during any authored fault introduction in that trajectory; not new upstream faults.'},
        'source_sha256':{'bank':sha(bank_path),'protocol':sha(protocol_path),'sealed_trajectories':sha(trajectories),'independent_audit_code':sha(Path(__file__))},
        'reviewer_application_imports_or_native_or_model_calls':0,
        'scope':'Detection-only win/tie/loss counts are descriptive. Cost/false-alarm tradeoffs are separate; repeated worlds are not independent faults.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bank',type=Path,required=True);p.add_argument('--protocol',type=Path,required=True)
    p.add_argument('--trajectories',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--not-full-factorial',action='store_true');p.add_argument('--analysis',type=Path);a=p.parse_args()
    require(not a.output.exists(),'Preserve prior audit reports')
    result=audit(a.bank,a.protocol,a.trajectories,not a.not_full_factorial,a.analysis)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if not isinstance(v,list)},indent=2))
