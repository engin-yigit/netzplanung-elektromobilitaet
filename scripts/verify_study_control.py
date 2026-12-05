"""Verify the electrical integration using deliberately coincident charging requests."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_study import Grid,choose_control,step,bad,ROOT
import numpy as np
spec=dict(label='controller_integration',mobility='reference',count=40,placement='seed42',base=1.,pv=1.,target=1.,threshold=1.)
rows=[]
for label,plan in [('original',None),('two_parallel_transformers',{'transformer':True,'lines':[]})]:
    grid=Grid(spec,plan)
    peak=int(np.argmax(sum(v[1].sum(axis=1)*(1 if k[0]=='load' else -1) for k,v in grid.values.items() if k[1]=='p_mw')))
    grid.apply(peak);e=np.full(40,12.);active=np.zeros(40,dtype=bool);zero=np.zeros(40);home=np.ones(40,dtype=bool)
    proposal=step(e,active,zero,home,zero,60.,1.,1.,np.full(40,11.))
    raw=grid.solve(proposal[2]);hold=grid.affected()
    final,result,command=choose_control(grid,e,active,zero,home,zero,1.,1.,hold,proposal,raw)
    if command<4.2-1e-9 or np.any(final[2]<4.2-1e-9):raise AssertionError('Minimum power limit was not met')
    if label=='original' and not bad(result):raise AssertionError('Insufficient minimum power limit was not detected')
    if label!='original' and (bad(result) or command<=4.2):raise AssertionError('No feasible intermediate power limit found')
    rows.append(dict(label=label,test_only='40 gleichzeitige Heimladeanforderungen bei 12 von 60 kWh zu Beginn (20 % Ladezustand), am Maximum der Grundlast. Technischer Integrationstest.',before=raw,after=result,command_kw=command,minimum_guaranteed_kw=4.2,max_balance_error_kw=grid.balance_error))
(ROOT/'results/data/controller_verification.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
