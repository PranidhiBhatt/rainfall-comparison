"""M14.2-M14.5: approved city-specific empirical quantile mapping.
Run from rainfall-comparison root. No prior files are modified.
python scripts/quantile_mapping.py --self-test
python scripts/quantile_mapping.py
"""
from pathlib import Path
from datetime import date
import argparse
import csv
import hashlib
import json
import platform
import subprocess
import tempfile
import shutil
import sys

import numpy as np
import pandas as pd
import scipy
from scipy.stats import ks_2samp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import analyze_grid_seasonal as m11

BASE = "eb8d98a62c7712008bfeccbc455b2799c79b4ded"
TAGS = {"m9-complete":"1f8ac1661dd15cd4fd17e40afb5e49130aa2de15",
        "m10-complete":"09f2d8a7e7598c60ca9e5f220a5f52053ee1af7b",
        "m11-complete":"a419d627559c34e31c0384329607fa6f3bf37226",
        "m12-complete":"ac6aafffee065a5f741fab8ff7564ea417259d8a",
        "m13-complete":BASE}
CITIES = ["Mumbai","Kochi","Chennai","Surat","Bhopal","Jabalpur","Ahmedabad","Rajkot",
          "Indore","Raipur","Vadodara","Kanpur","Nagpur","Nashik","Guwahati","Agra"]
MAPPED = dict(zip(CITIES,[4,1,3,4,3,4,3,2,4,2,4,3,4,2,6,2]))
RETAINED = dict(zip(CITIES,[2,0,1,3,3,4,3,2,4,2,4,3,4,2,6,2]))
SUPPORTED = [c for c in CITIES if RETAINED[c]]
SCOPE = "secondary_nearby_grid_cell_proxy_not_municipal"
PRIMARY = "primary_municipal_footprint"
PRIMARY_FILE = "results/m12/daily_series/city_daily_rainfall.csv"
PROXY_FILE = "results/m12/kochi_proxy/daily_series.csv"
PROXY_META = "results/m12/kochi_proxy/proxy_metadata.json"
CAL = pd.date_range("2015-01-01","2020-12-31")
TEST = pd.date_range("2021-01-01","2023-12-31")
ALL = CAL.append(TEST)
SEASONS = {"JJAS":(6,7,8,9), "OND":(10,11,12), "annual":tuple(range(1,13))}
THRESHOLDS = (2.5,10,25,65)
EVENTS = (10,25)
MIN_POS = 20
QUANTILES = (0,.05,.25,.5,.75,.90,.95,.99,1)
EPS = 1e-12  # numerical classification tolerance only, never a rainfall threshold
CONFIG = {
    "method":"zero_preserving_empirical_quantile_knots_v1",
    "calibration_start":str(CAL[0].date()),"calibration_end":str(CAL[-1].date()),
    "evaluation_start":str(TEST[0].date()),"evaluation_end":str(TEST[-1].date()),
    "calibration_days":len(CAL),"evaluation_days":len(TEST),
    "models":"one annual model per supported city; proxy separate",
    "plotting_positions":"(i-0.5)/n; midpoint of tied source ranks",
    "target_inverse":"linear interpolation on all sorted target values; endpoint clamping in probability space",
    "interpolation":"piecewise linear between unique positive source knots plus (0,0)",
    "zero":"source exact zero remains zero; target zeros included; no stochastic occurrence adjustment",
    "upper_tail":"mapped maximum plus original excess (unit slope)",
    "lower_tail":"linear from origin to smallest positive source knot",
    "missing":"NaN preserved; no imputation",
    "min_positive_per_dataset":MIN_POS,"minimum_paired_calibration":len(CAL),
    "wet_threshold_mm":2.5,"p95_min_wet":20,"p99_min_wet":100,
    "event_thresholds_mm":list(THRESHOLDS),"agreement_thresholds_mm":list(EVENTS),
    "summary_delta_tolerance":EPS,
    "all_day_quantile_probabilities":list(QUANTILES),
    "evaluation_seasons":list(SEASONS),"minimum_coverage_fraction":.9
}
COLORS = {"IPED":"#2563a5","Original IMD":"#d97706","Corrected IMD":"#07857d"}
plt.rcParams.update({"font.size":10,"axes.titlesize":10,"axes.labelsize":10,
                     "figure.dpi":120,"axes.spines.top":False,"axes.spines.right":False})

def require(ok,msg):
    if not ok: raise ValueError(msg)

def log(msg): print(msg,flush=True)
def git(root,*args):
    return subprocess.check_output(["git",*args],cwd=root).decode("utf-8").strip()

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")

def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")

