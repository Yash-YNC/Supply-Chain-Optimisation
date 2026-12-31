"""Run after simulate.py. All units are cases, rupees and weeks unless noted."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from statistics import NormalDist
import json
root=Path(__file__).resolve().parent
out=root/'results'
out.mkdir(exist_ok=True)
def read(name):return pd.read_csv(root/'data'/f'{name}.csv')
def export(name,x):x.to_csv(out/f'{name}.csv',index=False,float_format='%.6f')
def records(x):return json.loads(x.to_json(orient='records',double_precision=5))
D,M,O,L=map(read,['demand','items','orders','lanes'])
checks=[]
def check(label,condition):
    if not condition: raise ValueError(label)
    checks.append('PASS  '+label)
check('Unique SKU / market / week',len(D)==33696 and not D.duplicated(['week','sku','zone']).any())
check('Master integrity',M.sku.is_unique and set(M.sku)==set(O.sku)==set(D.sku) and set(D.zone)==set(L.zone))
check('Nonnegative quantities',(D.cases>=0).all() and (O.received_cases<=O.ordered_cases).all())
Y=D.groupby(['week','sku']).cases.sum().unstack()
check('156 complete consecutive weeks',Y.shape==(156,36) and Y.notna().all().all() and pd.to_datetime(Y.index).to_series().diff().dropna().eq(pd.Timedelta(days=7)).all())
def features(t):
    return np.column_stack([np.ones(len(t)),t/52]+[f(k*2*np.pi*t/52) for k in (1,2) for f in (np.sin,np.cos)])
def predict(history):
    # No future observations are passed into any estimator.
    t=len(history);y=history.to_numpy()
    beta=np.linalg.lstsq(features(np.arange(t)),y,rcond=None)[0]
    return {'Seasonal naive':y[t-52:t-48],'Eight-week mean':np.tile(y[-8:].mean(axis=0),(4,1)),
            'Seasonal regression':np.maximum(0,features(np.arange(t,t+4))@beta)}
def evaluate(indices):
    rows=[]
    for t in indices:
        for name,hat in predict(Y.iloc[:t]).items():
            for k in range(4):
                rows.extend((Y.index[t-1],Y.index[t+k],k+1,s,name,int(Y.iloc[t+k][s]),float(hat[k,i])) for i,s in enumerate(Y.columns))
    df=pd.DataFrame(rows,columns='train_end week horizon sku model actual forecast'.split())
    df['error']=df.forecast-df.actual
    df['abs_error']=df.error.abs()
    return df
V=evaluate(range(120,144,4))
winner=V.groupby(['sku','model']).abs_error.sum().unstack().idxmin(axis=1)
# Locked before opening the holdout. Refit each 4-week cycle.
T=evaluate([144,148,152])
selected=T[T.model==T.sku.map(winner)].copy()
def score(g):
    return dict(MAE=g.abs_error.mean(),RMSE=np.sqrt((g.error**2).mean()),WAPE=g.abs_error.sum()/g.actual.sum(),bias=g.error.sum()/g.actual.sum())
scores=pd.DataFrame([dict(method=name,**score(g)) for name,g in list(T.groupby('model'))+[('Selected by SKU',selected)]])
check('Training precedes evaluation and model selection precedes holdout',max(V.week)<min(T.week) and (T.train_end<T.week).all() and (V.train_end<V.week).all())
check('One holdout prediction per SKU-week',len(selected)==432 and not selected.duplicated(['week','sku']).any())
export('validation',V);export('holdout',T);export('selected',selected);export('accuracy',scores)
forecast=predict(Y)
F=pd.DataFrame({s:forecast[winner[s]][:,j] for j,s in enumerate(Y.columns)}).round().astype(int)
F.index=pd.date_range('2027-01-03',periods=4,freq='W-SUN').strftime('%Y-%m-%d')
export('forecast',F.rename_axis('week').reset_index())
for c in ['placed','promised','received']:O[c]=pd.to_datetime(O[c])
O['lead']=(O.received-O.placed).dt.days/7
O['on_time']=O.received<=O.promised;O['full']=O.received_cases>=O.ordered_cases;O['otif']=O.on_time&O.full
check('Orders uniquely identified and completed by cutoff',O.po.is_unique and O.received.max()<=pd.Timestamp(Y.index[-1]) and O.lead.min()>0)
sup=O.groupby('vendor').agg(orders=('po','size'),on_time=('on_time','mean'),in_full=('full','mean'),otif=('otif','mean'),days=('lead',lambda x:x.mean()*7),p90_days=('lead',lambda x:x.quantile(.90)*7)).reset_index()
export('supplier_scorecard',sup)
I=M.set_index('sku').join(O.groupby('sku').lead.agg(['mean','std']).rename(columns={'mean':'weeks','std':'lead_sd'}))
I['annual_use']=Y.tail(52).sum();I['value']=I.annual_use*I.cost_per_case
I=I.sort_values('value',ascending=False)
I['share_before']=(I.value.cumsum()-I.value)/I.value.sum()
I['abc']=np.select([I.share_before<.8,I.share_before<.95],['A','B'],default='C')
I['cv']=Y.tail(52).std()/Y.tail(52).mean()
I['xyz']=np.select([I.cv<=.2,I.cv<=.4],['X','Y'],default='Z')
I['weekly']=F.mean();I['model']=winner
I['error_sd']=selected.groupby('sku').error.std()
I['position']=I.on_hand+I.on_order-I.backorders
I['eoq']=np.sqrt(2*52*I.weekly*I.order_cost/(I.cost_per_case*I.holding_rate)).round().clip(lower=1).astype(int)
inventory=[]
for service in [90,95,98,99]:
    x=I.copy()
    x['service']=service
    x['buffer']=np.ceil(NormalDist().inv_cdf(service/100)*np.sqrt(x.weeks*x.error_sd**2+(x.weekly*x.lead_sd)**2)).astype(int)
    x['trigger']=np.ceil(x.weeks*x.weekly+x.buffer).astype(int)
    x['order']=np.where(x.position<=x.trigger,np.maximum(x.eoq,x.trigger+1-x.position),0)
    x['spend']=x.order*x.cost_per_case
    x['buffer_value']=x.buffer*x.cost_per_case
    inventory.append(x.reset_index())
stock=pd.concat(inventory,ignore_index=True)
check('Safety stock monotone across service targets',stock.groupby('sku').buffer.apply(lambda c:c.is_monotonic_increasing).all())
check('All proposals cross reorder point or already above',(stock.position+stock.order>stock.trigger).all())
export('inventory',stock)
print(scores.to_string(index=False));print(F.sum(axis=1),sup.to_string(index=False));print(stock.groupby('service').agg({'spend':'sum','buffer_value':'sum','order':lambda g:(g>0).sum()}))

# Transport cost minimisation. All cases share a capacity unit and tariff.
hubs=L.hub.unique().tolist();zones=L.zone.unique().tolist()
rate=L.pivot(index='hub',columns='zone',values='inr_per_case').loc[hubs,zones].to_numpy()
cap=L.groupby('hub').weekly_capacity.first().loc[hubs].to_numpy()
check('Complete unique lanes and consistent capacity',len(L)==18 and not np.isnan(rate).any() and L.groupby('hub').weekly_capacity.nunique().max()==1)
recent=D[D.week.isin(Y.index[-13:])].groupby(['sku','zone']).cases.sum().unstack().loc[Y.columns,zones]
mix=recent.div(recent.sum(axis=1),axis=0).to_numpy()
def split(vol):
    # Largest remainder allocation preserves each SKU total.
    z=vol[:,None]*mix
    units=np.floor(z).astype(int)
    for j,n in enumerate(vol-units.sum(axis=1)):
        units[j,np.argsort(-(z[j]-units[j]),kind='stable')[:n]]+=1
    assert np.array_equal(units.sum(axis=1),vol)
    return units
def solve(need,limits):
    # Common emergency carrier has unlimited capacity at a premium.
    c=np.vstack([rate,rate.max(axis=0)+275]);supply=np.r_[limits,need.sum()]
    left=supply.copy();baseline=np.zeros_like(c)
    for j,n in enumerate(need):
        for h in np.argsort(c[:,j]):
            take=min(n,left[h]);baseline[h,j]=take;n-=take;left[h]-=take
    # Emergency cases are fixed at the physical shortfall for fair comparison.
    backup=max(0,int(need.sum()-limits.sum()))
    res=linprog(c.ravel(),A_ub=np.kron(np.eye(4),np.ones((1,6))),b_ub=np.r_[limits,backup],
                A_eq=np.tile(np.eye(6),(1,4)),b_eq=need,bounds=(0,None),method='highs')
    assert res.success,res.message
    plan=np.rint(res.x.reshape(c.shape)).astype(int)
    for x in [plan,baseline]:
        assert (x>=0).all() and np.array_equal(x.sum(axis=0),need)
        assert (x.sum(axis=1)[:3]<=limits).all() and x[3].sum()==backup
    assert abs((c*plan).sum()-res.fun)<.001 and (c*plan).sum()<=(c*baseline).sum()
    return c,plan,baseline
scenarios=[];flows=[];alloc=[]
for uplift in [-10,0,10,20]:
    for loss in [0,25,50]:
        limits=cap.copy();limits[0]=round(limits[0]*(1-loss/100))
        for date,row in F.iterrows():
            z=split(np.rint(row.to_numpy()*(1+uplift/100)).astype(int))
            need=z.sum(axis=0);cost,x,b=solve(need,limits)
            old=int((cost*b).sum());new=int((cost*x).sum())
            scenarios.append([date,uplift,loss,int(need.sum()),old,new,old-new,int(x[-1].sum())])
            for i,hub in enumerate(hubs+['Emergency']):
                for j,zone in enumerate(zones):
                    flows.append([date,uplift,loss,hub,zone,limits[i] if i<3 else None,cost[i,j],b[i,j],x[i,j]])
            if uplift==loss==0:
                for j,zone in enumerate(zones):
                    remaining=x[:,j].copy()
                    for k,sku in enumerate(Y.columns):
                        n=z[k,j]
                        for i,h in enumerate(hubs+['Emergency']):
                            v=min(n,remaining[i])
                            if v:alloc.append([date,sku,zone,h,v])
                            n-=v;remaining[i]-=v
                        assert n==0
                    assert remaining.sum()==0
S=pd.DataFrame(scenarios,columns='week uplift loss demand greedy optimum saving emergency'.split())
A=pd.DataFrame(alloc,columns='week sku zone hub cases'.split())
R=pd.DataFrame(flows,columns='week uplift loss hub zone capacity rate greedy optimal'.split())
export('scenarios',S);export('routes',R);export('base_dispatch',A)
check('All 48 optimisations feasible and no worse than greedy',len(S)==48 and S.saving.min()>=0)
check('Dispatch by SKU reconciles to forecast',np.array_equal(A.groupby(['week','sku']).cases.sum().unstack().loc[F.index,F.columns].values,F.values))
check('Base routes reconcile with dispatch detail',A.groupby(['week','zone','hub']).cases.sum().sort_index().to_dict()==R.query('uplift==0 and loss==0 and optimal>0').set_index(['week','zone','hub']).optimal.to_dict())
print(S.groupby(['uplift','loss'])[['demand','greedy','optimum','saving','emergency']].sum())
print(I.model.value_counts())
# Order dependence test: use the same market order for all four weeks.
from itertools import permutations
focus=R.query('uplift==10 and loss==25')
perm_cost=[]
for order in permutations(range(6)):
    total=0
    for date in F.index:
        cols=focus[focus.week==date]
        costs=cols.rate.to_numpy().reshape(4,6)
        need=cols.optimal.to_numpy().reshape(4,6).sum(axis=0)
        remaining=[int(x) for x in cols.capacity.iloc[[0,6,12]]]+[int(need.sum())]
        for j in order:
            qty=need[j]
            for i in np.argsort(costs[:,j]):
                take=min(remaining[i],qty);total+=take*costs[i,j];remaining[i]-=take;qty-=take
    perm_cost.append([' > '.join(zones[j] for j in order),total])
P=pd.DataFrame(perm_cost,columns=['priority','cost'])
export('priority_test',P)
stress=S.query('uplift==10 and loss==25')
check('LP beats or ties all 720 tested fixed market orders',len(P)==720 and P.cost.min()>=stress.optimum.sum() and P.cost.iloc[0]==stress.greedy.sum())
robust={'best':int(P.cost.min()),'median':float(P.cost.median()),'worst':int(P.cost.max()),'ties':int((P.cost==stress.optimum.sum()).sum())}
print(robust)

timeline=selected.groupby('week')[['actual','forecast']].sum().reset_index()
payload=dict(robust=robust,metrics=records(scores),timeline=records(timeline),stock=records(stock),vendors=records(sup),plans=records(S),routes=records(R))
(out/'checks.txt').write_text('\n'.join(checks)+'\n',encoding='utf-8')
if (root/'template.html').exists():
    (root/'index.html').write_text((root/'template.html').read_text(encoding='utf8').replace('%%DATA%%',json.dumps(payload,separators=(',',':'),allow_nan=False)),encoding='utf8')

