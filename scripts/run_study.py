"""Run the frozen paired planning cases using balanced AC power flow."""
import os,sys,json,hashlib,time
from pathlib import Path
from protocol import protocol_digest
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.cache/matplotlib'))
os.environ.setdefault('XDG_CACHE_HOME',str(ROOT/'.cache'))
sys.path.insert(0,str(ROOT/'src'))
import numpy as np,pandas as pd,pandapower as pp,simbench as sb,networkx as nx
import pandapower.topology as top
from emob_netz.charging import history,step
from emob_netz.calendar import paired_week
from emob_netz.placement import select_buses
from emob_netz.network_inputs import residential_candidates
from emob_netz.operating_cases import OPERATING_CASES, STUDY_CONFIG
OUT=ROOT/'results/generated/study';OUT.mkdir(parents=True,exist_ok=True)
C=STUDY_CONFIG

# The published study protocol is fixed. Detect changed settings
# before starting a run with different defaults.
FROZEN_IMPLEMENTATION={'capacity_kwh':60.,'home_station_kw':11.,'vehicle_acceptance_kw':11.,
                       'charging_efficiency':.9,'initial_soc':.5,'voltage_min_pu':.9,
                       'voltage_max_pu':1.1,'thermal_limit_percent':100.,'control_floor_kw':4.2,
                       'control_release_thermal_percent':98.,'control_release_voltage_pu':.905,
                       'service_max_additional_departure_deficit_kwh':.5,
                       'service_max_additional_unserved_drive_kwh':.001}

def validate_frozen_config(config):
    mismatches=[key for key,value in FROZEN_IMPLEMENTATION.items() if config.get(key)!=value]
    if mismatches:raise ValueError(f'Study protocol and implementation differ: {mismatches}')

validate_frozen_config(C)

BASE = OPERATING_CASES["base_study"]
SOLVER = OPERATING_CASES["solver"]
TOLERANCES = OPERATING_CASES["tolerances"]
RATING_PERCENT = C["thermal_limit_percent"] + TOLERANCES["current_rating_percentage_points"]
VOLTAGE_TOLERANCE = TOLERANCES["voltage_limit_pu"]
HOME_KW = float(C["home_station_kw"])
CAPACITY_KWH = float(C["capacity_kwh"])
FLOOR_KW = float(C["control_floor_kw"])
RECOVERY_STEPS = BASE["recovery_hours"] * 4
SERVICE_LIMIT = C["service_max_additional_departure_deficit_kwh"]

def specs():
    rows=[]
    for mobility in ['low','reference','high']:
        for n in C['ev_counts']:rows.append(dict(label=f'{mobility}_{n}',mobility=mobility,count=n,placement='seed42',base=1.,pv=1.,target=1.,threshold=1.))
    for n in BASE['sensitivity_vehicle_counts']:
        for name,value in [('far',None),('seed43',None),*BASE['base_scale_variants'].items(),('noPV',None),('target80',None),('threshold50',None),('purpose42',None),('work_access',None)]:
            row=dict(label=f'{name}_{n}',mobility='reference',count=n,placement='seed42',base=1.,pv=1.,target=1.,threshold=1.)
            if name in ['far','seed43']:row['placement']=name
            elif name.startswith('base'):row['base']=value
            elif name=='noPV':row['pv']=BASE['no_pv_scale']
            elif name=='target80':row['target']=BASE['reduced_target_fraction'];row['threshold']=BASE['reduced_target_fraction']
            elif name=='threshold50':row['threshold']=BASE['reduced_start_threshold_fraction']
            else:row['mobility']='work' if name=='work_access' else 'purpose42'
            rows.append(row)
    extra=json.loads((ROOT/'config/study_extensions.json').read_text())
    for case in extra['extreme_cases']:
        rows.append(dict(placement='seed42',pv=1.,target=1.,threshold=1.,blocks=extra['extreme_blocks'],**case))
    index=ROOT/'results/generated/year_screen_index.json'
    if index.exists():rows.extend([r['critical_spec'] for r in json.loads(index.read_text())['cases']])
    return rows

