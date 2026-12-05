"""Evaluate two identical parallel transformers under the same uncontrolled peak demand."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_study import ROOT,Grid,history,paired_week,summarize
import numpy as np,pandas as pd
r=json.loads((ROOT/'results/generated/study/critical_base250_all_86.json').read_text());spec=r['spec']
grid=Grid(spec,{'transformer':True,'lines':[]})
with np.load(ROOT/'results/generated/study_demand/reference.npz') as z:d=z['drive'];h=z['home'];ext=z['external'];clock=pd.DatetimeIndex(z['time'])
e,p,u=history(d,h,ext);rows=[]
for block in spec['blocks']:
    m=paired_week(grid.time,clock,block['grid_start'],block['vehicle_start'])
    for pair in m.itertuples(index=False):
        grid.apply(pair.grid_step);s=grid.solve(p[:,pair.vehicle_step]);s.update(block=block['label'],step=int(pair.vehicle_step));rows.append(s)
f=pd.DataFrame(rows);f.to_csv(ROOT/'results/generated/study/reinforcement_counterfactual.csv',index=False)
result={'purpose':'Technische Alternative. Investitionsbedarf und wirtschaftliches Optimum sind offen.','same_case':spec['label'],'demand_sha256':r['demand_sha256'],'critical_case_sha256':hashlib.sha256((ROOT/'results/generated/study/critical_base250_all_86.json').read_bytes()).hexdigest(),'plan':'Zwei baugleiche 250-kVA-Trafos parallel, gleiche Stufe und relative Impedanz, vorhandene NS-Leitungen. Ideale Lastteilung angenommen. Kurzschluss, Schutz und Aufstellort sind separat zu prüfen.','control':'none','summary':summarize(f),'converged_load_flows':grid.flows,'max_grid_balance_error_kw':grid.balance_error,'service':'Identische ungesteuerte Ladung und Batteriehistorie. Konstruktionsbedingt keine zusätzliche Verzögerung oder Energielücke.'}
(ROOT/'results/data/reinforcement_comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