def load(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def table(p,df):
    p.parent.mkdir(parents=True,exist_ok=True)
    df.to_csv(p,index=False,lineterminator="\n")
def write_text(p,s):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(s,encoding="utf-8")

def check_git(root):
    require(git(root,"branch","--show-current")=="main","Expected main branch")
    require(git(root,"rev-parse","HEAD")==BASE,"M13 baseline HEAD mismatch")
    for t,h in TAGS.items():
        require(git(root,"rev-parse",t+"^{commit}")==h,f"Tag mismatch: {t}")
    require(not git(root,"diff","--name-status","HEAD","--"),"Historical tracked file changes")
    require(not git(root,"diff","--cached","--name-status","HEAD","--"),"Staged changes present")
    # Untracked new script is expected; no historical file is written by this program.

def baseline(root):
    check_git(root)
    tracked=subprocess.check_output(["git","ls-tree","-r","--name-only","-z",BASE],cwd=root).decode("utf-8")
    names={s for s in tracked.split("\0") if s}
    for d in ("docs","results","data/m9/common_grid","data/m9/processed","data/m12"):
        for p in (root/d).rglob("*"):
            if p.is_file(): names.add(p.relative_to(root).as_posix())
    old={}
    for k,n in ((11,23),(12,51),(13,246)):
        manifest=load(root/f"docs/m{k}/protected_input_sha256.json")
        require(isinstance(manifest,dict) and len(manifest)==n,f"M{k} manifest format/count")
        old[k]={p.replace("\\","/"):h for p,h in manifest.items()}
        names.update(old[k])
    out={}
    for name in sorted(names):
        p=(root/name).resolve()
        require(p.is_relative_to(root.resolve()) and p.is_file(),f"Missing/unsafe historical file: {name}")
        out[name]=sha(p)
    for k,manifest in old.items():
        exceptions={"README.md","PROGRESS.md"} if k==13 else set()
        for p,h in manifest.items():
            if p not in exceptions: require(out[p]==h,f"M{k} historical hash changed: {p}")
        log(f"M{k} historical manifest: {len(manifest)-len(exceptions)}/{len(manifest)-len(exceptions)} unchanged"
            + ("; 2 authorized documentation updates anchored by M13 Git commit" if exceptions else ""))
    log(f"M14 historical snapshot: {len(out)} files")
    return out

def verify_baseline(root,manifest):
    for p,h in manifest.items():
        require((root/p).is_file() and sha(root/p)==h,f"Protected file changed: {p}")
    check_git(root)
    log(f"Protected historical snapshot: {len(manifest)}/{len(manifest)} PASS")

def parse_number(s):
    if s is None or s.strip()=="" or s.strip().lower()=="nan": return np.nan
    value=float(s)
    require(np.isfinite(value) and value>=0,f"Invalid rainfall: {s}")
    return value

def bool_value(s):
    v=str(s).strip().lower()
    require(v in ("true","false","1","0"),f"Invalid validity flag {s}")
    return v in ("true","1")

def status(city):
    if not RETAINED[city]: return "unavailable_no_complete_common_cell"
    return "reduced_mapped_footprint" if RETAINED[city]<MAPPED[city] else "full_mapped_footprint"

def check_proxy(root):
    m=load(root/PROXY_META)
    require(m["status"]=="available" and m["scope"]==SCOPE and
            np.isclose(m["target_lat"],10,rtol=0,atol=1e-10) and
            np.isclose(m["target_lon"],76.5,rtol=0,atol=1e-10) and
            np.isclose(m["distance_km"],23.451,rtol=0,atol=.001) and
            m["original_mapped_cell"] is False,"Kochi proxy metadata changed")
    return m

def read_input(path,proxy,phase):
    """Explicit phase allowlists. Do not parse evaluation IPED or paired-valid fields
    during fit/application. Full-file hashing elsewhere is integrity-only.
    """
    require(phase in ("calibration","apply","evaluate"),"Unknown phase")
    expected=CAL if phase=="calibration" else TEST
    cities=["Kochi"] if proxy else CITIES
    first=expected[0].date(); last=expected[-1].date()
    records=[]
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.DictReader(f)
        needed={"city","date","imd_mm"} | ({"scope"} if proxy else
                  {"primary_status","mapped_cells","retained_cells","retained_area_pct"})
        if phase!="apply": needed|={"iped_mm","paired_valid"}
        if not proxy and phase!="apply": needed|={"paired_area_pct_of_retained"}
        require(needed.issubset(reader.fieldnames or []),f"Missing columns: {path}")
        for r in reader:
            d=date.fromisoformat(r["date"])
            require(ALL[0].date()<=d<=ALL[-1].date(),f"Out-of-study date: {d}")
            if not first<=d<=last: continue
            c=r["city"]; require(c in cities,f"Unexpected city: {c}")
            supported=proxy or bool(RETAINED[c])
            rec={"city":c,"date":d.isoformat(),"scope":SCOPE if proxy else PRIMARY,
                 "primary_status":"unavailable_no_complete_common_cell" if proxy else status(c)}
            if proxy:
                require(r["scope"]==SCOPE,"Proxy scope mismatch")
            else:
                require(r["primary_status"]==status(c) and int(r["mapped_cells"])==MAPPED[c] and
                        int(r["retained_cells"])==RETAINED[c],f"Footprint changed: {c}")
                rec.update(mapped_cells=MAPPED[c],retained_cells=RETAINED[c],
                           retained_area_pct=float(r["retained_area_pct"]))
                require(np.isfinite(rec["retained_area_pct"]) and 0<=rec["retained_area_pct"]<=100+1e-8,
                        f"Invalid retained area: {c}")
                if phase!="apply" and supported:
                    require(np.isclose(float(r["paired_area_pct_of_retained"]),100,rtol=0,atol=1e-8),
                            f"Retained support changed: {c}/{d}")
            rec["imd_mm"]=parse_number(r["imd_mm"])
            require(np.isfinite(rec["imd_mm"])==supported,f"IMD support changed: {c}/{d}")
            if phase!="apply":
                rec["iped_mm"]=parse_number(r["iped_mm"])
                rec["paired_valid"]=bool_value(r["paired_valid"])
                require(np.isfinite(rec["iped_mm"])==supported and rec["paired_valid"]==supported,
                        f"IPED/paired support changed: {c}/{d}")
            records.append(rec)
    df=pd.DataFrame(records)
    require(len(df)==len(cities)*len(expected),f"{phase} record count: {path}")
    require(not df.duplicated(["city","date"]).any(),f"Duplicate {phase} dates")
    for c in cities:
        g=df[df.city.eq(c)]
        require(pd.DatetimeIndex(pd.to_datetime(g.date)).sort_values().equals(expected),f"{phase} date mismatch: {c}")
        if not proxy: require(g.retained_area_pct.nunique()==1,f"Varying retained area: {c}")
    return pd.concat([df[df.city.eq(c)].sort_values("date") for c in cities],ignore_index=True)

def fit_mapping(imd,iped,*,min_positive=MIN_POS):
    """Return JSON-serializable sorted calibration distributions and unique mapping knots."""
    s=np.asarray(imd,dtype=float); t=np.asarray(iped,dtype=float)
    require(s.ndim==t.ndim==1 and len(s)==len(t) and len(s)>0,"Calibration shape mismatch")
    require(np.isfinite(s).all() and np.isfinite(t).all() and (s>=0).all() and (t>=0).all(),
            "Invalid calibration rainfall")
    s=np.sort(s); t=np.sort(t); n=len(s)
    counts={"paired_days":n,"imd_zero_days":int((s==0).sum()),"iped_zero_days":int((t==0).sum()),
            "imd_positive_days":int((s>0).sum()),"iped_positive_days":int((t>0).sum()),
            "imd_wet_days":int((s>=2.5).sum()),"iped_wet_days":int((t>=2.5).sum())}
    out={"diagnostics":counts,"imd_sorted":s.tolist(),"iped_sorted":t.tolist()}
    if min(counts["imd_positive_days"],counts["iped_positive_days"])<min_positive:
        return {**out,"status":"insufficient_positive_samples","x_knots":[],"y_knots":[],"p_knots":[]}
    unique,num=np.unique(s,return_counts=True)
    mid=(np.cumsum(num)-num/2)/n
    positive=unique>0
    p=mid[positive]; x=unique[positive]
    target_p=(np.arange(n)+.5)/n
    y=np.interp(p,target_p,t)
    require((np.diff(y)>=0).all() and (y>=0).all(),"Nonmonotonic calibration")
    return {**out,"status":"fitted","x_knots":[0.]+x.tolist(),"y_knots":[0.]+y.tolist(),
            "p_knots":[None]+p.tolist()}

def transform(model,values):
    v=np.asarray(values,dtype=float)
    require(not np.isinf(v).any() and not (v<0).any(),"Negative/infinite application input")
    out=np.full(v.shape,np.nan)
    flag=np.full(v.shape,"missing_input",dtype=object)
    good=np.isfinite(v)
    if model["status"]!="fitted":
        flag[good]="model_unavailable"; return out,flag
    x=np.array(model["x_knots"]); y=np.array(model["y_knots"])
    require(len(x)==len(y)>=2 and x[0]==y[0]==0 and (np.diff(x)>0).all() and
            (np.diff(y)>=0).all(),"Invalid frozen knots")
    out[good]=np.interp(v[good],x,y)
    flag[good]="within_calibration_range"
    zero=good&(v==0); below=good&(v>0)&(v<x[1]); above=good&(v>x[-1])
    out[zero]=0.; flag[zero]="exact_zero_preserved"
    flag[below]="lower_positive_interpolation"
    out[above]=y[-1]+(v[above]-x[-1]); flag[above]="upper_tail_extrapolation"
    require(np.isfinite(out[good]).all() and (out[good]>=0).all(),"Invalid mapped values")
    return out,flag

def key_for(city,proxy): return "kochi_proxy" if proxy else "primary_"+city.lower()
def base_model(city,proxy):
    return {"city":city,"scope":SCOPE if proxy else PRIMARY,"config":CONFIG,"schema_version":1}

def fit_stage(root,res):
    """No evaluation rainfall supplied to fit_mapping; only dates in CAL."""
    index={}; diagnostics=[]
    for proxy,rel in ((False,PRIMARY_FILE),(True,PROXY_FILE)):
        df=read_input(root/rel,proxy,"calibration")
        sub=res/"kochi_proxy" if proxy else res
        table(sub/"calibration/daily_series.csv",df)
        for c,g in df.groupby("city",sort=False):
            require(len(g)==2192,"Calibration city days")
            key=key_for(c,proxy); model=base_model(c,proxy)
            if not proxy and c=="Kochi":
                model.update(status="unavailable_primary_footprint",diagnostics={"paired_days":0},
                             x_knots=[],y_knots=[],p_knots=[],imd_sorted=[],iped_sorted=[])
            else:
                model.update(fit_mapping(g.imd_mm.to_numpy(float),g.iped_mm.to_numpy(float)))
            model["model_id"]=key+"_"+hashlib.sha256(canonical(model)).hexdigest()[:20]
            p=sub/"models"/(key+".json"); dump(p,model)
            index[key]={"path":p.relative_to(res).as_posix(),"sha256":sha(p),"model_id":model["model_id"]}
            diagnostics.append({"city":c,"scope":model["scope"],"model_id":model["model_id"],
                                "status":model["status"],**model["diagnostics"]})
            if model["status"]=="fitted":
                table(sub/"calibration"/(key+"_knots.csv"),
                      pd.DataFrame({"imd_mm":model["x_knots"],"mapped_mm":model["y_knots"],
                                    "imd_plotting_position":model["p_knots"]}))
        require(int(df.paired_valid.sum())==(2192 if proxy else 32880),"Calibration paired count")
    d=pd.DataFrame(diagnostics)
    for proxy in (False,True):
        sub=res/"kochi_proxy" if proxy else res
        table(sub/"calibration/diagnostics.csv",d[d.scope.eq(SCOPE if proxy else PRIMARY)])
    dump(res/"models/frozen_model_index.json",index)
    log(f"Calibration: 35,072 primary rows, 32,880 paired; 2,192 separate proxy rows. Fitted models: {sum(x['status']=='fitted' for x in diagnostics)}")
    return index

def frozen_models(res,index):
    require(load(res/"models/frozen_model_index.json")==index,"Frozen model index changed")
    models={}
    for k,v in index.items():
        p=res/v["path"]; require(sha(p)==v["sha256"],f"Frozen model hash changed: {k}")
        m=load(p); mid=m.pop("model_id")
        require(mid==v["model_id"]==k+"_"+hashlib.sha256(canonical(m)).hexdigest()[:20],
                f"Model ID mismatch: {k}")
        m["model_id"]=mid
        require(m["config"]==CONFIG,"Frozen configuration differs")
        models[k]=m
    return models

def apply_stage(root,res,index):
    """Application phase never receives evaluation IPED values or paired-valid flags."""
    models=frozen_models(res,index)
    files={}
    for proxy,rel in ((False,PRIMARY_FILE),(True,PROXY_FILE)):
        sub=res/"kochi_proxy" if proxy else res
        df=read_input(root/rel,proxy,"apply")
        require("iped_mm" not in df and "paired_valid" not in df,"Evaluation reference leaked into application")
        frames=[]
        for c,g in df.groupby("city",sort=False):
            m=models[key_for(c,proxy)]; a=g.copy()
            a=a.rename(columns={"imd_mm":"original_imd_mm"})
            a["corrected_imd_mm"],a["mapping_flag"]=transform(m,a.original_imd_mm.to_numpy(float))
            a["model_id"]=m["model_id"]; a["model_status"]=m["status"]
            a["correction_valid"]=np.isfinite(a.corrected_imd_mm)
            frames.append(a)
        out=pd.concat(frames,ignore_index=True)
        p=sub/"evaluation/correction_only.csv"; table(p,out)
        files[p.relative_to(res).as_posix()]=sha(p)
    dump(res/"evaluation/frozen_correction_sha256.json",files)
    frozen_models(res,index)
    log("Independent correction generated and checksummed BEFORE IPED evaluation is read.")
    return files

def read_frozen_correction(p):
    # Float(string) round-trips stored values without deprecated pandas float_precision.
    return pd.read_csv(p,converters={k:parse_number for k in ("original_imd_mm","corrected_imd_mm")},
                       dtype={"date":str})

def evaluate_stage(root,res,index,hashes):
    models=frozen_models(res,index)
    require(load(res/"evaluation/frozen_correction_sha256.json")==hashes,"Correction index differs")
    outputs={}
    for proxy,rel in ((False,PRIMARY_FILE),(True,PROXY_FILE)):
        sub=res/"kochi_proxy" if proxy else res
        p=sub/"evaluation/correction_only.csv"
        require(sha(p)==hashes[p.relative_to(res).as_posix()],"Correction changed before scoring")
        frozen=read_frozen_correction(p)
        ref=read_input(root/rel,proxy,"evaluate")
        require(len(ref)==len(frozen),"Evaluation inventory size")
        require(ref[["city","date"]].equals(frozen[["city","date"]]),"Evaluation date/city alignment")
        require(np.array_equal(ref.imd_mm.to_numpy(float),frozen.original_imd_mm.to_numpy(float),equal_nan=True),
                "Original rainfall changed during application")
        daily=frozen.copy()
        daily["iped_mm"]=ref.iped_mm.to_numpy(float)
        daily["paired_valid"]=ref.paired_valid.to_numpy(bool)
        daily["comparison_valid"]=daily.paired_valid & np.isfinite(daily.corrected_imd_mm)
        require(int(daily.paired_valid.sum())==(1095 if proxy else 16425),"Independent paired count")
        for c,g in daily.groupby("city",sort=False):
            m=models[key_for(c,proxy)]
            z,flag=transform(m,g.original_imd_mm.to_numpy(float))
            require(np.array_equal(z,g.corrected_imd_mm.to_numpy(float),equal_nan=True)
                    and np.array_equal(flag,g.mapping_flag.to_numpy()),"Frozen output does not reproduce")
        cols=["city","date","scope","iped_mm","original_imd_mm","corrected_imd_mm"]
        daily=daily[cols+[c for c in daily if c not in cols]]
        table(sub/"corrected_daily_series/city_daily_rainfall.csv",daily)
        stats,improvements,qtable,diag=statistics(daily)
        table(sub/"city_statistics/seasonal_statistics.csv",stats)
        table(sub/"city_statistics/before_after_improvements.csv",improvements)
        table(sub/"city_statistics/all_day_quantiles.csv",qtable)
        table(sub/"evaluation/tail_and_occurrence_diagnostics.csv",diag)
        summaries=summarize(improvements)
        table(sub/"tables/equal_city_improvements.csv" if not proxy else sub/"tables/proxy_improvements.csv",summaries)
        outputs[proxy]=(daily,stats,improvements,qtable,diag,summaries)
    frozen_models(res,index)
    for p,h in hashes.items(): require(sha(res/p)==h,"Frozen correction changed after scoring")
    log("Evaluation: 17,520 primary records, 16,425 paired; 1,095 separate proxy records. Models/corrections unchanged.")
    return outputs

EXTRA=["mean_bias","mae","rmse","iped_total","imd_total","total_diff",
       "iped_zero_days","imd_zero_days","iped_wet_days","imd_wet_days","p95_diff","p99_diff","cdf_ks_distance"]
FIELDS=list(m11.FIELDS)+EXTRA

def metric_row(x,y,calendar):
    n=len(x); eligible=m11.eligible(n,calendar)
    r={"calendar_days":calendar,"comparison_days":n,"coverage_pct":100*n/calendar,"eligible":eligible}
    r.update({k:np.nan for k in FIELDS})
    if not eligible:return r
    r.update(m11.cell_stats(x,y))
    err=y-x
    r.update(mean_bias=float(err.mean()),mae=float(np.abs(err).mean()),rmse=float(np.sqrt(np.mean(err**2))),
             iped_zero_days=int((x==0).sum()),imd_zero_days=int((y==0).sum()),
             iped_wet_days=int((x>=2.5).sum()),imd_wet_days=int((y>=2.5).sum()),
             p95_diff=r["imd_p95"]-r["iped_p95"],p99_diff=r["imd_p99"]-r["iped_p99"],
             cdf_ks_distance=float(ks_2samp(x,y,method="asymp").statistic))
    if n==calendar:r.update(iped_total=float(x.sum()),imd_total=float(y.sum()),total_diff=float(err.sum()))
    return r

def improvement_specs():
    spec={f"freq_diff_{m11.tag(t)}":"absolute_error" for t in THRESHOLDS}
    for t in EVENTS:
        spec.update({f"hit_rate_{t}":"higher",f"far_{t}":"lower",f"f1_{t}":"higher"})
    spec.update(mean_bias="absolute_error",mean_ratio="ratio_error",mae="lower",rmse="lower",
                pearson="higher",spearman="higher",p95_diff="absolute_error",p99_diff="absolute_error",
                cdf_ks_distance="lower",total_diff="absolute_error")
    return spec

def improvement(a,b,direction):
    if not (np.isfinite(a) and np.isfinite(b)):return np.nan
    if direction=="absolute_error":return abs(a)-abs(b)
    if direction=="ratio_error":return abs(a-1)-abs(b-1)
    return b-a if direction=="higher" else a-b

def classify(z):
    if not np.isfinite(z):return "undefined"
    return "improved" if z>EPS else "deteriorated" if z<-EPS else "unchanged"

def statistics(daily):
    stats=[]; improvements=[]; quant=[]; diagnostics=[]
    for city,g in daily.groupby("city",sort=False):
        month=pd.to_datetime(g.date).dt.month
        for season,months in SEASONS.items():
            a=g[month.isin(months)]; calendar=len(a)
            require(calendar=={"JJAS":366,"OND":276,"annual":1095}[season],"Season calendar mismatch")
            meta={"city":city,"scope":g.scope.iloc[0],"season":season,"model_id":g.model_id.iloc[0],
                  "model_status":g.model_status.iloc[0],"primary_status":g.primary_status.iloc[0]}
            if "mapped_cells" in g:
                for k in ("mapped_cells","retained_cells","retained_area_pct"):meta[k]=g[k].iloc[0]
            valid=a.comparison_valid.to_numpy(bool)
            x=a.iped_mm.to_numpy(float)[valid]; raw=a.original_imd_mm.to_numpy(float)[valid]
            corr=a.corrected_imd_mm.to_numpy(float)[valid]
            r=metric_row(x,raw,calendar); c=metric_row(x,corr,calendar)
            for variant,s in (("original",r),("corrected",c)):
                stats.append({**meta,"variant":variant,"source_paired_days":int(a.paired_valid.sum()),**s})
            for k,direction in improvement_specs().items():
                z=improvement(r[k],c[k],direction)
                improvements.append({**meta,"metric":k,"direction":direction,"original":r[k],"corrected":c[k],
                                     "improvement":z,"classification":classify(z)})
            for q in QUANTILES:
                vals=[float(np.quantile(v,q,method="linear")) for v in (x,raw,corr)] if r["eligible"] else [np.nan]*3
                quant.append({**meta,"probability":q,"iped_mm":vals[0],"original_imd_mm":vals[1],
                              "corrected_imd_mm":vals[2],"original_error_mm":vals[1]-vals[0],
                              "corrected_error_mm":vals[2]-vals[0]})
            row={**meta,"calendar_days":calendar,"source_paired_days":int(a.paired_valid.sum()),
                 "comparison_days":int(valid.sum())}
            for flag in ("exact_zero_preserved","lower_positive_interpolation","within_calibration_range",
                         "upper_tail_extrapolation","missing_input","model_unavailable"):
                row[flag]=int(a.mapping_flag.eq(flag).sum())
            for name,v in (("iped",x),("original",raw),("corrected",corr)):
                row[name+"_zero_days"]=int((v==0).sum()) if len(v) else np.nan
                row[name+"_wet_days"]=int((v>=2.5).sum()) if len(v) else np.nan
            diagnostics.append(row)
    return tuple(pd.DataFrame(x) for x in (stats,improvements,quant,diagnostics))

def summarize(imps):
    rows=[]
    for (season,k),g in imps.groupby(["season","metric"],sort=False):
        good=g[np.isfinite(g.improvement)]
        n=len(good)
        rows.append({"season":season,"metric":k,"defined_comparisons":n,
                     "mean_original":good.original.mean(),"mean_corrected":good.corrected.mean(),
                     "mean_improvement":good.improvement.mean(),
                     "improved":int(g.classification.eq("improved").sum()),
                     "deteriorated":int(g.classification.eq("deteriorated").sum()),
                     "unchanged":int(g.classification.eq("unchanged").sum()),
                     "undefined":int(g.classification.eq("undefined").sum())})
    return pd.DataFrame(rows)

def save(fig,out,name):
    out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/name,dpi=220,bbox_inches="tight",facecolor="white")
    plt.close(fig)

