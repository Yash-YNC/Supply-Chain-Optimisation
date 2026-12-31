"""Generate a deterministic fictional distribution network. No external data."""
from pathlib import Path
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parent
data=root/'data'
data.mkdir(exist_ok=True)
rng=np.random.default_rng(2076)
weeks=pd.date_range(end='2026-12-27',periods=156,freq='W-SUN')
zones=['Mumbai','Thane','Nashik','Pune','Surat','Nagpur']
hubs=['Bhiwandi','Chakan','Vapi']
rates=[[86,64,146,174,234,387],[215,208,182,61,315,274],[235,205,135,339,73,445]]
lanes=[]
for h,cap,costs in zip(hubs,[8400,6550,5450],rates):
    for z,c in zip(zones,costs):
        lanes.append([h,z,c,cap])
pd.DataFrame(lanes,columns=['hub','zone','inr_per_case','weekly_capacity']).to_csv(data/'lanes.csv',index=False)
master=[];orders=[];history=[]
for i in range(36):
    sku=f'S{i+1:02}'
    vendor=['Aspen','Birch','Cedar','Dune'][i%4]
    unit=int(rng.integers(250,3200))
    base=round(1000*.935**i)
    mix=rng.dirichlet(np.array([.23,.15,.11,.2,.16,.15])*65)
    t=np.arange(len(weeks))
    season=1+(.11+.05*(i%5))*np.sin(2*np.pi*t/52+i*.6)+.09*np.cos(4*np.pi*t/52)
    cv=[.06,.15,.29,.48][(i//3)%4]
    trend=1+rng.uniform(-.0009,.0022)*t
    y=np.rint(base*trend*season*rng.lognormal(-.5*cv**2,cv,len(t))).astype(int)
    if i%6==0:y[135:]=np.rint(y[135:]*1.24)
    for w,total in zip(weeks,y):
        for z,n in zip(zones,rng.multinomial(total,mix)):
            history.append([w.date(),sku,z,n])
    lead=[7,12,9,16][i%4]
    master.append([sku,vendor,unit,int(rng.integers(500,1800)),.2,round(base*rng.uniform(.4,3)),round(base*rng.uniform(0,1.4)),round(base*rng.uniform(0,.18))])
    for j in range(40):
        placed=weeks[-6-j*2]
        days=max(1,lead+int(round(rng.normal(0,[1,3,2,5][i%4]))))
        requested=int(rng.integers(200,1200))
        received=requested if rng.random()>[.02,.12,.06,.15][i%4] else int(requested*.87)
        orders.append([sku+'-'+str(j+1),sku,vendor,placed.date(),(placed+pd.Timedelta(days=lead+2)).date(),(placed+pd.Timedelta(days=days)).date(),requested,received])
pd.DataFrame(master,columns='sku vendor cost_per_case order_cost holding_rate on_hand on_order backorders'.split()).to_csv(data/'items.csv',index=False)
pd.DataFrame(orders,columns='po sku vendor placed promised received ordered_cases received_cases'.split()).to_csv(data/'orders.csv',index=False)
pd.DataFrame(history,columns='week sku zone cases'.split()).to_csv(data/'demand.csv',index=False)
