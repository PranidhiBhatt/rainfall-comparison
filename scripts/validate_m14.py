"""M14.6 independent saved-output audit; read-only to repository.
Optionally creates a separate proxy plot candidate OUTSIDE the repository.
Run from rainfall-comparison root: python scripts/validate_m14.py --review-proxy
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import subprocess
import tempfile
import numpy as np
import pandas as pd
from scipy.stats import pearsonr,spearmanr

ROOT=Path.cwd()
RES=ROOT/"results/m14"
DOC=ROOT/"docs/m14"
BASE="eb8d98a62c7712008bfeccbc455b2799c79b4ded"
CITIES="Mumbai Kochi Chennai Surat Bhopal Jabalpur Ahmedabad Rajkot Indore Raipur Vadodara Kanpur Nagpur Nashik Guwahati Agra".split()
CAL=pd.date_range("2015-01-01","2020-12-31")
TEST=pd.date_range("2021-01-01","2023-12-31")
SEASONS={"JJAS":[6,7,8,9],"OND":[10,11,12],"annual":list(range(1,13))}
THRESHOLDS=(2.5,10,25,65)
EVENTS=(10,25)
Q=(0,.05,.25,.5,.75,.9,.95,.99,1)
PRIMARY="results/m12/daily_series/city_daily_rainfall.csv"
PROXY="results/m12/kochi_proxy/daily_series.csv"
META="results/m12/kochi_proxy/proxy_metadata.json"
SCOPE="secondary_nearby_grid_cell_proxy_not_municipal"
MAPPED=[4,1,3,4,3,4,3,2,4,2,4,3,4,2,6,2]
RETAINED=[2,0,1,3,3,4,3,2,4,2,4,3,4,2,6,2]
EPS=1e-12

def check(ok,msg):
    if not ok:raise ValueError(msg)
def log(*a):print(*a,flush=True)
def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def git(*a):return subprocess.check_output(["git",*a],cwd=ROOT,text=True,encoding="utf-8").strip()
def num(s):return float(s) if s.strip() else np.nan
def read(p):
    with p.open(newline="",encoding="utf-8-sig") as f:columns=next(csv.reader(f))
    conv={c:num for c in ("iped_mm","imd_mm","original_imd_mm","corrected_imd_mm") if c in columns}
    return pd.read_csv(p,converters=conv)
def same(a,b,msg,atol=1e-10,rtol=1e-9):
    a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float)
    check(a.shape==b.shape and np.allclose(a,b,atol=atol,rtol=rtol,equal_nan=True),msg)
def exact(a,b,msg):
    a=np.asarray(a,float);b=np.asarray(b,float)
    check(np.array_equal(a,b,equal_nan=True),msg)
def bools(s):
    v=s.astype(str).str.lower()
    check(v.isin(["true","false","1","0"]).all(),"Unknown boolean")
    return v.isin(["true","1"]).to_numpy()
def div(a,b):return a/b if b else np.nan
def tag(t):return str(t).replace(".","p")
def canon(d):return json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def audit_hashes():
    check(git("branch","--show-current")=="main" and git("rev-parse","HEAD")==BASE and
          git("rev-parse","m13-complete^{commit}")==BASE,"M13 baseline mismatch")
    check(not git("diff","--name-status","HEAD","--") and not git("diff","--cached","--name-status","HEAD","--"),
          "Tracked historical files changed or staged")
    manifest=load(DOC/"protected_input_sha256.json")
    check(len(manifest)>=246,"Incomplete baseline manifest")
    for k,h in manifest.items():
        p=(ROOT/k).resolve();check(p.is_relative_to(ROOT.resolve()) and p.is_file() and sha(p)==h,"Historical hash: "+k)
    for m,n in ((11,23),(12,51),(13,246)):
        old=load(ROOT/f"docs/m{m}/protected_input_sha256.json")
        check(len(old)==n,"Historical manifest count")
        for k,h in old.items():
            k=k.replace("\\","/")
            if m==13 and k in ("README.md","PROGRESS.md"):continue
            check(manifest.get(k)==h,"Previous manifest mismatch: "+k)
    log(f"Historical baseline {len(manifest)}/{len(manifest)} hashes PASS")
    generated=load(DOC/"generated_output_sha256.json")
    actual={p.relative_to(RES).as_posix() for p in RES.rglob("*") if p.is_file()}
    check(set(generated)==actual,"Generated file inventory differs")
    for k,h in generated.items():check(sha(RES/k)==h,"Generated hash changed: "+k)
    provenance=load(DOC/"reproducibility.json")
    check(provenance["baseline_commit"]==BASE,"Provenance commit")
    check(sha(ROOT/"scripts/quantile_mapping.py")==provenance["script_sha256"],"Generator script differs")
    check(sha(ROOT/"scripts/analyze_grid_seasonal.py")==provenance["m11_script_sha256"],"M11 script differs")
    for k,h in provenance["source_sha256"].items():check(sha(ROOT/k)==h,"Input provenance mismatch")
    check(set(provenance["source_sha256"])=={PRIMARY,PROXY,META},"Provenance inputs")
    log(f"Generated result files {len(generated)}/{len(generated)} and source/script provenance PASS")
    config=load(DOC/"method_config.json")
    expected={"method":"zero_preserving_empirical_quantile_knots_v1",
              "calibration_start":"2015-01-01","calibration_end":"2020-12-31",
              "evaluation_start":"2021-01-01","evaluation_end":"2023-12-31",
              "calibration_days":2192,"evaluation_days":1095,
              "min_positive_per_dataset":20,"minimum_paired_calibration":2192,
              "wet_threshold_mm":2.5,"p95_min_wet":20,"p99_min_wet":100,
              "event_thresholds_mm":[2.5,10,25,65],"agreement_thresholds_mm":[10,25]}
    for k,v in expected.items():check(config[k]==v,"Configuration mismatch: "+k)
    return config

def groups(path,proxy):
    df=read(path);df["date"]=pd.to_datetime(df.date)
    cities=["Kochi"] if proxy else CITIES
    check(len(df)==len(cities)*3287 and set(df.city)==set(cities),"Source inventory")
    check(not df.duplicated(["city","date"]).any(),"Duplicate source date")
    for c in cities:
        g=df[df.city.eq(c)].sort_values("date").reset_index(drop=True)
        check(pd.DatetimeIndex(g.date).equals(CAL.append(TEST)),c+" source calendar")
        x=g.iped_mm.to_numpy(float);y=g.imd_mm.to_numpy(float)
        kept=proxy or c!="Kochi"
        good=np.isfinite(x)&np.isfinite(y)
        check(np.array_equal(bools(g.paired_valid),good) and good.all()==kept,c+" paired mask")
        check(not np.isinf(x).any() and not np.isinf(y).any() and not (x<0).any() and not (y<0).any(),"Invalid rainfall")
        if not kept:check(np.isnan(x).all() and np.isnan(y).all(),"Primary Kochi must be NaN")
        if proxy:check(g.scope.eq(SCOPE).all(),"Proxy scope")
        else:
            i=CITIES.index(c)
            check(g.retained_cells.eq(RETAINED[i]).all() and g.mapped_cells.eq(MAPPED[i]).all(),"Footprint metadata")
            check(g.retained_area_pct.nunique()==1,"Footprint area changed")
            if kept:same(g.paired_area_pct_of_retained,np.full(len(g),100.),"Retained support")
        yield c,g

def fit_independent(a,b):
    # Independent empirical construction, using Python ranks and scalar interpolation.
    sx=sorted(map(float,a));sy=sorted(map(float,b));n=len(sx)
    check(n==2192 and sum(v>0 for v in sx)>=20 and sum(v>0 for v in sy)>=20,"Calibration eligibility")
    xp=[0.];yp=[0.];pp=[None]
    i=0
    while i<n:
        j=i+1
        while j<n and sx[j]==sx[i]:j+=1
        v=sx[i]
        if v>0:
            p=(i+j)/(2*n);idx=p*n-.5
            lo=max(0,min(n-1,int(np.floor(idx))));hi=min(lo+1,n-1)
            w=max(0.,min(1.,idx-lo))
            val=sy[lo]+w*(sy[hi]-sy[lo])
            xp.append(v);yp.append(val);pp.append(p)
        i=j
    return sx,sy,xp,yp,pp

def map_independent(v,x,y):
    if np.isnan(v):return np.nan,"missing_input"
    if v==0:return 0.,"exact_zero_preserved"
    if v>x[-1]:return y[-1]+v-x[-1],"upper_tail_extrapolation"
    i=int(np.searchsorted(x,v,side="left"));a,b=x[i-1],x[i]
    z=y[i-1]+(v-a)/(b-a)*(y[i]-y[i-1])
    return z,"lower_positive_interpolation" if v<x[1] else "within_calibration_range"

def expected_metrics(x,y,days):
    n=len(x);r={"calendar_days":days,"comparison_days":n,"coverage_pct":100*n/days,"eligible":n>=.9*days}
    metrics=["iped_mean","imd_mean","mean_ratio","pearson","spearman","mean_bias","mae","rmse",
             "iped_total","imd_total","total_diff","iped_zero_days","imd_zero_days","iped_wet_days","imd_wet_days",
             "iped_p95","imd_p95","iped_p99","imd_p99","p95_diff","p99_diff","cdf_ks_distance"]
    for t in THRESHOLDS:
        k=tag(t);metrics.extend([f"iped_count_{k}",f"imd_count_{k}",f"iped_freq_{k}",f"imd_freq_{k}",f"freq_diff_{k}"])
        if t in EVENTS:metrics.extend(f"{m}_{k}" for m in ("tp","fp","fn","tn","hit_rate","far","f1"))
    r.update({m:np.nan for m in metrics})
    if not r["eligible"]:return r
    e=y-x
    r.update(iped_mean=x.mean(),imd_mean=y.mean(),mean_ratio=div(y.mean(),x.mean()),
             mean_bias=e.mean(),mae=np.abs(e).mean(),rmse=np.sqrt(np.mean(e**2)),
             iped_zero_days=int((x==0).sum()),imd_zero_days=int((y==0).sum()),
             iped_wet_days=int((x>=2.5).sum()),imd_wet_days=int((y>=2.5).sum()))
    if n==days:r.update(iped_total=x.sum(),imd_total=y.sum(),total_diff=y.sum()-x.sum())
    if np.ptp(x)>0 and np.ptp(y)>0:r.update(pearson=pearsonr(x,y).statistic,spearman=spearmanr(x,y).statistic)
    for t in THRESHOLDS:
        k=tag(t);a=x>=t;b=y>=t;i=int(a.sum());j=int(b.sum())
        r.update({f"iped_count_{k}":i,f"imd_count_{k}":j,f"iped_freq_{k}":100*i/n,
                  f"imd_freq_{k}":100*j/n,f"freq_diff_{k}":100*(j-i)/n})
        if t in EVENTS:
            tp=int((a&b).sum());fp=j-tp;fn=i-tp
            r.update({f"tp_{k}":tp,f"fp_{k}":fp,f"fn_{k}":fn,f"tn_{k}":n-tp-fp-fn,
                      f"hit_rate_{k}":div(tp,i),f"far_{k}":div(fp,j),f"f1_{k}":div(2*tp,i+j)})
    for k,z in (("iped",x),("imd",y)):
        w=z[z>=2.5]
        for q,minw in ((95,20),(99,100)):r[f"{k}_p{q}"]=np.percentile(w,q,method="linear") if len(w)>=minw else np.nan
    for q in (95,99):r[f"p{q}_diff"]=r[f"imd_p{q}"]-r[f"iped_p{q}"]
    points=np.unique(np.r_[x,y])
    r["cdf_ks_distance"]=float(np.max(np.abs(np.searchsorted(np.sort(x),points,side="right")/n-
                                                np.searchsorted(np.sort(y),points,side="right")/n)))
    return r

def delta(k,a,b):
    if not(np.isfinite(a) and np.isfinite(b)):return np.nan
    if k=="mean_ratio":return abs(a-1)-abs(b-1)
    if k.startswith("freq_diff_") or k in ("mean_bias","p95_diff","p99_diff","total_diff"): return abs(a)-abs(b)
    if k.startswith("far_") or k in ("mae","rmse","cdf_ks_distance"):return a-b
    return b-a
def expected_direction(k):
    if k=="mean_ratio":return "ratio_error"
    if k.startswith("freq_diff_") or k in ("mean_bias","p95_diff","p99_diff","total_diff"):return "absolute_error"
    if k.startswith("far_") or k in ("mae","rmse","cdf_ks_distance"):return "lower"
    return "higher"
def category(d):
    return "undefined" if not np.isfinite(d) else "improved" if d>EPS else "deteriorated" if d<-EPS else "unchanged"
METRICS=[f"freq_diff_{tag(t)}" for t in THRESHOLDS]+[f"{k}_{t}" for t in EVENTS for k in ("hit_rate","far","f1")]+[
    "mean_bias","mean_ratio","mae","rmse","pearson","spearman","p95_diff","p99_diff","cdf_ks_distance","total_diff"]

def find(df,**where):
    for k,v in where.items():df=df[df[k].eq(v)]
    check(len(df)==1,"Missing/duplicate row: "+str(where))
    return df.iloc[0]

def audit_scope(proxy,config,index,correction_index):
    sub=RES/"kochi_proxy" if proxy else RES
    src=ROOT/(PROXY if proxy else PRIMARY)
    cities=["Kochi"] if proxy else CITIES
    cal=read(sub/"calibration/daily_series.csv")
    daily=read(sub/"corrected_daily_series/city_daily_rainfall.csv")
    corrpath=sub/"evaluation/correction_only.csv";corr=read(corrpath)
    check("iped_mm" not in corr and "paired_valid" not in corr,"Evaluation reference in frozen correction")
    check(sha(corrpath)==correction_index[corrpath.relative_to(RES).as_posix()],"Frozen correction hash")
    check(len(cal)==len(cities)*2192 and len(daily)==len(corr)==len(cities)*1095,"Saved inventories")
    check(int(bools(cal.paired_valid).sum())==(2192 if proxy else 32880),"Calibration paired count")
    check(int(bools(daily.paired_valid).sum())==(1095 if proxy else 16425),"Evaluation paired count")
    check(int(bools(daily.comparison_valid).sum())==(1095 if proxy else 16425),"Evaluation corrected count")
    for df in (cal,daily,corr):check(not df.duplicated(["city","date"]).any() and set(df.city)==set(cities),"Saved city/date inventory")
    stats=read(sub/"city_statistics/seasonal_statistics.csv")
    imps=read(sub/"city_statistics/before_after_improvements.csv")
    quant=read(sub/"city_statistics/all_day_quantiles.csv")
    diagnostics=read(sub/"evaluation/tail_and_occurrence_diagnostics.csv")
    cdiag=read(sub/"calibration/diagnostics.csv")
    summary=read(sub/"tables"/("proxy_improvements.csv" if proxy else "equal_city_improvements.csv"))
    n=len(cities)*3
    check(len(stats)==2*n and len(imps)==n*len(METRICS) and len(quant)==n*len(Q) and len(diagnostics)==n and len(cdiag)==len(cities),"Saved table lengths")
    check(len(summary)==3*len(METRICS),"Summary length")
    tail_count=0
    for c,g in groups(src,proxy):
        sourcecal=g.iloc[:2192];sourcetest=g.iloc[2192:]
        cc=cal[cal.city.eq(c)].sort_values("date");dd=daily[daily.city.eq(c)].sort_values("date");ff=corr[corr.city.eq(c)].sort_values("date")
        for group,dates in ((cc,CAL),(dd,TEST),(ff,TEST)):
            check(pd.DatetimeIndex(pd.to_datetime(group.date)).equals(dates),"Saved calendar "+c)
        exact(cc.iped_mm,sourcecal.iped_mm,c+" calibration IPED")
        exact(cc.imd_mm,sourcecal.imd_mm,c+" calibration IMD")
        exact(dd.iped_mm,sourcetest.iped_mm,c+" test IPED")
        exact(dd.original_imd_mm,sourcetest.imd_mm,c+" test IMD")
        exact(ff.original_imd_mm,sourcetest.imd_mm,c+" frozen IMD")
        check(np.array_equal(bools(dd.paired_valid),bools(sourcetest.paired_valid)) and
              np.array_equal(bools(cc.paired_valid),bools(sourcecal.paired_valid)),"Saved paired flags")
        scope=SCOPE if proxy else "primary_municipal_footprint"
        for frame in (cc,dd,ff):check(frame.scope.eq(scope).all(),"Saved scope")
        if not proxy:
            for frame,source in ((cc,sourcecal),(dd,sourcetest),(ff,sourcetest)):
                for col in ("mapped_cells","retained_cells","retained_area_pct"):same(frame[col].to_numpy(),source[col].to_numpy(),"Saved "+col)
                check(frame.primary_status.tolist()==source.primary_status.tolist(),"Saved primary status")
        key="kochi_proxy" if proxy else "primary_"+c.lower()
        entry=index[key];p=RES/entry["path"];model=load(p)
        check(sha(p)==entry["sha256"] and model["config"]==config and model["scope"]==scope and model["city"]==c,"Frozen model metadata")
        mod=dict(model);id=mod.pop("model_id")
        check(id==entry["model_id"]==key+"_"+hashlib.sha256(canon(mod)).hexdigest()[:20],"Frozen model identity")
        check(dd.model_id.eq(id).all() and ff.model_id.eq(id).all(),"Daily model identity")
        supported=proxy or c!="Kochi"
        a=sourcecal.imd_mm.to_numpy(float);b=sourcecal.iped_mm.to_numpy(float)
        md=find(cdiag,city=c)
        check(md.model_id==id and md.scope==scope and md.status==model["status"],"Calibration diagnostic identity")
        if supported:
            sx,sy,xk,yk,pk=fit_independent(a,b)
            check(model["status"]=="fitted","Expected fit")
            exact(model["imd_sorted"],sx,"Sorted source");exact(model["iped_sorted"],sy,"Sorted reference")
            exact(model["x_knots"],xk,"Source knots");same(model["y_knots"],yk,"Mapped knots",atol=1e-11)
            same(model["p_knots"][1:],pk[1:],"Plotting positions",atol=1e-15)
            check(model["p_knots"][0] is None,"Origin rank")
            kf=read(sub/"calibration"/(key+"_knots.csv"))
            same(kf.imd_mm,xk,"Saved source knots");same(kf.mapped_mm,yk,"Saved mapped knots")
            same(kf.imd_plotting_position,[np.nan]+pk[1:],"Saved plotting positions")
            expected={"paired_days":2192}
            for name,z in (("imd",a),("iped",b)):
                for k,lim in (("zero",z==0),("positive",z>0),("wet",z>=2.5)):expected[f"{name}_{k}_days"]=int(lim.sum())
            check(expected==model["diagnostics"],"Calibration count diagnostics")
            for k,v in expected.items():same(md[k],v,"Saved calibration diagnostics")
            mapped=[map_independent(v,xk,yk) for v in sourcetest.imd_mm]
            z=np.array([t[0] for t in mapped]);flags=[t[1] for t in mapped]
        else:
            check(model["status"]=="unavailable_primary_footprint" and not model["x_knots"] and not model["y_knots"]
                  and not model["p_knots"] and not model["imd_sorted"] and not model["iped_sorted"],"Kochi unavailable model")
            z=np.full(1095,np.nan);flags=["missing_input"]*1095
            check(model["diagnostics"]=={"paired_days":0},"Unavailable calibration diagnostics")
        check(dd.model_status.eq(model["status"]).all() and ff.model_status.eq(model["status"]).all(),"Daily model status")
        same(dd.corrected_imd_mm,z,c+" independent mapped values",atol=1e-9)
        exact(dd.corrected_imd_mm,ff.corrected_imd_mm,"Frozen daily values altered")
        check(dd.mapping_flag.tolist()==ff.mapping_flag.tolist()==flags,c+" mapping flags")
        check(np.array_equal(bools(dd.correction_valid),np.isfinite(z)) and np.array_equal(bools(ff.correction_valid),np.isfinite(z)),"Correction validity")
        check(np.array_equal(bools(dd.comparison_valid),np.isfinite(z)&np.isfinite(sourcetest.iped_mm)),"Triple mask")
        tail_count+=flags.count("upper_tail_extrapolation")
        for season,months in SEASONS.items():
            m=np.asarray(TEST.month.isin(months));d=int(m.sum())
            x=sourcetest.iped_mm.to_numpy(float)[m];y=sourcetest.imd_mm.to_numpy(float)[m];w=dd.corrected_imd_mm.to_numpy(float)[m]
            mask=np.isfinite(x)&np.isfinite(y)&np.isfinite(w);x=x[mask];y=y[mask];w=w[mask]
            r=expected_metrics(x,y,d);s=expected_metrics(x,w,d)
            for variant,h in (("original",r),("corrected",s)):
                row=find(stats,city=c,season=season,variant=variant)
                check(row.model_id==id and row.scope==scope,"Metric identity")
                for k,v in h.items():same(row[k],v,f"{c}/{season}/{variant}/{k}")
                same(row.source_paired_days,d if supported else 0,"Paired days")
            for k in METRICS:
                row=find(imps,city=c,season=season,metric=k)
                check(row.direction==expected_direction(k),"Improvement direction")
                a,b=r[k],s[k];change=delta(k,a,b)
                same(row.original,a,"Before metric");same(row.corrected,b,"After metric");same(row.improvement,change,"Improvement")
                check(row.classification==category(change),"Improvement classification: "+str((c,season,k,change,row.classification)))
            for q in Q:
                row=find(quant,city=c,season=season,probability=q)
                v=[np.quantile(arr,q,method="linear") for arr in (x,y,w)] if len(x) else [np.nan]*3
                for k,expected in zip(("iped_mm","original_imd_mm","corrected_imd_mm","original_error_mm","corrected_error_mm"),
                                      v+[v[1]-v[0],v[2]-v[0]]):same(row[k],expected,"Quantile "+k)
            row=find(diagnostics,city=c,season=season)
            selected=np.asarray(flags,object)[m]
            for k in ("exact_zero_preserved","lower_positive_interpolation","within_calibration_range","upper_tail_extrapolation","missing_input","model_unavailable"):
                same(row[k],int((selected==k).sum()),"Tail/occurrence "+k)
            same(row.calendar_days,d,"Tail calendar days");same(row.comparison_days,len(x),"Tail comparison days")
            same(row.source_paired_days,d if supported else 0,"Tail paired days")
            for k,v in (("iped",x),("original",y),("corrected",w)):
                same(row[k+"_zero_days"],int((v==0).sum()) if len(v) else np.nan,"Zero count")
                same(row[k+"_wet_days"],int((v>=2.5).sum()) if len(v) else np.nan,"Wet count")
    for (season,k),g in imps.groupby(["season","metric"]):
        row=find(summary,season=season,metric=k)
        ok=g[np.isfinite(g.improvement)]
        same(row.defined_comparisons,len(ok),"Summary support")
        for col in ("original","corrected","improvement"):same(row["mean_"+col],ok[col].mean(),"Summary mean "+col)
        for label in ("improved","deteriorated","unchanged","undefined"):same(row[label],int(g.classification.eq(label).sum()),"Summary count")
    log(f"{'SEPARATE PROXY' if proxy else 'PRIMARY'}: calibration models, daily correction, metrics, quantiles, diagnostics, summaries PASS; tail days={tail_count}")
    return tail_count

def leak_test(index,correction_index):
    # Integration check of production pipeline on temporary copies with ONLY evaluation IPED changed.
    # Independent reconstruction above does not import or use production calculations.
    import quantile_mapping as q
    with tempfile.TemporaryDirectory(prefix="m14-leakage-") as td:
        root=Path(td)
        for rel in (PRIMARY,PROXY):
            src=ROOT/rel;dst=root/rel;dst.parent.mkdir(parents=True,exist_ok=True)
            with src.open(newline="",encoding="utf-8-sig") as f,dst.open("w",newline="",encoding="utf-8") as o:
                r=csv.DictReader(f);w=csv.DictWriter(o,fieldnames=r.fieldnames);w.writeheader()
                count=0
                for row in r:
                    if row["date"][:4] in ("2021","2022","2023"):
                        row["iped_mm"]="SENTINEL_NOT_NUMERIC";count+=1
                    w.writerow(row)
                check(count==(17520 if rel==PRIMARY else 1095),"Perturbation counts")
        comp=root/"temporary_results";comp.mkdir()
        reproduced=q.fit_stage(root,comp);check(reproduced==index,"Model depends on held-out reference or not reproducible")
        repaired=q.apply_stage(root,comp,reproduced);check(repaired==correction_index,"Correction depends on held-out reference or not reproducible")
    log("Perturbed held-out IPED (non-numeric sentinel); all model and correction hashes reproduced: PASS")

def review_proxy():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    model=load(RES/"kochi_proxy/models/kochi_proxy.json")
    d=read(RES/"kochi_proxy/corrected_daily_series/city_daily_rainfall.csv")
    g=d[bools(d.comparison_valid)]
    out=ROOT.parent/"rainfall-comparison-m14-visual-review"
    out.mkdir(exist_ok=True)
    p=out/"proxy_mapping_and_distributions.png"
    check(not p.exists(),"Visual candidate already exists; preserve it and review before rerun")
    fig,axes=plt.subplots(1,3,figsize=(14,4.6),layout="constrained")
    colors=("#2563a5","#d97706","#07857d")
    def cdf(ax,values,label,color):
        x=np.sort(np.asarray(values,float));ax.step(x,np.arange(1,len(x)+1)/len(x),where="post",label=label,color=color)
    cdf(axes[0],model["iped_sorted"],"IPED",colors[0]);cdf(axes[0],model["imd_sorted"],"Original IMD",colors[1])
    x=np.array(model["x_knots"]);y=np.array(model["y_knots"])
    hi=max(float(max(x.max(),y.max())),1)*1.1
    axes[1].plot([0,hi],[0,hi],"--",color="#94a3b8",label="1:1")
    axes[1].plot(x,y,color=colors[2],label="Frozen mapping")
    if x[-1]<hi:axes[1].plot([x[-1],hi],[y[-1],y[-1]+hi-x[-1]],":",color=colors[2],label="Upper-tail rule")
    axes[1].set_yscale("symlog",linthresh=1);axes[1].set_ylim(0,hi)
    axes[1].set_xlim(0,hi);axes[1].set_aspect("equal",adjustable="box")
    for col,label,color in zip(("iped_mm","original_imd_mm","corrected_imd_mm"),("IPED","Original IMD","Corrected IMD"),colors):
        cdf(axes[2],g[col],label,color)
    for ax,title in zip(axes,("Calibration CDF (2015–2020)","Frozen mapping","Evaluation CDF (2021–2023)")):
        ax.set_xscale("symlog",linthresh=1);ax.set_xlabel("Rainfall (mm)");ax.set_title(title);ax.grid(alpha=.2);ax.legend(fontsize=8)
    # Identical transformed axes; identity is correctly displayed as diagonal.
    axes[1].set_xlim(0,hi);axes[1].set_ylim(0,hi)
    axes[0].set_ylabel("CDF");axes[1].set_ylabel("Mapped rainfall (mm)");axes[2].set_ylabel("CDF")
    fig.suptitle("Separate Kochi nearby-cell proxy (not municipal rainfall)",fontweight="bold")
    fig.savefig(p,dpi=300,bbox_inches="tight",facecolor="white");plt.close(fig)
    log("Visual review candidate (outside repository):",p)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--review-proxy",action="store_true");args=ap.parse_args()
    config=audit_hashes()
    index=load(RES/"models/frozen_model_index.json")
    correction_index=load(RES/"evaluation/frozen_correction_sha256.json")
    check(set(index)=={"primary_"+c.lower() for c in CITIES}|{"kochi_proxy"},"Model inventory")
    check(len(correction_index)==2,"Frozen correction inventory")
    pm=load(ROOT/META);check(pm==load(RES/"kochi_proxy/proxy_metadata.json"),"Proxy metadata differs")
    check(pm["scope"]==SCOPE and pm["original_mapped_cell"] is False and pm["target_lat"]==10 and pm["target_lon"]==76.5,"Proxy provenance")
    count=audit_scope(False,config,index,correction_index)
    audit_scope(True,config,index,correction_index)
    check(count==2,"Primary extrapolation count differs from uploaded findings")
    leak_test(index,correction_index)
    import matplotlib.image as mpimg
    figs=list((RES/"figures").glob("*.png"))+list((RES/"kochi_proxy/figures").glob("*.png"))
    check(len(figs)==12,"Figure count")
    for p in figs:
        im=mpimg.imread(p);check(im.ndim==3 and min(im.shape[:2])>500,"Bad PNG "+p.name)
    log("12/12 saved PNG files decoded: PASS")
    if args.review_proxy:review_proxy()
    log("M14 INDEPENDENT SAVED-OUTPUT AUDIT PASS. No repository outputs modified. Visual confirmation and Git closure pending.")

if __name__=="__main__":main()