def ecdf(ax,v,label,color,**kwargs):
    if len(v):
        v=np.sort(v); ax.step(v,np.arange(1,len(v)+1)/len(v),where="post",label=label,color=color,**kwargs)
def cities_grid(title):
    fig,axes=plt.subplots(4,4,figsize=(15,12),layout="constrained",sharex=False)
    fig.suptitle(title,fontsize=15,fontweight="bold")
    return fig,axes.ravel()
def no_data(ax):
    ax.text(.5,.5,"Unavailable",transform=ax.transAxes,ha="center",va="center",color="#64748b")
    ax.set_xticks([]);ax.set_yticks([])
def calibration_figures(res,models):
    out=res/"figures"
    maxrain=max([max(m["imd_sorted"]+m["iped_sorted"],default=0) for k,m in models.items() if k.startswith("primary_")]+[1])
    for mode in ("cdf","mapping"):
        title="Calibration (2015–2020) | "+("empirical distributions" if mode=="cdf" else "frozen city quantile mappings")
        fig,axes=cities_grid(title)
        for c,ax in zip(CITIES,axes):
            m=models[key_for(c,False)]; ax.set_title(c)
            if m["status"]!="fitted":no_data(ax);continue
            if mode=="cdf":
                ecdf(ax,np.array(m["iped_sorted"]),"IPED",COLORS["IPED"])
                ecdf(ax,np.array(m["imd_sorted"]),"IMD",COLORS["Original IMD"])
                ax.set_ylim(0,1.02)
            else:
                x=np.array(m["x_knots"]);y=np.array(m["y_knots"])
                ax.plot([0,maxrain],[0,maxrain],"--",color="#94a3b8",lw=1,label="1:1")
                ax.plot(x,y,color=COLORS["Corrected IMD"],label="Frozen mapping")
                if x[-1]<maxrain:ax.plot([x[-1],maxrain],[y[-1],y[-1]+maxrain-x[-1]],":",color=COLORS["Corrected IMD"],label="Tail rule")
                ax.set_yscale("symlog",linthresh=1);ax.set_ylabel("Mapped mm")
            ax.set_xscale("symlog",linthresh=1);ax.set_xlim(0,maxrain*1.02);ax.grid(alpha=.16)
            if mode=="cdf":ax.set_ylabel("CDF")
            ax.set_xlabel("Rainfall (mm)")
            if c=="Mumbai":ax.legend(fontsize=7)
        save(fig,out,"01_calibration_ecdf.png" if mode=="cdf" else "02_frozen_mappings.png")

