"""Compare optimized AC power flow at extreme injections to complete recalculation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_study import Grid,specs
import pandapower as pp
import numpy as np,json
r=next(x for x in specs() if x['label']=='high_86');grid=Grid(r);rows=[]
for t,p in [(0,0),(2000,4.2),(18000,2),(30000,0),(30000,6)]:
    grid.apply(t);optimized=grid.solve(np.full(86,p));before=grid.net.res_bus.vm_pu.copy()
    print(t,p,optimized,flush=True)
    pp.runpp(grid.net,recycle=None,init='auto',max_iteration=50)
    uerr=float(np.max(np.abs(before-grid.net.res_bus.vm_pu)))
    lerr=abs(optimized['line']-grid.net.res_line.loading_percent.max())
    terr=abs(optimized['trafo']-grid.net.res_trafo.loading_percent.max())
    if max(uerr,lerr,terr)>1e-4:raise RuntimeError('The reused AC solution differs')
    rows.append(dict(grid_step=t,ev_kw_each=p,max_voltage_error_pu=uerr,line_loading_error_percent=lerr,trafo_loading_error_percent=terr))
(Path(__file__).resolve().parents[1]/'results/data/solver_verification.json').write_text(json.dumps(rows,indent=2)+'\n')
print('Fresh and reused AC power flows match',rows)
