"""Phase 7 point and range inference for the 19 pilot areas."""
# Training sources: Open-Meteo / CAMS and CPCB via https://github.com/Vonter/india-cpcb-aqi (ODbL 1.0).
import math, os, logging, json, gzip
from pathlib import Path
from functools import lru_cache
import pandas as pd
import numpy as np

SOURCE='Experimental Phase 7 station and seasonal blend'
PM=['pm2_5','pm10']

@lru_cache(maxsize=1)
def load():
    with gzip.open(Path(__file__).with_name('phase7.json.gz'),'rt',encoding='utf8') as f:
        return json.load(f)

def locate(data,lat,lon):
    for name,(x,y) in data['coords'].items():
        if math.hypot(lat-x,(lon-y)*math.cos(math.radians(x)))*111.2<=5:return name

def tree_sum(model,x):
    total,trees=model
    for nodes in trees:
        i=0
        while True:
            j,t,left,right,value=nodes[i]
            if not left:
                total+=value
                break
            i=left if x[j]<=t else right
    return total

def features(data,city,history,issue):
    f=history.tail(28).reset_index(drop=True)
    if len(f)!=28 or not np.array_equal(pd.to_datetime(f.date).to_numpy(),pd.date_range(end=issue-pd.Timedelta(days=1),periods=28).to_numpy()):
        return
    if (f.pm2_5>f.pm10).any() or (f[PM]<0).any().any() or not np.isfinite(f[PM].to_numpy()).all():return
    result=[]
    for c in PM:
        v=f[c].astype(float)
        lv=np.log1p(v)
        result.extend(lv.iloc[-i-1] for i in [0,1,2,6,13])
        means=[np.log1p(v.rolling(n).mean().iloc[-1]) for n in [3,7,14,28]]
        result.extend(means)
        result.extend([lv.iloc[-1]-means[1],lv.rolling(7).std().iloc[-1]])
    return result+data['coords'][city]+[float(city==name) for name in data['cities']]

def ordered(z):
    z=np.maximum(0,z)
    return z if z[0]<=z[1] else np.repeat(z.mean(),2)

def infer(data,city,history,issue):
    from utils.aqi_calc import aqi25,aqi10,aqi_data
    z=features(data,city,history,issue)
    if z is None:return None
    rows=[]
    for h,m in enumerate(data['models'],1):
        t=issue+pd.Timedelta(days=h)
        a=t.dayofyear*2*np.pi/365.25
        x=z+[fun(i*a) for i in [1,2,3] for fun in [np.sin,np.cos]]+[float(t.weekday()>=5)]
        p=ordered(np.expm1([tree_sum(tree,x) for tree in m['models']]))
        w=np.array(m['w'])
        b=ordered(p*w+np.array(m['season'][city][t.month-1])*(1-w))
        bounds=[ordered(np.expm1(np.log1p(b)+v)) for v in m['q']]
        if not np.isfinite([b,*bounds]).all() or b[1]>1000:return None
        row=dict(date=t.strftime('%Y-%m-%dT00:00:00'),source=SOURCE,type='forecast',model='phase7',city=city,
                 AQI=float(max(aqi25(b[0],aqi_data),aqi10(b[1],aqi_data))))
        for j,c in enumerate(PM):
            row[c]=float(b[j])
            row[c+'_lower']=float(min(b[j],bounds[0][j]))
            row[c+'_upper']=float(max(b[j],bounds[1][j]))
        rows.append(row)
    return rows if len(rows)==10 else None

def try_phase7(lat,lon,history,offset):
    if offset!=19800 or os.environ.get('PHASE7_ENABLED','1').lower() in ('0','false','off'):return
    try:
        data=load()
        city=locate(data,lat,lon)
        if city:
            issue=pd.Timestamp.now(tz='Asia/Kolkata').tz_localize(None).normalize()
            return infer(data,city,history,issue)
    except Exception:
        logging.exception('Phase 7 failed, using Random Forest')