def evaluation_ecdf(res,daily):
    fig,axes=cities_grid("Independent evaluation (2021–2023) | all-day distributions")
    maximum=float(daily[["iped_mm","original_imd_mm","corrected_imd_mm"]].max().max())
    for c,ax in zip(CITIES,axes):
        g=daily[daily.city.eq(c)&daily.comparison_valid];ax.set_title(c)
        if g.empty:no_data(ax);continue
        for col,label in zip(("iped_mm","original_imd_mm","corrected_imd_mm"),COLORS):
            ecdf(ax,g[col].to_numpy(float),label,COLORS[label],lw=1.3)
        ax.set_xscale("symlog",linthresh=1);ax.set_xlim(0,maximum*1.02);ax.set_ylim(0,1.02)
        ax.set_xlabel("Rainfall (mm)");ax.set_ylabel("CDF");ax.grid(alpha=.15)
        if c=="Mumbai":ax.legend(fontsize=7)
    save(fig,res/"figures","03_evaluation_ecdf.png")

def matrix(df,season,metrics,col):
    return np.array([[df.loc[(df.city.eq(c))&(df.season.eq(season))&(df.metric.eq(k)),col].iloc[0]
                      for k in metrics] for c in CITIES],float)
def heatmap(fig,ax,a,labels,title,scale,unit):
    cmap=plt.get_cmap("RdBu").copy();cmap.set_bad("#e5e7eb")
    im=ax.imshow(np.ma.masked_invalid(a),cmap=cmap,norm=TwoSlopeNorm(vmin=-scale,vcenter=0,vmax=scale),aspect="auto")
    ax.set_xticks(range(len(labels)),labels,rotation=35,ha="right");ax.set_yticks(range(len(CITIES)),CITIES)
    ax.set_title(title)
    for i in range(a.shape[0]):
        for j in range(a.shape[1]):
            v=a[i,j]
            ax.text(j,i,"NA" if not np.isfinite(v) else f"{v:.2f}",ha="center",va="center",fontsize=6.7,
                    color="white" if np.isfinite(v) and abs(v)>.66*scale else "#1f2937")
    fig.colorbar(im,ax=ax,shrink=.66,label=unit)