class Grid:
    # A lower controller target does not change the equipment rating.
    trafo_target_percent = C["thermal_limit_percent"]

    def __init__(self,spec,reinforcement=None,network_code=None):
        self.net=sb.get_simbench_net(network_code or C['network_code']);net=self.net
        if reinforcement:
            if reinforcement['transformer']:net.trafo['parallel']*=BASE['parallel_reinforcement_factor']
            net.line.loc[reinforcement['lines'],'parallel']*=BASE['parallel_reinforcement_factor']
        absolute=sb.get_absolute_values(net,profiles_instead_of_study_cases=True)
        self.values={key:(frame.columns.to_numpy(),frame.to_numpy(float)) for key,frame in absolute.items() if not frame.empty}
        self.time=pd.DatetimeIndex(pd.to_datetime(net.profiles['load'].time,dayfirst=True).dt.tz_localize('Europe/Berlin',ambiguous='infer'))
        candidates=residential_candidates(net)
        buses=[x['bus'] for x in candidates]
        if spec['placement']=='far':buses=[x['bus'] for x in sorted(candidates,key=lambda r:(-r['distance_from_trafo_km'],r['bus']))]
        else:buses=select_buses(buses,spec['count'],BASE['alternate_placement_seed'] if spec['placement']=='seed43' else BASE['default_placement_seed'])
        self.buses=np.array(buses[:spec['count']],dtype=int)
        self.ids=[pp.create_load(net,int(bus),p_mw=0,q_mvar=0,name=f'study_EV_{i}') for i,bus in enumerate(self.buses)]
        graph=top.create_nxgraph(net,include_trafos=False,respect_switches=True,multi=False)
        root=int(net.trafo.lv_bus.iloc[0]);self.branch={root:root}
        for b in nx.node_connected_component(graph,root):
            path=nx.shortest_path(graph,root,b);self.branch[b]=int(path[1]) if len(path)>1 else root
        self.evbranch=np.array([self.branch[b] for b in self.buses])
        self.linebranch=np.array([self.branch.get(int(r.to_bus),self.branch.get(int(r.from_bus),root)) for r in net.line.itertuples()])
        self.first=True;self.flows=0;self.reinitializations=0;self.balance_error=0.;self.spec=spec
    def apply(self,t):
        for (element,column),(ids,values) in self.values.items():
            scale=self.spec['base'] if element=='load' else self.spec['pv'] if element=='sgen' else 1.
            self.net[element].loc[ids,column]=values[t]*scale
    def solve(self,power):
        net=self.net
        net.load.loc[self.ids,'p_mw']=power/1000
        try:
            pp.runpp(net,max_iteration=SOLVER['max_iterations'],init='auto' if self.first else 'results',check_connectivity=self.first,recycle=None if self.first else {'bus_pq':True,'trafo':False,'gen':False})
        except pp.LoadflowNotConverged:
            self.reinitializations+=1
            pp.runpp(net,max_iteration=SOLVER['max_iterations'],init='auto',check_connectivity=True,recycle=None)
        self.first=False;self.flows+=1
        if not net.converged:raise RuntimeError('AC power flow did not converge')
        if not np.allclose(net.res_load.loc[self.ids,'p_mw'].to_numpy()*1000,power,rtol=0,atol=SOLVER['load_assignment_tolerance_kw']):raise RuntimeError('Assigned EV load does not match')
        u=net.res_bus.vm_pu.to_numpy();line=net.res_line.loading_percent.to_numpy();trafo=net.res_trafo.loading_percent.to_numpy()
        error=abs(net.res_ext_grid.p_mw.sum()+net.res_sgen.p_mw.sum()-net.res_load.p_mw.sum()-net.res_line.pl_mw.sum()-net.res_trafo.pl_mw.sum())*1000
        self.balance_error=max(self.balance_error,error)
        if not np.isfinite(np.r_[u,line,trafo]).all() or error>SOLVER['power_balance_tolerance_kw']:raise RuntimeError('Non-finite results or power balance violation')
        return dict(trafo=float(max(trafo)),line=float(max(line)),umin=float(min(u)),umax=float(max(u)),ev_kw=float(sum(power)))
    def affected(self,release=False):
        net=self.net
        thermal=C['control_release_thermal_percent'] if release else C['thermal_limit_percent']
        lower=C['control_release_voltage_pu'] if release else C['voltage_min_pu']
        trafo_limit = self.trafo_target_percent - (C["thermal_limit_percent"] - thermal)
        if net.res_trafo.loading_percent.max()>trafo_limit:return np.ones(len(self.ids),dtype=bool)
        branches=set(self.linebranch[net.res_line.loading_percent.to_numpy()>thermal])
        for bus in net.res_bus.index[net.res_bus.vm_pu.lt(lower)]:
            if bus in self.branch:branches.add(self.branch[bus])
        return np.isin(self.evbranch,list(branches))

