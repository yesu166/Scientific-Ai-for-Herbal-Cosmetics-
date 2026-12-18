"""Reproducible MARS benchmark entry point; executed by GitHub Actions."""
from __future__ import annotations
import json, platform, sys
from pathlib import Path
import joblib, numpy as np, pandas as pd, requests, sklearn
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, train_test_split
from mars import MARSRegressor

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT = ROOT / "results" / "mars"
PROCESSED = ROOT / "data" / "processed"
RAW = RAW_DIR / "LiquidFormulationsDataset_2023.json"
COLLECTION = "7132624"
FEATURES = ["Texapon SB 3 KC","Plantapon ACG 50","Plantapon LC 7","Plantacare 818","Plantacare 2000","Dehyton MC","Dehyton PK 45","Dehyton ML","Dehyton AB 30","Plantapon Amino SCG-L","Plantapon Amino KG-L","Dehyquart A-CA","Luviquat Excellence","Dehyquart CC6","Dehyquart CC7 Benz","Salcare Super 7","Arlypon F","Arlypon TT"]
SEED, TEST_SIZE, RATE = 42, 0.20, 100.0

def number(v):
    if v is None or isinstance(v, bool): return np.nan
    if isinstance(v, (int,float,np.integer,np.floating)): return float(v)
    if isinstance(v,str):
        try: return float(v.strip().replace(",",""))
        except ValueError: return np.nan
    return np.nan

def download():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if RAW.exists() and RAW.stat().st_size > 1000: return RAW
    r=requests.get(f"https://api.figshare.com/v2/collections/{COLLECTION}/articles",timeout=60); r.raise_for_status()
    found=[]
    for article in r.json():
        u=article.get("url")
        if not u: continue
        d=requests.get(u,timeout=60); d.raise_for_status()
        for f in d.json().get("files",[]):
            if f.get("name","").lower()==RAW.name.lower(): found.append(f)
    if not found: raise RuntimeError("Original dataset JSON not found in Figshare collection; no training was performed.")
    f=max(found,key=lambda x:x.get("size",0))
    d=requests.get(f["download_url"],timeout=180); d.raise_for_status()
    RAW.write_bytes(d.content)
    return RAW

