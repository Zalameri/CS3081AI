"""Summarise the difficult cases (missing or unreliable information) and draw the report figures."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.model import Inputs, fog_water_liters, MOF_REFERENCE_L_KG_DAY
from src.uncertainty import fog_posterior
from experiments.compare_baseline import run

DIFFICULT = ['Fog sensor missing', 'Missing humidity', 'Invalid humidity', 'Low sensitivity']
OUT = Path(__file__).parent / 'figures'


def count(rows, who):
    ok = sum(r[who + '_feasible'] for r in rows)
    below = sum(r[who + '_status'] == 'SUCCESS' and not r[who + '_feasible'] for r in rows)
    none = sum(r[who + '_status'] == 'NO_FEASIBLE_METHOD' for r in rows)
    warn = sum(r[who + '_status'] == 'SENSOR_WARNING' for r in rows)
    return ok, below, none, warn


def lowest(passes):
    """Smallest value on a 0.001 grid that passes the 75% fog threshold."""
    return next(i / 1000 for i in range(1, 1000) if passes(i / 1000))


def plot(name, x, y, xlabel, ylabel, limit=None):
    plt.rcParams.update({'font.size': 11})
    fig, ax = plt.subplots(figsize=(5, 2.7))
    ax.plot(x, y, color='#0a7f86', lw=2.2)
    if limit:
        ax.axhline(limit, color='#b3261e', ls='--', lw=1.4)
        ax.text(x[-1], limit - .02, '75% threshold', color='#b3261e', ha='right', va='top')
    ax.set(xlabel=xlabel, ylabel=ylabel)
    ax.grid(alpha=.25)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / name)
    plt.close(fig)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    rows = run()
    hard = [r for r in rows if r['scenario'] in DIFFICULT]
    print('(feasible, below confidence, no plan, warnings)')
    for who in ('baseline', 'agent'):
        print(who, 'all', count(rows, who), 'difficult', count(hard, who))
    d = Inputs(85, 22, True, 8, sensor_sensitivity=.55)
    p = fog_posterior(True, .35, .55, .90)
    print('weak sensor P(fog)', round(p, 4), 'rejected 4 h fog plan, expected L', fog_water_liters(d, 4, p))
    print('P(no fog | positive, default sensor)', round(1 - fog_posterior(True, .35, .9, .9), 4))
    print('min sensitivity', lowest(lambda v: fog_posterior(True, .35, v, .9) >= .75))
    print('min specificity', lowest(lambda v: fog_posterior(True, .35, .9, v) >= .75))
    print('min prior', lowest(lambda v: fog_posterior(True, v, .9, .9) >= .75))
    p0 = fog_posterior(True, .35, .9, .9)
    w = [i / 10 for i in range(61)]
    plot('fog_wind.pdf', w, [fog_water_liters(Inputs(85, 22, True, 8, wind_m_s=v), 4, p0) for v in w],
         'Wind speed (m/s)', 'Fog yield in 4 h (L)')
    m = [i / 10 for i in range(5, 51)]
    plot('mof_mass.pdf', m, [MOF_REFERENCE_L_KG_DAY * v * 4 / 24 for v in m], 'MOF-303 mass (kg)', 'MOF yield in 4 h (L)')
    s = [i / 100 for i in range(30, 100)]
    plot('sensitivity_threshold.pdf', s, [fog_posterior(True, .35, v, .9) for v in s],
         'Fog sensor sensitivity', 'P(fog | positive)', .75)
