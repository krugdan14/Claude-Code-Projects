"""Fits the anytime-TD estimate used in views.sql (td_scorer_outlook) on one season and checks
calibration on the next. Re-run each off-season: .venv/bin/python nfl-agent/evals/calibration/fit_td_model.py"""

import math, itertools
from databricks.sdk import WorkspaceClient
w=WorkspaceClient(profile="nfl"); wh=next(iter(w.warehouses.list())).id
FEAT = """
WITH pw AS (
  SELECT player_id, position, team, opponent_team, week, game_id, rushing_tds + receiving_tds AS tds
  FROM workspace.nfl.player_week_stats WHERE season = {y} AND season_type = 'REG' AND position IN ('QB','RB','WR','TE')),
feat AS (
  SELECT t.position, t.tds AS actual,
    (SELECT COUNT(*) FROM pw p WHERE p.player_id = t.player_id AND p.week < t.week) AS g,
    (SELECT SUM(tds) FROM pw p WHERE p.player_id = t.player_id AND p.week < t.week) AS s_td,
    (SELECT SUM(tds) FROM (SELECT tds FROM pw p WHERE p.player_id = t.player_id AND p.week < t.week ORDER BY week DESC LIMIT 4)) AS l4_td,
    (SELECT LEAST(4, COUNT(*)) FROM pw p WHERE p.player_id = t.player_id AND p.week < t.week) AS l4_g,
    (SELECT SUM(tds) / NULLIF(COUNT(DISTINCT game_id), 0) FROM pw p WHERE p.opponent_team = t.opponent_team AND p.position = t.position AND p.week < t.week) AS opp_pg,
    (SELECT SUM(tds) / NULLIF(COUNT(DISTINCT game_id, team), 0) FROM pw p WHERE p.position = t.position AND p.week < t.week) AS lg_pg
  FROM pw t WHERE t.week >= 5)
SELECT position, actual, g, s_td, l4_td, l4_g, opp_pg, lg_pg FROM feat WHERE g >= 3"""
def load(y):
    r=w.statement_execution.execute_statement(warehouse_id=wh,wait_timeout="50s",statement=FEAT.format(y=y),row_limit=20000)
    import time
    from databricks.sdk.service.sql import StatementState
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(2); r=w.statement_execution.get_statement(r.statement_id)
    rows=r.result.data_array
    out=[]
    for pos,a,g,s,l4,l4g,opp,lg in rows:
        g=float(g); s=float(s or 0); l4=float(l4 or 0); l4g=float(l4g or 0)
        opp=float(opp) if opp else None; lg=float(lg) if lg else None
        f=min(max((opp/lg) if opp is not None and lg else 1.0,0.6),1.6)
        out.append((pos, 1 if float(a)>0 else 0, g, s, l4/l4g if l4g else s/g, f))
    return out
tr, te = load(2024), load(2025)
print("rows", len(tr), len(te))
def pred(x, a, b, k, gam, wl):
    pos, y, g, s, l4r, f = x
    prior = {"QB":0.12,"RB":0.35,"WR":0.28,"TE":0.22}[pos]  # shrink toward a position prior
    rate = (s + k*prior)/(g + k)
    lam = a + b*((1-wl)*rate + wl*l4r) * f**gam
    return 1 - math.exp(-max(lam, 1e-4))
def logloss(data, p):
    return -sum(y*math.log(min(max(pp,1e-6),1-1e-6)) + (1-y)*math.log(min(max(1-pp,1e-6),1-1e-6)) for (_,y,*_), pp in zip(data,p))/len(data)
best=None
for a,b,k,gam,wl in itertools.product([0.0,0.03,0.06,0.09],[0.5,0.6,0.7,0.8,0.9,1.0],[0,2,4,6],[0,0.5,1.0],[0,0.2,0.4]):
    ll=logloss(tr,[pred(x,a,b,k,gam,wl) for x in tr])
    if best is None or ll<best[0]: best=(ll,(a,b,k,gam,wl))
print("best on 2024:", best)
old=lambda x: 1-math.exp(-(0.6*x[3]/x[2]+0.4*x[4])*x[5])
P=best[1]
for name,fn in [("old formula",old),("fitted",lambda x: pred(x,*P))]:
    p=[fn(x) for x in te]
    print(f"\n2025 holdout, {name}: logloss={logloss(te,p):.4f}  brier={sum((pp-x[1])**2 for x,pp in zip(te,p))/len(te):.4f}")
    buckets={}
    for x,pp in zip(te,p):
        b=min(int(pp*10),9); buckets.setdefault(b,[]).append((pp,x[1]))
    for b in sorted(buckets):
        v=buckets[b]; print(f"   {b*10:>3}-{b*10+9}%: n={len(v):>5}  predicted={100*sum(a for a,_ in v)/len(v):5.1f}%  actual={100*sum(c for _,c in v)/len(v):5.1f}%")
base=sum(x[1] for x in te)/len(te); print(f"\nbaseline (always {100*base:.1f}%): brier={sum((base-x[1])**2 for x in te)/len(te):.4f}")