def heatmaps(res,imps):
    out=res/"figures"
    groups=[("04_event_frequency_error.png",[f"freq_diff_{m11.tag(t)}" for t in THRESHOLDS],
             ["2.5","10","25","65"],"Signed frequency error (IMD − IPED)","pp","before_after"),
            ("05_event_frequency_improvement.png",[f"freq_diff_{m11.tag(t)}" for t in THRESHOLDS],
             ["2.5","10","25","65"],"Reduction in absolute frequency error","pp","improvement"),
            ("07_event_agreement_improvement.png",[f"{k}_{t}" for t in EVENTS for k in ("hit_rate","far","f1")],
             ["HR 10","FAR 10","F1 10","HR 25","FAR 25","F1 25"],"Event agreement improvement (positive = better)","score","improvement")]
    for name,keys,labels,title,unit,kind in groups:
        cols=["original","corrected"] if kind=="before_after" else ["improvement"]
        fig,axs=plt.subplots(len(cols),3,figsize=(16,7*len(cols)),squeeze=False,layout="constrained")
        arrays=[matrix(imps,s,keys,col) for col in cols for s in SEASONS]
        vals=np.concatenate([a.ravel() for a in arrays]);finite=vals[np.isfinite(vals)]
        scale=max(float(abs(finite).max()) if len(finite) else 0,.01)
        for i,ax in enumerate(axs.ravel()):
            heatmap(fig,ax,arrays[i],labels,list(SEASONS)[i%3]+" | "+cols[i//3],scale,unit)
        fig.suptitle("Independent 2021–2023 | "+title,fontsize=15,fontweight="bold")
        save(fig,out,name)

def f1_figure(res,stats):
    fig,axs=plt.subplots(2,3,figsize=(15,9),layout="constrained",sharex=True,sharey=True)
    for i,t in enumerate(EVENTS):
        for j,s in enumerate(SEASONS):
            ax=axs[i,j]
            for variant,label,marker in (("original","Original IMD","o"),("corrected","Corrected IMD","s")):
                z=stats[(stats.variant.eq(variant))&(stats.season.eq(s))].set_index("city").reindex(CITIES)
                ax.scatter(z[f"f1_{t}"],range(len(CITIES)),color=COLORS[label],marker=marker,s=24,label=label)
            ax.set_yticks(range(len(CITIES)),CITIES);ax.invert_yaxis() if i==0 and j==0 else None
            ax.set_xlim(-.03,1.03);ax.grid(alpha=.18);ax.set_title(f"{s} | ≥{t} mm")
            if i==1:ax.set_xlabel("F1")
            if i==0 and j==0:ax.legend(fontsize=8)
    fig.suptitle("Independent 2021–2023 | F1 before and after correction",fontsize=15,fontweight="bold")
    save(fig,res/"figures","06_f1_before_after.png")

def amount_figure(res,stats):
    for kind,keys,title,filename in (("bias",["mean_bias"],"Mean signed bias (mm/day)","08_mean_bias.png"),
                                     ("percentiles",[95,99],"Wet-day percentiles (mm)","09_wet_day_percentiles.png")):
        fig,axs=plt.subplots(len(keys),3,figsize=(15,6*len(keys)),squeeze=False,layout="constrained",sharey=True)
        for i,k in enumerate(keys):
            if kind=="percentiles":
                values=stats[[f"iped_p{k}",f"imd_p{k}"]].to_numpy(float)
                finite=values[np.isfinite(values)]; lim=max(1,float(finite.max())*1.05) if len(finite) else 1
            else:
                finite=stats[k].dropna().to_numpy();lim=max(.01,float(abs(finite).max())*1.05) if len(finite) else 1
            for j,s in enumerate(SEASONS):
                ax=axs[i,j]; a=stats[stats.season.eq(s)]
                for var,label,marker in (("original","Original IMD","o"),("corrected","Corrected IMD","s")):
                    z=a[a.variant.eq(var)].set_index("city").reindex(CITIES)
                    v=z[k] if kind=="bias" else z[f"imd_p{k}"]
                    ax.scatter(v,range(len(CITIES)),color=COLORS[label],s=25,marker=marker,label=label)
                    if kind=="percentiles" and var=="original":
                        ax.scatter(z[f"iped_p{k}"],range(len(CITIES)),color=COLORS["IPED"],s=25,marker="D",label="IPED")
                ax.set(xlim=(-lim,lim) if kind=="bias" else (0,lim),title=s+(f" | P{k}" if kind=="percentiles" else ""))
                if kind=="bias":ax.axvline(0,color="#64748b",lw=.8)
                ax.set_yticks(range(len(CITIES)),CITIES);ax.grid(alpha=.18)
                if i==0 and j==0:ax.invert_yaxis();ax.legend(fontsize=8)
        fig.suptitle("Independent 2021–2023 | "+title,fontsize=15,fontweight="bold")
        save(fig,res/"figures",filename)

def daily_figure(res,daily,proxy=False):
    names=["Kochi"] if proxy else ["Mumbai","Bhopal"] # fixed before evaluation
    fig,axs=plt.subplots(len(names),1,figsize=(14,3.8*len(names)),squeeze=False,layout="constrained",sharex=True)
    for c,ax in zip(names,axs.ravel()):
        g=daily[daily.city.eq(c)]; d=pd.to_datetime(g.date)
        for col,label in zip(("iped_mm","original_imd_mm","corrected_imd_mm"),COLORS):
            ax.plot(d,g[col],label=label,color=COLORS[label],lw=.85,alpha=.8)
        ax.set_title("Kochi nearby-cell proxy (not municipal)" if proxy else c)
        ax.set_ylabel("Daily rainfall (mm)");ax.grid(alpha=.18);ax.legend(ncol=3,fontsize=8)
    fig.suptitle("Independent daily rainfall | 2021–2023",fontsize=15,fontweight="bold")
    save(fig,(res/"kochi_proxy" if proxy else res)/"figures","daily_series.png" if proxy else "10_daily_series.png")

def proxy_figure(res,models,outputs):
    m=models["kochi_proxy"];daily,stats,*_=outputs[True]
    fig,axs=plt.subplots(1,3,figsize=(13,4),layout="constrained")
    if m["status"]=="fitted":
        ecdf(axs[0],np.array(m["iped_sorted"]),"IPED",COLORS["IPED"])
        ecdf(axs[0],np.array(m["imd_sorted"]),"IMD",COLORS["Original IMD"])
        axs[1].plot(m["x_knots"],m["y_knots"],color=COLORS["Corrected IMD"],label="Frozen mapping")
        hi=max(m["x_knots"]+m["y_knots"]);axs[1].plot([0,hi],[0,hi],"--",color="#94a3b8",label="1:1")
        g=daily[daily.comparison_valid]
        for col,label in zip(("iped_mm","original_imd_mm","corrected_imd_mm"),COLORS):
            ecdf(axs[2],g[col].to_numpy(float),label,COLORS[label])
        for ax in axs:ax.set_xscale("symlog",linthresh=1);ax.legend(fontsize=8);ax.grid(alpha=.2)
    else:
        for ax in axs:no_data(ax)
    axs[0].set_title("Calibration CDF");axs[1].set_title("Frozen mapping");axs[2].set_title("Evaluation CDF")
    for ax in axs:ax.set_xlabel("Rainfall (mm)")
    axs[0].set_ylabel("CDF");axs[2].set_ylabel("CDF");axs[1].set_ylabel("Mapped mm")
    fig.suptitle("Separate Kochi nearby-cell proxy (not municipal rainfall)",fontsize=13,fontweight="bold")
    save(fig,res/"kochi_proxy/figures","proxy_mapping_and_distributions.png")

def findings(doc,outputs):
    daily,stats,imps,qs,diag,summary=outputs[False]
    lines=["# M14 independent evaluation — computed findings (review draft)","",
           "All numbers below are computed from the held-out 2021–2023 evaluation. "
           "The annual mappings were frozen using only 2015–2020. No method selection on evaluation scores.","",
           "Primary city results exclude separate nearby-cell Kochi proxy. Primary Kochi is unavailable.","",
           "## Event-frequency absolute error and F1","",
           "Equal-city means on matched finite before/after support. Frequency error is mean absolute percentage-point error; "
           "F1 is a unitless score. Undefined city comparisons are not treated as zero.","",
           "| Season | Metric | Defined cities | Original | Corrected | Improved | Deteriorated | Unchanged |",
           "|---|---|---:|---:|---:|---:|---:|---:|"]
    for s in SEASONS:
        for k in [f"freq_diff_{m11.tag(t)}" for t in THRESHOLDS]+[f"f1_{t}" for t in EVENTS]:
            g=imps[(imps.season.eq(s))&(imps.metric.eq(k))]; good=g[np.isfinite(g.improvement)]
            a=good.original.abs().mean() if k.startswith("freq") else good.original.mean()
            b=good.corrected.abs().mean() if k.startswith("freq") else good.corrected.mean()
            label=("Absolute frequency error "+k.split("_")[-1].replace("p",".")+" mm" if k.startswith("freq") else "F1 "+k.split("_")[-1]+" mm")
            lines.append(f"| {s} | {label} | {len(good)} | {a:.4f} | {b:.4f} | {int(g.classification.eq('improved').sum())} | {int(g.classification.eq('deteriorated').sum())} | {int(g.classification.eq('unchanged').sum())} |")
    lines+=["","## Other performance and tail diagnostics","",
            "| Season | Metric | Defined cities | Original mean | Corrected mean | Improved | Deteriorated | Unchanged |",
            "|---|---|---:|---:|---:|---:|---:|---:|"]
    for _,r in summary[summary.metric.isin(["mean_bias","mae","rmse","pearson","spearman","cdf_ks_distance","hit_rate_10","hit_rate_25","far_10","far_25","p95_diff","p99_diff"])].iterrows():
        lines.append(f"| {r.season} | {r.metric} | {r.defined_comparisons} | {r.mean_original:.4f} | {r.mean_corrected:.4f} | {r.improved} | {r.deteriorated} | {r.unchanged} |")
    lines+=["","Primary annual tail extrapolations: "+str(int(diag.loc[diag.season.eq("annual"),"upper_tail_extrapolation"].sum()))+".",
            "See per-city diagnostics for occurrence, tails, and unavailable metrics.","",
            "## Separate Kochi exploratory proxy",
            "Nearby grid-cell proxy at 10.00 N, 76.50 E; not municipal Kochi rainfall. No proxy values enter primary summaries.",
            "", "| Season | Metric | Original | Corrected | Classification |","|---|---|---:|---:|---|"]
    for _,r in outputs[True][2][outputs[True][2].metric.isin([f"freq_diff_{m11.tag(t)}" for t in THRESHOLDS]+[f"f1_{t}" for t in EVENTS])].iterrows():
        lines.append(f"| {r.season} | {r.metric} | {r.original:.4f} | {r.corrected:.4f} | {r.classification} |")
    lines+=["","## Interpretation limits","","A reduction in distributional error does not establish better event timing or independent accuracy. "
            "The mapping changes intensities and threshold classifications, not original dates; ties may change rank association. "
            "Exact IMD zero days cannot become wet. Annual calibration can leave seasonal residuals; upper-tail extrapolation is an assumed rule. "
            "IPED is the designated reference, not independent observational truth. Accumulation-window equivalence and historical boundary equivalence remain unverified. "
            "Complete-period spatial support is inherited from M12, so this is a retrospective held-out temporal evaluation on fixed support. "
            "Generalization beyond 2023 has not been demonstrated. No significance or causal claim. "
            "Detailed interpretation and independent saved-output verification remain pending M14.6."]
    write_text(doc/"scientific_findings.md","\n".join(lines)+"\n")

METHODOLOGY = """# M14 approved methodology

User approved the deterministic model specification before implementation.
Use the validated M12 paired daily city aggregates and fixed footprints on original dates.
Mumbai, Chennai and Surat retain reduced footprints; primary Kochi stays unavailable.
Separate nearby-grid-cell Kochi proxy (10.00 N, 76.50 E) never enters primary summaries.

Calibration: 2015-01-01 to 2020-12-31 (2192 days); evaluation: 2021-01-01
to 2023-12-31 (1095 days). One annual empirical mapping per supported city,
separate proxy model, no seasonal extra models or test-period tuning.
Each calibration series includes zeros and positive observations. At least 20
strictly positive values in each distribution; insufficient samples produce
an unavailable model, not an alternate model. Unexpected missing, negative
or infinite values in supported inputs cause failure. Primary Kochi has NaNs.
For sorted calibration samples, plotting positions are (i-0.5)/n (i=1..n).
For source ties use the average of their plotting positions. For each unique
positive source value compute the target quantile by linear interpolation of
sorted target values on their plotting positions (endpoints clamped).
Add (0,0), linearly interpolate mapped knots, preserve exact source zeros.
Above the greatest source knot, add the original excess to its mapped value
(unit slope). Below the smallest positive knot, interpolate from origin.
Flag extrapolation; no stochastic correction or clipping of positive extremes.
The method may not correct excess dry-day occurrence. The 2.5 mm wet-day
threshold is retained for statistics only, not as a fitting filter.

Fit reads calibration fields only; apply reads evaluation IMD, city/date and
fixed footprint identity only, not evaluation IPED or paired flags.
Model JSONs store both calibration distributions, plotting knots, diagnostics,
configuration and content-derived identities. Freeze model hashes before apply;
freeze correction-only CSV hashes before evaluation IPED is read. Evaluation
joins by exact city/date and verifies unchanged original IMD. SHA256 hashing
of source files is integrity-only and does not inform any model parameters.

Evaluation uses matched finite IPED, original and corrected samples, minimum
90% paired coverage, M11 cell_stats definitions: counts/frequencies at
2.5/10/25/65 mm; differences in percentage points; HR/FAR/F1 at 10/25 mm;
mean ratio IMD/IPED; Pearson, average-rank Spearman; wet-day P95/P99 linear,
minimum 20/100 wet observations; undefined remains NaN. Cumulative totals
require complete calendar coverage. Additional MAE, RMSE, signed bias,
all-day linear empirical quantiles and two-sample CDF maximum distance
(KS statistic only, no p-value or significance claim). Improvement is positive
for lower absolute bias/frequency error, lower FAR/MAE/RMSE/CDF distance
or higher HR/F1/correlation; ratio error measured relative to 1. P95/P99 and
total differences use absolute error reduction. Deltas within 1e-12 are
classified unchanged (not a rainfall threshold). Equal-city summary uses only
matched finite before/after city metrics; no pooling or proxy substitution.
Fixed city order follows assignment. Representative daily series preselected:
Mumbai and Bhopal, plus separate proxy. No evaluation-driven method selection.

This is independent temporal evaluation conditional on inherited M12 fixed
complete-period spatial support, not a fully prospective deployment test.
IPED is reference, not independent truth. Distribution agreement does not
establish timing/forecast accuracy, causality, or generalization after 2023.
Historical M8-M13 files retained; M13 README/PROGRESS authorized updates
anchored by M13 Git baseline. No raw datasets or geometry are modified.
"""

def pipeline(root,res,doc):
    proxy_meta=check_proxy(root)
    dump(doc/"method_config.json",CONFIG)
    dump(doc/"reproducibility.json",{"baseline_commit":BASE,"python":platform.python_version(),
        "numpy":np.__version__,"pandas":pd.__version__,"scipy":scipy.__version__,
        "matplotlib":matplotlib.__version__,"script_sha256":sha(Path(__file__)),
        "m11_script_sha256":sha(Path(m11.__file__)),
        "source_sha256":{p:sha(root/p) for p in (PRIMARY_FILE,PROXY_FILE,PROXY_META)}})
    write_text(doc/"methodology.md",METHODOLOGY)
    dump(res/"kochi_proxy/proxy_metadata.json",proxy_meta)
    index=fit_stage(root,res)
    corrections=apply_stage(root,res,index)
    outputs=evaluate_stage(root,res,index,corrections)
    models=frozen_models(res,index)
    calibration_figures(res,models);calibration_figures_count=2
    daily,stats,imps,*_=outputs[False]
    evaluation_ecdf(res,daily);heatmaps(res,imps);f1_figure(res,stats);amount_figure(res,stats)
    daily_figure(res,daily);daily_figure(res,outputs[True][0],True);proxy_figure(res,models,outputs)
    findings(doc,outputs)
    require(len(list((res/"figures").glob("*.png")))==10 and
            len(list((res/"kochi_proxy/figures").glob("*.png")))==2,"Figure count mismatch")
    require(len(stats)==96 and len(outputs[True][1])==6,"Seasonal variant row count")
    require(stats[stats.city.eq("Kochi")][FIELDS].isna().all().all(),"Unavailable primary Kochi metrics altered")
    for p,h in corrections.items():require(sha(res/p)==h,"Correction changed during plotting")
    frozen_models(res,index)
    dump(doc/"generated_output_sha256.json",{p.relative_to(res).as_posix():sha(p) for p in sorted(res.rglob("*")) if p.is_file()})
    log("10 primary figures + 2 separate Kochi proxy figures generated.")
    log("96 primary seasonal variant rows (48 city-seasons); 6 proxy variant rows.")
    return outputs

def self_test():
    # Identity with source ties, zero anchor, preservation of NaN and tail excess.
    x=np.array([0.,0.,1.,1.,3.,10.]);m=fit_mapping(x,x,min_positive=1)
    vals=np.array([0.,.3,1.,2.,3.,10.,15.,np.nan])
    y,flags=transform(m,vals)
    require(np.allclose(y,vals,equal_nan=True),"Identity test")
    require(flags[-2]=="upper_tail_extrapolation" and flags[1]=="lower_positive_interpolation","Tail/low flags")
    t=np.array([0.,0.,0.,0.,5.,8.]);m=fit_mapping(x,t,min_positive=1)
    z,_=transform(m,np.array([0.,1.,1.,3.,10.,15.]))
    require(z[0]==0 and z[1]==z[2]==0 and z[-1]-z[-2]==5 and (np.diff(z)>=0).all(),"Zero/ties/tail test")
    m=fit_mapping(x,t,min_positive=20)
    require(m["status"]=="insufficient_positive_samples" and np.isnan(transform(m,[0.,10.])[0]).all(),"Insufficient sample test")
    for bad in (-1.,np.inf):
        try:transform(fit_mapping(x,x,min_positive=1),[bad])
        except ValueError:pass
        else:raise ValueError("Invalid application accepted")
    require(len(CAL)==2192 and len(TEST)==1095 and len(CAL.intersection(TEST))==0,"Date separation")
    # Calibration ranks are based on marginal calibration distributions only.
    s=np.array([0.,1.,1.,3.,10.]); t=np.array([0.,2.,4.,6.,20.])
    m=fit_mapping(s,t,min_positive=1)
    require(np.isclose(m["p_knots"][1],.4) and np.isclose(m["y_knots"][1],3),"Midrank inverse test")
    require(canonical(m)==canonical(fit_mapping(s[::-1],t,min_positive=1)),"Determinism")
    require(improvement(-2.,1.,"absolute_error")==1 and improvement(.5,.4,"higher")<0,"Delta convention")
    r=metric_row(np.array([0.,10.,25.,65.]),np.array([10.,10.,0.,65.]),4)
    require(r["tp_10"]==2 and r["fp_10"]==1 and r["fn_10"]==1 and np.isclose(r["f1_10"],2/3),
            "M11 contingency check")
    log("Synthetic quantile mapping, zeros, ties, tails, missing, sample guard, calendar and metric checks: PASS")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true"); args=parser.parse_args()
    self_test()
    if args.self_test:return
    root=Path.cwd()
    require(Path(__file__).resolve().parent==root/"scripts","Run script from repository root")
    require(not (root/"results/m14").exists() and not (root/"docs/m14").exists(),
            "M14 output already exists; stop to avoid overwriting. Preserve it before an authorized rerun.")
    before=baseline(root)
    # Stage output outside historical directories, publish only after all checks pass.
    with tempfile.TemporaryDirectory(prefix=".m14-stage-",dir=root) as tmp:
        temp=Path(tmp);res=temp/"results";doc=temp/"docs";res.mkdir();doc.mkdir()
        dump(doc/"protected_input_sha256.json",before)
        pipeline(root,res,doc)
        verify_baseline(root,before)
        write_text(doc/"statistical_validation.md",
                   "# M14 generation checks\n\nSynthetic algorithm and metric tests passed.\n"
                   "City inventories, frozen model hashes, correction reproduction, seasonal row counts, "
                   "Kochi separation and historical snapshot checks passed during generation.\n"
                   "Independent saved-output audit and visual review remain pending M14.6.\n")
        require(not (root/"results/m14").exists() and not (root/"docs/m14").exists(),"M14 publication collision")
        shutil.move(str(res),str(root/"results/m14"))
        try:shutil.move(str(doc),str(root/"docs/m14"))
        except Exception:
            # Return only the newly created M14 results to staging; no historical file modified.
            shutil.move(str(root/"results/m14"),str(res));raise
    log("M14.2-M14.5 GENERATION PASS. Independent validation and visual review pending M14.6.")
    log("No commit, tag, README/PROGRESS change or M15 work performed.")

if __name__=="__main__":main()
