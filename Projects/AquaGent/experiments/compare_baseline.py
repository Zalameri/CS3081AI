"""Compare a fixed four-hour preference rule with AquaGent on identical inputs."""
import csv
from pathlib import Path
from src.model import Inputs, validate, ENERGY_RATE_KWH, predicted_water_liters
from src.uncertainty import fog_posterior
from src.csp import failed_constraints
from src.decision import evaluate
from experiments.run_simulation import CASES


def baseline(data):
    if validate(data):
        return 'SENSOR_WARNING', None
    method = 'Fog Collector' if data.fog_observed is True else 'MOF Collector'
    hours = min(4, data.max_hours)
    # Shared physical safety, time and energy guards; no Bayesian decision or search.
    if not data.safety_ok or hours * ENERGY_RATE_KWH[method] > data.energy_budget_kwh + 1e-9:
        return 'NO_FEASIBLE_METHOD', None
    if method == 'Fog Collector' and (data.wind_m_s <= 0 or data.fog_lwc_g_m3 <= 0):
        return 'NO_FEASIBLE_METHOD', None
    if method == 'MOF Collector' and data.humidity <= 0:
        return 'NO_FEASIBLE_METHOD', None
    return 'SUCCESS', {'method': method, 'hours': hours}


def run():
    rows = []
    for name, values in CASES:
        d = Inputs(**values)
        bs, bp = baseline(d)
        a = evaluate(d)
        p = fog_posterior(d.fog_observed, d.prior_fog, d.sensor_sensitivity, d.sensor_specificity)
        row = {'scenario':name}
        for label, status, plan in [('baseline',bs,bp),('agent',a['status'],a['recommended'])]:
            valid = bool(plan) and not failed_constraints(plan['method'],plan['hours'],d,p)
            row.update({label+'_status':status,label+'_method':plan['method'] if plan else '',label+'_hours':plan['hours'] if plan else 0,label+'_feasible':int(valid),label+'_water_l':predicted_water_liters(plan['method'],d,plan['hours'],p) if valid else 0,label+'_energy_kwh':round(plan['hours']*ENERGY_RATE_KWH[plan['method']],3) if plan else 0})
        rows.append(row)
    path=Path(__file__).with_name('baseline_comparison.csv')
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for r in rows: print(r)
    return rows

if __name__=='__main__': run()
