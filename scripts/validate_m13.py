"""Independent saved-output audit for milestone M13. Read-only.
Run from the rainfall-comparison project root. No methodology changes.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

ROOT=Path.cwd()
RES=ROOT/"results/m13"
DOC=ROOT/"docs/m13"
BASE="ac6aafffee065a5f741fab8ff7564ea417259d8a"
YEARS=list(range(2015,2024))
DATES=pd.date_range("2015-01-01","2023-12-31")
SEASONS={"JJAS":[6,7,8,9],"OND":[10,11,12],"annual":list(range(1,13))}
THRESHOLDS=[2.5,10,25,65]
CITIES=["Mumbai","Kochi","Chennai","Surat","Bhopal","Jabalpur","Ahmedabad","Rajkot","Indore","Raipur","Vadodara","Kanpur","Nagpur","Nashik","Guwahati","Agra"]

def check(ok,msg):
    if not ok: raise ValueError(msg)
def same(a,b,msg):
    check(np.allclose(np.asarray(a,dtype=float),np.asarray(b,dtype=float),rtol=1e-9,atol=1e-10,equal_nan=True),msg)
def read(path,**kwargs): return pd.read_csv(path,float_precision="round_trip",**kwargs)
def tag(t): return str(t).replace(".","p")
def div(a,b): return a/b if b else np.nan
def git(*args): return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def independent(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    n=len(x); good=np.isfinite(x)&np.isfinite(y); x=x[good]; y=y[good]; k=len(x)
    r={"calendar_days":n,"paired_days":k,"coverage_pct":100*k/n}
    if not k: return r
    check(k==n,"Unexpected partial support")
    r.update(iped_mean=x.mean(),imd_mean=y.mean(),mean_ratio=div(y.mean(),x.mean()),
             mean_diff=y.mean()-x.mean(),iped_total=x.sum(),imd_total=y.sum(),total_diff=y.sum()-x.sum())
    r["pearson"]=pearsonr(x,y).statistic if np.ptp(x)>0 and np.ptp(y)>0 else np.nan
    r["spearman"]=spearmanr(x,y).statistic if np.ptp(x)>0 and np.ptp(y)>0 else np.nan
    for t in THRESHOLDS:
        name=tag(t); a=x>=t; b=y>=t
        i=int(a.sum()); j=int(b.sum()); tp=int((a&b).sum()); fp=j-tp; fn=i-tp
        r.update({f"iped_count_{name}":i,f"imd_count_{name}":j,f"iped_freq_{name}":100*i/k,
            f"imd_freq_{name}":100*j/k,f"freq_diff_{name}":100*(j-i)/k})
        if t in (10,25):
            r.update({f"tp_{name}":tp,f"fp_{name}":fp,f"fn_{name}":fn,f"tn_{name}":k-tp-fp-fn,
              f"hit_rate_{name}":div(tp,i),f"far_{name}":div(fp,j),f"f1_{name}":div(2*tp,i+j)})
    for name,z in [("iped",x),("imd",y)]:
        wet=z[z>=2.5]; r[f"{name}_wet_days"]=len(wet)
        for q,m in [(95,20),(99,100)]: r[f"{name}_p{q}"]=np.percentile(wet,q,method="linear") if len(wet)>=m else np.nan
    for q in (95,99): r[f"p{q}_diff"]=r[f"imd_p{q}"]-r[f"iped_p{q}"]
    return r

def compare(saved,x,y,label):
    r=independent(x,y)
    for k,v in r.items(): same(saved[k],v,f"{label}: {k}")
    if not r["paired_days"]:
        for k in ("iped_mean","imd_mean","mean_ratio","pearson","spearman","iped_count_10","imd_count_10","iped_p95","imd_p95"):
            check(pd.isna(saved[k]),f"{label}: unavailable {k} not NaN")

def masks(dates,year,season):
    return np.asarray(dates.month.isin(SEASONS[season]) & ((dates.year==year) if year else np.ones(len(dates),bool)))

def validate_series(daily,yearly,ref,entity=None):
    full=pd.concat([yearly,ref],ignore_index=True)
    groups=[("national",daily)] if entity is None else list(daily.groupby(entity,sort=False))
    for name,d in groups:
        d=d.sort_values("date"); dates=pd.DatetimeIndex(d.date)
        check(dates.equals(DATES),f"{name}: calendar")
        x=d.iped_mm.to_numpy(float); y=d.imd_mm.to_numpy(float)
        f=full if entity is None else full[full[entity]==name]
        check(len(f)==30 and not f.duplicated(["year","season"]).any(),f"{name}: keys")
        for row in f.to_dict("records"):
            m=masks(dates,row["year"],row["season"])
            compare(row,x[m],y[m],f"{name}/{row['year']}/{row['season']}")

def main():
    import xarray as xr
    import matplotlib.image as mpimg
    check(git("rev-parse","HEAD")==BASE,"M12 HEAD mismatch")
    check(not git("diff","--name-status","HEAD","--"),"Historical tracked files changed")
    manifest=json.loads((DOC/"protected_input_sha256.json").read_text(encoding="utf-8-sig"))
    for relative,expected in manifest.items():
        p=ROOT/relative
        check(p.is_file() and sha(p)==expected,f"Protected SHA256 mismatch: {relative}")
    print(f"Protected files: {len(manifest)}/{len(manifest)} PASS",flush=True)
    national=read(RES/"national/yearly_statistics.csv")
    nr=read(RES/"national/full_period_reference.csv")
    nd=read(RES/"national/daily_series.csv",parse_dates=["date"])
    city=read(RES/"city_statistics/city_yearly_statistics.csv")
    cr=read(RES/"city_statistics/city_full_period_reference.csv")
    cd=read(ROOT/"results/m12/daily_series/city_daily_rainfall.csv",parse_dates=["date"])
    proxy=read(RES/"kochi_proxy/proxy_yearly_statistics.csv")
    pr=read(RES/"kochi_proxy/proxy_full_period_reference.csv")
    pdaily=read(ROOT/"results/m12/kochi_proxy/daily_series.csv",parse_dates=["date"])
    check(len(national)==27 and len(city)==432 and len(proxy)==27,"Series count mismatch")
    check(set(city.city)==set(CITIES) and city[city.city=="Kochi"].paired_days.eq(0).all(),"Kochi availability")
    validate_series(nd,national,nr)
    validate_series(cd,city,cr,"city")
    validate_series(pdaily,proxy,pr,"city")
    print("Independent national, city, and separate proxy all yearly/full-period metrics: PASS",flush=True)
    grid=read(RES/"maps/grid_yearly_statistics.csv.gz")
    ref=read(RES/"maps/grid_full_period_reference.csv.gz")
    check(len(grid)==118098 and len(ref)==13122,"Grid row counts")
    check(not grid.duplicated(["year","season","cell_id"]).any(),"Duplicate grid keys")
    check(grid.groupby(["year","season"]).cell_id.nunique().eq(4374).all(),"Grid group count")
    check(grid.coverage_pct.eq(100).all(),"Fixed support not complete")
    check(grid[grid.season=="OND"][["iped_p99","imd_p99"]].isna().all().all(),"OND P99 invalid")
    area_frame=grid[(grid.year==2015)&(grid.season=="JJAS")].sort_values("cell_id")
    area=area_frame.cell_area_sr.to_numpy(float)
    base=ROOT/"data/m9/common_grid"
    with xr.open_dataset(base/"common_masks_2015_2023.nc") as ds:
        lat=ds.lat.values.copy(); lon=ds.lon.values.copy()
        ii,jj=np.where(ds.common_complete_mask.transpose("lat","lon").values==1)
    check(len(ii)==4374,"Complete-mask count")
    same(area_frame.lat,lat[ii],"Grid latitude order"); same(area_frame.lon,lon[jj],"Grid longitude order")
    def edge(v): return np.r_[v[0]-(v[1]-v[0])/2,(v[:-1]+v[1:])/2,v[-1]+(v[-1]-v[-2])/2]
    expected_area=np.abs(np.diff(np.sin(np.deg2rad(edge(lat)))))[ii]*np.abs(np.diff(np.deg2rad(edge(lon))))[jj]
    same(area,expected_area,"Spherical area weights")
    gs=read(RES/"tables/grid_area_weighted_summary.csv")
    ratio=gs[(gs.metric=="mean_ratio")&(gs.season=="OND")&(gs.year>0)&(gs.support=="all_nine_and_reference_finite")]
    maxrow=ratio.loc[ratio.area_weighted_mean.idxmax()]
    extreme_year=int(maxrow.year)
    # Read every annual source only once. Independently recompute vectorized means/counts.
    for y in YEARS:
        with xr.open_dataset(base/f"rainfall_common_{y}.nc") as ds:
            dates=pd.DatetimeIndex(ds.time.values)
            check(dates.equals(pd.date_range(f"{y}-01-01",f"{y}-12-31")),f"Calendar {y}")
            same(ds.lat.values,lat,"Latitude"); same(ds.lon.values,lon,"Longitude")
            a=ds.iped_rainfall.transpose("time","lat","lon").values[:,ii,jj].astype(float)
            b=ds.imd_rainfall.transpose("time","lat","lon").values[:,ii,jj].astype(float)
        check(np.isfinite(a).all() and np.isfinite(b).all(),"Incomplete source")
        n=nd[nd.date.dt.year==y].sort_values("date")
        same(n.iped_mm,np.average(a,axis=1,weights=area),f"National IPED source {y}")
        same(n.imd_mm,np.average(b,axis=1,weights=area),f"National IMD source {y}")
        for s in SEASONS:
            select=masks(dates,y,s); x=a[select]; z=b[select]
            g=grid[(grid.year==y)&(grid.season==s)].sort_values("cell_id")
            u=x.mean(axis=0); v=z.mean(axis=0)
            rr=np.divide(v,u,out=np.full_like(u,np.nan),where=u!=0)
            same(g.iped_mean,u,f"{y}/{s} grid IPED mean")
            same(g.imd_mean,v,f"{y}/{s} grid IMD mean")
            same(g.mean_ratio,rr,f"{y}/{s} grid ratio")
            same(g.iped_total,x.sum(axis=0),f"{y}/{s} grid IPED total")
            same(g.imd_total,z.sum(axis=0),f"{y}/{s} grid IMD total")
            for t in THRESHOLDS:
                k=tag(t); hitx=x>=t; hity=z>=t
                same(g[f"iped_count_{k}"],hitx.sum(axis=0),f"{y}/{s} IPED count {k}")
                same(g[f"imd_count_{k}"],hity.sum(axis=0),f"{y}/{s} IMD count {k}")
                same(g[f"freq_diff_{k}"],100*(hity.sum(axis=0)-hitx.sum(axis=0))/len(x),f"{y}/{s} freq diff {k}")
            # Deterministic cells + highest finite ratio; verify all independent metrics.
            ord=np.argsort(np.where(np.isfinite(rr),rr,-np.inf))
            for i in sorted(set([0,1093,2187,3280,4373,int(ord[-1])])):
                compare(g.iloc[i],x[:,i],z[:,i],f"Grid sample {y}/{s}/{i}")
        print(f"{y}: source national series, all cell means/ratios/totals/counts and sampled metrics PASS",flush=True)
    # Validate entire fixed-support ratio summary across 9 years + pooled reference.
    for s in SEASONS:
        blocks=[grid[(grid.year==y)&(grid.season==s)].sort_values("cell_id") for y in YEARS]
        blocks.append(ref[ref.season==s].sort_values("cell_id"))
        arr=np.stack([g.mean_ratio.to_numpy(float) for g in blocks])
        fixed=np.isfinite(arr).all(axis=0)
        for y,vals in zip(YEARS+[0],arr):
            r=gs[(gs.metric=="mean_ratio")&(gs.season==s)&(gs.year==y)&(gs.support=="all_nine_and_reference_finite")].iloc[0]
            check(int(r.finite_cells)==int(fixed.sum()),"Fixed ratio support count")
            same(r.area_weighted_mean,np.average(vals[fixed],weights=area[fixed]),"Fixed support ratio summary")
        if s=="OND":
            g=blocks[YEARS.index(extreme_year)].copy()
            g=g.loc[fixed,["cell_id","lat","lon","iped_mean","imd_mean","mean_ratio","cell_area_sr"]].copy()
            g["weighted_contribution"]=g.mean_ratio*g.cell_area_sr/area[fixed].sum()
            g=g.sort_values("weighted_contribution",ascending=False)
            print("\nOND EXTREME RATIO DIAGNOSTIC")
            print(f"Year: {extreme_year}; fixed support: {fixed.sum()}; exact weighted ratio: {g.weighted_contribution.sum():.9f}")
            print(g.head(10).to_string(index=False,float_format=lambda v:f"{v:.12g}"))
            print(f"Top 1 contribution: {g.weighted_contribution.iloc[0]:.9f}; top 10 contribution: {g.weighted_contribution.head(10).sum():.9f}")
            print("Ratio is mean of local ratios, not ratio of regional means. No cells excluded or ratios modified.")
    # Independent OLS using polyfit for all national metrics and a fixed set of city examples.
    for df,stable,key in [(national,read(RES/"stability/national_stability.csv"),"scope"),(city,read(RES/"stability/city_stability.csv"),"city")]:
        for row in stable[stable.metric.isin(["mean_ratio","mean_diff","pearson","spearman","freq_diff_25","p95_diff","p99_diff","f1_25"])].to_dict("records"):
            g=df[(df[key]==row[key])&(df.season==row["season"])].sort_values("year")
            v=g[row["metric"]].to_numpy(float); finite=np.isfinite(v)
            check(int(row["n_years"])==int(finite.sum()),"Stability sample count")
            expected=np.polyfit(YEARS,v,1)[0] if finite.all() else np.nan
            same(row["ols_slope_per_year"],expected,"Independent OLS slope")
            same(row["sample_sd"],np.std(v[finite],ddof=1) if finite.sum()>1 else np.nan,"Independent sample SD")
    files=sorted((RES/"figures").glob("*.png"))
    check(len(files)==11,"Figure count")
    for f in files:
        a=mpimg.imread(f); check(a.ndim==3 and min(a.shape[:2])>500,f"Invalid image {f.name}")
    print("Fixed ratio aggregation, sampled independent slopes/SD, all 11 PNG decoding: PASS")
    print("M13 INDEPENDENT SAVED-OUTPUT AUDIT PASS; extreme ratio interpretation and visual review pending.")

if __name__=="__main__":
    main()