def bad(row,lo=C['voltage_min_pu'],hi=C['voltage_max_pu']):return row['trafo']>RATING_PERCENT or row['line']>RATING_PERCENT or row['umin']<lo-VOLTAGE_TOLERANCE or row['umax']>hi+VOLTAGE_TOLERANCE

def update_hold(grid,hold):
    """Keep the power limit in effect until release thresholds are met."""
    return grid.affected() | (hold & grid.affected(release=True))

def summarize(frame):
    return {'steps':len(frame),'violation_hours':sum(bad(r) for r in frame.to_dict('records'))*.25,'max_trafo_percent':float(frame.trafo.max()),'max_line_percent':float(frame.line.max()),'min_voltage_pu':float(frame.umin.min()),'max_voltage_pu':float(frame.umax.max()),'tight_voltage_hours':float(((frame.umin<C['voltage_sensitivity'][0])|(frame.umax>C['voltage_sensitivity'][1])).sum()*.25),'max_ev_kw':float(frame.ev_kw.max())}

def choose_control(grid,e,active,drive,home,external,target,threshold,hold,proposal,raw):
    """Use current states only and allow at least 4.2 kW."""
    if not hold.any():return proposal,raw,HOME_KW
    target_percent = getattr(grid, "trafo_target_percent", C["thermal_limit_percent"])
    def exceeds_target(row):
        return bad(row) or row["trafo"] > target_percent + TOLERANCES["current_rating_percentage_points"]
    floor=step(e,active,drive,home,external,CAPACITY_KWH,target,threshold,np.where(hold,FLOOR_KW,HOME_KW))
    if not np.any(floor[2]<proposal[2]-1e-8):return proposal,raw,HOME_KW
    floor_result=grid.solve(floor[2])
    if exceeds_target(floor_result):return floor,floor_result,FLOOR_KW
    lo,hi=FLOOR_KW,HOME_KW;best=floor
    while hi-lo>BASE['control_resolution_kw']:
        cap=(lo+hi)/2
        trial=step(e,active,drive,home,external,CAPACITY_KWH,target,threshold,np.where(hold,cap,HOME_KW))
        metrics=grid.solve(trial[2])
        if exceeds_target(metrics):hi=cap
        else:lo=cap;best=trial
    return best,grid.solve(best[2]),lo

