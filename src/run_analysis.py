from __future__ import annotations
import json, platform, sys
from pathlib import Path
import numpy as np
import pandas as pd
import requests

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'; RESULTS=ROOT/'results'
RAW.mkdir(parents=True,exist_ok=True); RESULTS.mkdir(parents=True,exist_ok=True)
LOCAL=RAW/'formulations.json'
COLLECTION='7132624'

def get_dataset():
    if LOCAL.exists(): return LOCAL
    url=f'https://api.figshare.com/v2/collections/{COLLECTION}/articles'
    r=requests.get(url,timeout=45); r.raise_for_status()
    candidates=[]
    for article in r.json():
        detail=requests.get(article['url'],timeout=45); detail.raise_for_status()
        for f in detail.json().get('files',[]):
            name=f.get('name','').lower()
            if name.endswith('.json') and ('formulation' in name or 'dataset' in name): candidates.append(f)
    if not candidates: raise RuntimeError('No dataset JSON identified. Download it manually from the linked Figshare collection into data/raw/formulations.json.')
    chosen=max(candidates,key=lambda x:x.get('size',0))
    d=requests.get(chosen['download_url'],timeout=120); d.raise_for_status(); LOCAL.write_bytes(d.content)
    return LOCAL

def records(obj):
    if isinstance(obj,list) and obj and all(isinstance(x,dict) for x in obj): return obj
    if isinstance(obj,dict):
        for k in ('data','samples','formulations','results'):
            v=obj.get(k)
            if isinstance(v,list) and v and all(isinstance(x,dict) for x in v): return v
        for v in obj.values():
            try:
                found=records(v)
                if found: return found
            except (TypeError,RecursionError): pass
    return []

def flatten(d,prefix=''):
    out={}
    for k,v in d.items():
        key=prefix+str(k)
        if isinstance(v,dict): out.update(flatten(v,key+'.'))
        elif isinstance(v,(str,int,float,bool)) or v is None: out[key]=v
        else: out[key]=json.dumps(v,ensure_ascii=False)
    return out

def main():
    try: path=get_dataset()
    except Exception as e:
        (RESULTS/'data_audit.json').write_text(json.dumps({'status':'BLOCKED_DATA_DOWNLOAD','error':str(e),'manual_fallback':'Place original JSON at data/raw/formulations.json and rerun.'},indent=2))
        print(e,file=sys.stderr); return 2
    raw=json.loads(path.read_text(encoding='utf-8')); rows=records(raw)
    if not rows:
        audit={'status':'SCHEMA_UNRESOLVED','top_level_type':type(raw).__name__,'top_level_keys':list(raw) if isinstance(raw,dict) else None}
        (RESULTS/'data_audit.json').write_text(json.dumps(audit,indent=2)); return 3
    df=pd.DataFrame([flatten(x) for x in rows]); df.to_csv(RESULTS/'flattened_dataset_audit.csv',index=False)
    rheo=[c for c in df.columns if any(t in c.lower() for t in ('viscos','rheolog','shear'))]
    audit={'status':'DATASET_INSPECTED_TARGET_NOT_CONFIRMED','records':len(df),'columns':list(df.columns),'rheology_related_columns':rheo,'missing_fraction':{k:float(v) for k,v in df.isna().mean().items()},'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'sample_records':df.head(3).where(pd.notna(df.head(3)),None).to_dict(orient='records')}
    (RESULTS/'data_audit.json').write_text(json.dumps(audit,indent=2,default=str))
    report=f'# Dataset audit\n\n- Records detected: {len(df)}\n- Flattened columns: {len(df.columns)}\n- Rheology-related columns: {len(rheo)}\n\n## Target-selection gate\n\nThe exact raw field/curve point for viscosity at 100 s^-1 must be verified before modelling. This script does not guess nested field names or silently substitute another target. Review data_audit.json and flattened_dataset_audit.csv, then implement the target extractor against the confirmed schema.\n'
    (RESULTS/'report.md').write_text(report)
    print(f'Audit complete: {len(df)} records, {len(df.columns)} columns; rheology candidates: {rheo}')
    return 0
if __name__=='__main__': raise SystemExit(main())