def curve_arrays(value):
    if not isinstance(value,list): return None,None
    fields={}
    for item in value:
        if isinstance(item,dict):
            for k,v in item.items(): fields[str(k).lower().strip()]=v
    sr,vis=fields.get("shear_rate"),fields.get("avg_viscosity")
    if not isinstance(sr,list) or not isinstance(vis,list): return None,None
    sr=np.asarray([number(x) for x in sr],float); vis=np.asarray([number(x) for x in vis],float)
    good=np.isfinite(sr)&np.isfinite(vis)&(sr>0)&(vis>0)
    sr,vis=sr[good],vis[good]
    if len(sr)<2: return None,None
    order=np.argsort(sr); return sr[order],vis[order]

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    PROCESSED.mkdir(parents=True,exist_ok=True)
    raw=json.loads(download().read_text(encoding="utf-8"))
    if not isinstance(raw,list): raise RuntimeError("Unexpected dataset root; expected a list.")
    rows=[]; skipped={"not_stable":0,"missing_features":0,"missing_curve":0,"rate_outside_curve":0}
    for i,rec in enumerate(raw):
        if not isinstance(rec,dict): continue
        if rec.get("Stability_Test") not in (True,1,"True","true","TRUE"):
            skipped["not_stable"]+=1; continue
        x={f:number(rec.get(f)) for f in FEATURES}
        if not all(np.isfinite(v) for v in x.values()):
            skipped["missing_features"]+=1; continue
        sr,vis=curve_arrays(rec.get("Rheology_Data"))
        if sr is None: skipped["missing_curve"]+=1; continue
        if RATE<sr.min() or RATE>sr.max(): skipped["rate_outside_curve"]+=1; continue
        # Log-log interpolation, with no extrapolation.
        target=float(np.exp(np.interp(np.log(RATE),np.log(sr),np.log(vis))))
        x["ID"]=rec.get("ID",rec.get("id",i)); x["Viscosity_at_100_s-1"]=target; rows.append(x)
    data=pd.DataFrame(rows)
    if len(data)!=294:
        raise RuntimeError(f"Expected 294 validated rheology rows but reconstructed {len(data)}. Skips={skipped}. Stop to avoid a mismatched benchmark.")
    data.to_csv(OUT/"mars_model_dataset.csv",index=False)
    data.to_csv(PROCESSED/"cleaned_rheology_294.csv",index=False)
    X=data[FEATURES].astype(float); y=data["Viscosity_at_100_s-1"].to_numpy()
    ids=data["ID"].astype(str).to_numpy()
    Xtr,Xte,ytr,yte,idtr,idte=train_test_split(X,y,ids,test_size=TEST_SIZE,random_state=SEED,shuffle=True)
    cv=KFold(n_splits=5,shuffle=True,random_state=SEED)
    params={"max_terms":10,"max_interaction":2,"penalty":3.0,"knot_quantiles":(0.2,0.4,0.6,0.8),"min_samples_leaf":8}
    def score(actual,pred):
        clipped=np.maximum(np.asarray(pred,float),0)
        return {"MAE":float(mean_absolute_error(actual,clipped)),"RMSE":float(np.sqrt(mean_squared_error(actual,clipped))),"R2":float(r2_score(actual,clipped))},clipped
    baseline=DummyRegressor(strategy="median").fit(Xtr,ytr)
    bm,bpred=score(yte,baseline.predict(Xte))
    summaries=[{"model":"Training median baseline","target_mode":"raw",**{f"test_{k}":v for k,v in bm.items()},"basis_terms":0}]
    predictions=pd.DataFrame({"ID":idte,"actual_viscosity_at_100_s-1":yte,"median_baseline_prediction":bpred})
    folds=[]
    for mode in ("raw","log"):
        fit_y=ytr if mode=="raw" else np.log(ytr)
        cvscores=[]
        for fold,(a,b) in enumerate(cv.split(Xtr),1):
            m=MARSRegressor(**params).fit(Xtr.iloc[a].to_numpy(),fit_y[a])
            p=m.predict(Xtr.iloc[b].to_numpy())
            if mode=="log": p=np.exp(np.clip(p,-30,30))
            met,_=score(ytr[b],p); folds.append({"target_mode":mode,"fold":fold,**met}); cvscores.append(met)
        model=MARSRegressor(**params).fit(Xtr.to_numpy(),fit_y)
        p=model.predict(Xte.to_numpy())
        if mode=="log": p=np.exp(np.clip(p,-30,30))
        met,clipped=score(yte,p)
        summaries.append({"model":"Custom MARS","target_mode":mode,**{f"test_{k}":v for k,v in met.items()},
            "basis_terms":int(model.n_terms_),"gcv":float(model.gcv_),
            **{f"cv_{k}_mean":float(np.mean([z[k] for z in cvscores])) for k in ("MAE","RMSE","R2")},
            **{f"cv_{k}_std":float(np.std([z[k] for z in cvscores],ddof=1)) for k in ("MAE","RMSE","R2")}})
        predictions[f"mars_{mode}_prediction"]=clipped
        predictions[f"mars_{mode}_unclipped_prediction"]=p
        joblib.dump(model,OUT/f"mars_{mode}.joblib")
        pd.DataFrame(model.basis_summary(FEATURES)).to_csv(OUT/f"mars_{mode}_basis.csv",index=False)
    summary=pd.DataFrame(summaries); fold_df=pd.DataFrame(folds)
    summary.to_csv(OUT/"mars_test_summary.csv",index=False)
    fold_df.to_csv(OUT/"mars_cv_fold_metrics.csv",index=False)
    predictions.to_csv(OUT/"mars_test_predictions.csv",index=False)
    env={"python":platform.python_version(),"platform":platform.platform(),"numpy":np.__version__,"pandas":pd.__version__,
      "scikit_learn":sklearn.__version__,"joblib":joblib.__version__,"raw_records":len(raw),"model_rows":len(data),
      "train_rows":len(Xtr),"test_rows":len(Xte),"features":FEATURES,"target":"Viscosity_at_100_s-1",
      "target_generation":"log-log interpolation at 100 s^-1, no extrapolation",
      "split":{"test_size":TEST_SIZE,"random_state":SEED,"shuffle":True},
      "cross_validation":{"method":"KFold","splits":5,"shuffle":True,"random_state":SEED,"scope":"training data only"},
      "mars_parameters":{**params,"knot_quantiles":list(params["knot_quantiles"])},
      "skipped_records":skipped,"postprocessing":"Primary predictions clipped at zero; unconstrained predictions retained separately."}
    (OUT/"mars_environment_and_protocol.json").write_text(json.dumps(env,indent=2),encoding="utf-8")
    report=["# MARS viscosity benchmark","",
      "**Experiment status:** Completed by GitHub Actions. The results below are generated from the executed run.",
      "","## Dataset and protocol",f"- Raw formulations: {len(raw)}",f"- Reconstructed rheology rows: {len(data)}",
      f"- Train/test rows: {len(Xtr)}/{len(Xte)}","- Target: viscosity at 100 s^-1, reconstructed by log-log interpolation from source rheology arrays; no extrapolation.",
      "- Split: shuffled 80/20, random state 42 (same holdout policy as Elastic Net/GAM).",
      "- Cross-validation: five-fold shuffled KFold on training rows only, random state 42.",
      f"- Skipped records: {json.dumps(skipped,sort_keys=True)}","",
      "## MARS method and exact settings",
      "- Implementation: custom MARSRegressor in src/mars.py (not the external py-earth package).",
      "- Forward pass: mirrored hinge basis functions at candidate feature quantiles.",
      "- Interactions: pairwise hinge interactions enabled.",
      "- Backward pass: generalized cross-validation (GCV) pruning.",
      "- Least-squares fitting for basis coefficients; no feature scaling.",
      f"- Parameters: {json.dumps({**params,'knot_quantiles':list(params['knot_quantiles'])},sort_keys=True)}",
      "- Both raw-viscosity and natural-log-viscosity target modes were evaluated. Log predictions were exponentiated before scoring.",
      "- Non-negative clipping was applied for primary metrics; unclipped predictions are retained in the prediction CSV.",
      "","## Test-set results","",summary.to_markdown(index=False,floatfmt=".4f"),
      "","## Training-only cross-validation fold results","",fold_df.to_markdown(index=False,floatfmt=".4f"),
      "","## Interpretation and limitations",
      "- Compare with Elastic Net/GAM only under the shared 294-row target set, 235/59 split, random state 42 and training-only five-fold CV.",
      "- Do not tune against the 59-row holdout. These metrics are a benchmark snapshot, not proof of deployment readiness.",
      "- Dataset scope is shampoo/rinse-off surfactant formulations, not herbal/botanical formulations.",
      "- This dataset does not establish long-term shelf stability, product safety, efficacy or causal ingredient effects.",
      "","## Reproducibility",
      "- Cleaned modelling dataset: data/processed/cleaned_rheology_294.csv (also mirrored in results/mars/).",
      "- Exact runtime versions and model settings: mars_environment_and_protocol.json.",
      "- Predictions, fold metrics, basis summaries and serialized models are stored in this directory.",""]
    (OUT/"MARS_BENCHMARK.md").write_text("\n".join(report),encoding="utf-8")
    print(summary.to_string(index=False))
    print(f"SUCCESS: MARS outputs written to {OUT}")

if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(f"MARS TRAINING FAILED: {exc}",file=sys.stderr)
        raise