def run(spec):
    file=OUT/f"{spec['label']}.json"
    meta=json.loads((ROOT/f"results/generated/study_demand/{spec['mobility']}.json").read_text())
    source=ROOT/f"results/generated/study_demand/{spec['mobility']}.npz"
    if file.exists():
        cached=json.loads(file.read_text())
        if cached['spec']!=spec:raise ValueError('Cached scenario definition changed')
        if cached['rules_sha256']!=protocol_digest(ROOT/'config/study.json'):raise ValueError('Study rules changed. Use a new output directory')
        if cached['decision'] == 'input_rejected':
            if cached['input_evidence'] != meta:
                raise ValueError('The cached rejection does not match current input validation')
        else:
            if cached.get('extensions_sha256') != protocol_digest(ROOT/'config/study_extensions.json'):
                raise ValueError('Extension rules changed. Use a new output directory')
            if cached['demand_sha256'] != hashlib.sha256(source.read_bytes()).hexdigest():
                raise ValueError('Charging demand changed. Use a new output directory')
        print('Cached',spec['label'],flush=True);return
    if meta.get('status')=='input_rejected':
        file.write_text(json.dumps(dict(spec=spec,decision='input_rejected',input_evidence=meta,rules_sha256=protocol_digest(ROOT/'config/study.json')),indent=2)+'\n')
        print(spec['label'],'input_rejected',flush=True);return
    t0=time.time();grid=Grid(spec)
    with np.load(source) as z:drive=z['drive'][:spec['count']];home=z['home'][:spec['count']];external=z['external'][:spec['count']];clock=pd.DatetimeIndex(z['time'])
    if (drive.shape!=home.shape or external.shape!=drive.shape or home.dtype!=bool
            or drive.shape!=(spec['count'],len(clock)) or not np.isfinite(drive).all()
            or not np.isfinite(external).all() or (drive<0).any() or (external<0).any()
            or np.any(home & ((drive>0)|(external>0)))):
        raise ValueError('Invalid demand archive or overlapping states')
    # Keep continuous battery history before week selection without resetting it.
    energies,power,unserved=history(drive,home,external,target=spec['target'],threshold=spec['threshold'])
    mappings=[paired_week(grid.time,clock,b['grid_start'],b['vehicle_start']) for b in spec.get('blocks',C['blocks'])]
    mappings=[(b,m) for b,m in zip(spec.get('blocks',C['blocks']),mappings)]
    base_rows=[];line_over=set();trafo_over=False;base_line_over=set();base_trafo_over=False
    for block,m in mappings:
        for pair in m.itertuples(index=False):
            grid.apply(pair.grid_step);r=grid.solve(power[:,pair.vehicle_step]);r.update(block=block['label'],step=int(pair.vehicle_step),grid_step=int(pair.grid_step));base_rows.append(r)
            base_line_over.update(int(x) for x in grid.net.line.index[grid.net.res_line.loading_percent>RATING_PERCENT]);base_trafo_over|=r['trafo']>RATING_PERCENT
    base=pd.DataFrame(base_rows);base.to_csv(OUT/f"{spec['label']}_uncontrolled.csv",index=False)
    report={'spec':spec,'extensions_sha256':protocol_digest(ROOT/'config/study_extensions.json'),'rules_sha256':protocol_digest(ROOT/'config/study.json'),'demand_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'baseline':summarize(base),'assignments':grid.buses.tolist()}
    # Published comparison g(N), rural +20% sensitivity and additional coefficients.
    peak=int(np.argmax(sum(v[1].sum(axis=1)*(spec['base'] if k[0]=='load' else -spec['pv']) for k,v in grid.values.items() if k[1]=='p_mw')))
    g=float(np.interp(spec['count'],BASE['fnn_counts'],BASE['fnn_factors']))
    static=[]
    for label,factor in [('FNN',g),('FNN_rural',min(1,BASE['fnn_rural_multiplier']*g))]+[(f'g{x}',x) for x in C['static_g_range']]:
        grid.apply(peak)
        try:
            r=grid.solve(np.full(spec['count'],HOME_KW*factor));static.append(dict(method=label,g=factor,**r,converged=True,decision='grid_review' if bad(r) else 'no_action'))
        except pp.LoadflowNotConverged:
            grid.first=True
            static.append(dict(method=label,g=factor,converged=False,decision='grid_review',reason='AC-Lastfluss ohne Konvergenz. Kein gültiger Spannungs- oder Auslastungswert'))
    report['static']=static;report['static_grid_step']=peak
    baseline_target_deficit=0.;baseline_departures=0;baseline_unmet_sessions=0;baseline_mobility_shortage=0.
    for block,m in mappings:
        for t in m.vehicle_step:
            dep=home[:,t] & ~home[:,t+1]
            deficits=np.maximum(0,CAPACITY_KWH*spec['target']-energies[:,t+1])[dep]
            baseline_departures+=int(dep.sum());baseline_unmet_sessions+=int((deficits>SERVICE_LIMIT).sum())
            baseline_target_deficit+=float(deficits.sum());baseline_mobility_shortage+=float(unserved[:,t].sum())
    report['baseline_service']={'completed_departures':baseline_departures,'absolute_target_deficit_kwh':baseline_target_deficit,'departures_below_nominal_target_by_0_5kwh':baseline_unmet_sessions,'unserved_driving_kwh_in_analysis_weeks':baseline_mobility_shortage}

    departures=[];controlled_rows=[];recovery=[];control_steps=0;max_episode=0;curtailed_kwh=0.;max_balance=0.;additional_unserved=0.;absolute_deficit=0.;absolute_baseline=0.;deficit_sessions=0;total_sessions=0;max_deficit=0.;max_recovery_gap=0.;max_rejected_extra=0.
    grid.first=True  # Static load cases do not provide initial states for time-dependent control.
    if report['baseline']['violation_hours']>0:
        for block,m in mappings:
            a=int(m.vehicle_step.iloc[0]);end=int(m.vehicle_step.iloc[-1])+1
            e=energies[:,a].copy();active=home[:,a] & (e<CAPACITY_KWH*spec['target']-1e-8)
            # For threshold charging, carry the state from the previous home interval.
            # Positive starting power indicates an active charging session.
            if a>0:active=home[:,a] & (power[:,a-1]>0) & (e<CAPACITY_KWH*spec['target']-1e-8)
            hold=np.zeros(spec['count'],dtype=bool);episode=0
            for t in range(a,end+RECOVERY_STEPS):
                gt=int(m.grid_step.iloc[(t-a)%672]);grid.apply(gt)
                proposal=step(e,active,drive[:,t],home[:,t],external[:,t],CAPACITY_KWH,spec['target'],spec['threshold'],np.full(spec['count'],HOME_KW))
                raw=grid.solve(proposal[2]);hold=update_hold(grid,hold)
                final,r,command=choose_control(grid,e,active,drive[:,t],home[:,t],external[:,t],spec['target'],spec['threshold'],hold,proposal,raw)
                previous=e;e,active,p,u,rejected=final
                balance=e-previous+drive[:,t]-u-C['charging_efficiency']*(external[:,t]-rejected+p*.25)
                max_balance=max(max_balance,float(np.max(np.abs(balance),initial=0)))
                additional_unserved+=float(np.maximum(0,u-unserved[:,t]).sum())
                max_rejected_extra=max(max_rejected_extra,float(np.max(rejected,initial=0)))
                dep=home[:,t] & ~home[:,t+1]
                if t<end:
                    if dep.any():
                        loss=np.maximum(0,energies[:,t+1]-e)[dep];max_deficit=max(max_deficit,float(max(loss,default=0)))
                        deficit_sessions+=int((loss>SERVICE_LIMIT+1e-8).sum());total_sessions+=int(dep.sum())
                        absolute_deficit+=float(np.maximum(0,CAPACITY_KWH*spec['target']-e[dep]).sum());absolute_baseline+=float(np.maximum(0,CAPACITY_KWH*spec['target']-energies[dep,t+1]).sum())
                        for v in np.flatnonzero(dep):departures.append(dict(block=block['label'],step=t,vehicle=int(v),baseline_kwh=float(energies[v,t+1]),controlled_kwh=float(e[v]),additional_deficit_kwh=float(max(0,energies[v,t+1]-e[v]))))
                    clipped=np.any(p<proposal[2]-1e-8)
                    control_steps+=int(clipped);curtailed_kwh+=float((proposal[2]-p).sum()*.25)
                    episode=episode+1 if clipped else 0;max_episode=max(max_episode,episode)
                    r.update(block=block['label'],step=t,grid_step=gt,curtailed=bool(clipped));controlled_rows.append(r)
                    line_over.update(int(x) for x in grid.net.line.index[grid.net.res_line.loading_percent>RATING_PERCENT]);trafo_over|=r['trafo']>RATING_PERCENT
                else:
                    r.update(block=block['label'],step=t);recovery.append(r)
                    if dep.any():
                        max_deficit=max(max_deficit,float(np.max(np.maximum(0,energies[:,t+1]-e)[dep],initial=0)))
            max_recovery_gap=max(max_recovery_gap,float(np.max(np.abs(e-energies[:,end+RECOVERY_STEPS]),initial=0)))
        controlled=pd.DataFrame(controlled_rows);controlled.to_csv(OUT/f"{spec['label']}_controlled.csv",index=False)
        pd.DataFrame(departures).to_csv(OUT/f"{spec['label']}_departures.csv",index=False)
        report['controlled']=summarize(controlled);report['recovery']=summarize(pd.DataFrame(recovery))
    else:report['controlled']=report['baseline'].copy()
    report['service']={'completed_departures':total_sessions,'additional_deficit_over_0_5kwh_sessions':deficit_sessions,'max_additional_departure_deficit_kwh':max_deficit,'additional_unserved_driving_kwh':additional_unserved,'absolute_target_deficit_kwh':absolute_deficit,'baseline_absolute_target_deficit_kwh':absolute_baseline,'max_48h_state_gap_kwh':max_recovery_gap,'max_step_balance_error_kwh':max_balance,'largest_rejected_external_offer_kwh':max_rejected_extra}
    report['control']={'active_hours':control_steps*.25,'longest_episode_hours':max_episode*.25,'withheld_current_request_ac_kwh':curtailed_kwh}
    service_ok=max_deficit<=SERVICE_LIMIT+1e-8 and additional_unserved<=C['service_max_additional_unserved_drive_kwh']+1e-8
    if report['baseline']['violation_hours']==0:decision='no_action'
    elif report['controlled']['violation_hours']==0 and report['recovery']['violation_hours']==0 and service_ok:decision='control_sufficient'
    else:decision='tested_control_insufficient'
    report['decision']=decision
    # Apply one reinforcement action using the fixed selection rule.
    if decision=='tested_control_insufficient':
        plan={'transformer':bool(trafo_over or (not service_ok and base_trafo_over)),'lines':sorted(line_over | (base_line_over if not service_ok else set()))}
        if not plan['transformer'] and not plan['lines']:
            # The protocol defines no intervention for a voltage-only or service-only violation.
            report['reinforcement']={'plan':plan,'status':'Kein thermischer Auslöser. Die Regel legt keine Verstärkung fest'}
        else:
            upgraded=Grid(spec,plan);rows=[]
            # Independently test the conservative case with the same uncontrolled immediate charging.
            for block,m in mappings:
                for pair in m.itertuples(index=False):
                    upgraded.apply(pair.grid_step);r=upgraded.solve(power[:,pair.vehicle_step]);r.update(block=block['label'],step=int(pair.vehicle_step));rows.append(r)
            df=pd.DataFrame(rows);df.to_csv(OUT/f"{spec['label']}_reinforced.csv",index=False)
            report['reinforcement']={'plan':plan,'uncontrolled_after_upgrade':summarize(df),'status':'solves_tested_grid_case' if not any(bad(r) for r in rows) else 'residual_grid_violation'}
            grid.flows+=upgraded.flows;grid.balance_error=max(grid.balance_error,upgraded.balance_error)
    report['checks']={'converged_load_flows':grid.flows,'solver_reinitializations':grid.reinitializations,'max_grid_balance_error_kw':grid.balance_error,'baseline_unserved_driving_all_source_kwh':float(unserved.sum()),'wall_seconds':time.time()-t0}
    file.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(spec['label'],decision,report['baseline']['max_trafo_percent'],report['baseline']['max_line_percent'],round(time.time()-t0),flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--label');p.add_argument('--workers',type=int,default=1);args=p.parse_args()
    cases=specs();cases=[r for r in cases if not args.label or r['label']==args.label]
    if args.workers==1:
        for spec in cases:run(spec)
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=args.workers) as pool:list(pool.map(run,cases))
