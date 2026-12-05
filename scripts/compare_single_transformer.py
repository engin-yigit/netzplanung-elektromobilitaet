"""Evaluate a single 400 kVA transformer under the same uncontrolled demand in eight critical weeks."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_study import ROOT,Grid,history,paired_week,summarize,pp
import numpy as np,pandas as pd

def main():
    config = json.loads((ROOT / 'config/reinforcement_review.json').read_text())
    case=ROOT/f"results/generated/study/{config['case']}.json"
    r=json.loads(case.read_text());grid=Grid(r['spec'])
    index=grid.net.trafo.index[0];original=grid.net.trafo.loc[index].to_dict()
    name=config['replacement_std_type']
    pp.change_std_type(grid.net,index,name,element='trafo')
    grid.net.trafo.loc[index,'parallel']=config['parallel']
    params=['sn_mva','vn_hv_kv','vn_lv_kv','vk_percent','vkr_percent','pfe_kw','i0_percent','shift_degree','tap_pos']
    # Keep the tap position and replace the transformer type data.
    if original['vn_hv_kv']!=grid.net.trafo.at[index,'vn_hv_kv'] or original['shift_degree']!=grid.net.trafo.at[index,'shift_degree']:
        raise ValueError('Replacement transformer voltage ratio or vector group differs')
    source=ROOT/'results/generated/study_demand/reference.npz'
    if hashlib.sha256(source.read_bytes()).hexdigest()!=r['demand_sha256']:raise ValueError('Demand has changed')
    with np.load(source) as z:d=z['drive'];h=z['home'];ext=z['external'];clock=pd.DatetimeIndex(z['time'])
    e,p,u=history(d,h,ext);rows=[]
    for block in r['spec']['blocks']:
        m=paired_week(grid.time,clock,block['grid_start'],block['vehicle_start'])
        for pair in m.itertuples(index=False):
            grid.apply(pair.grid_step);s=grid.solve(p[:,pair.vehicle_step]);s.update(block=block['label'],step=int(pair.vehicle_step));rows.append(s)
    f=pd.DataFrame(rows);f.to_csv(ROOT/'results/generated/study/single400_counterfactual.csv',index=False)
    result=dict(purpose='Einzeltrafo aus der Typbibliothek als technische Alternative. Standortplanung und Kostenoptimum bleiben offen.',same_case=r['spec']['label'],demand_sha256=r['demand_sha256'],critical_case_sha256=hashlib.sha256(case.read_bytes()).hexdigest(),std_type=name,original_parameters={k:float(original[k]) for k in params},replacement_parameters={k:float(grid.net.trafo.at[index,k]) for k in params},unchanged='Ursprüngliche Betriebsstufe, NS-Leitungen, Last, Erzeugung und Ladepunktzuordnung bei ungesteuerter Ladung',summary=summarize(f),converged_load_flows=grid.flows,max_grid_balance_error_kw=grid.balance_error,service='Dieselbe ungesteuerte Lade- und Batteriehistorie ohne zusätzlichen Verzug')
    (ROOT/'results/data/single400_comparison.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
