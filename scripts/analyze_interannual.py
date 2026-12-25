"""M13.2-M13.5: interannual stability and descriptive drift, 2015-2023.
Run from repository root with the existing M11 script alongside this file.
No historical output is modified. No quantile mapping or boundary processing.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import tempfile
import shutil
import warnings

import numpy as np
import pandas as pd
import analyze_grid_seasonal as m11

BASE = "ac6aafffee065a5f741fab8ff7564ea417259d8a"
TAGS = {"m9-complete":"1f8ac1661dd15cd4fd17e40afb5e49130aa2de15",
        "m10-complete":"09f2d8a7e7598c60ca9e5f220a5f52053ee1af7b",
        "m11-complete":"a419d627559c34e31c0384329607fa6f3bf37226",
        "m12-complete":BASE}
YEARS = np.arange(2015,2024)
DATES = pd.date_range("2015-01-01","2023-12-31")
SEASONS = {"JJAS":[6,7,8,9],"OND":[10,11,12],"annual":list(range(1,13))}
CITIES = ["Mumbai","Kochi","Chennai","Surat","Bhopal","Jabalpur","Ahmedabad",
          "Rajkot","Indore","Raipur","Vadodara","Kanpur","Nagpur","Nashik","Guwahati","Agra"]
MAPPED = [4,1,3,4,3,4,3,2,4,2,4,3,4,2,6,2]
RETAINED = [2,0,1,3,3,4,3,2,4,2,4,3,4,2,6,2]
EXTRA = ["mean_diff","iped_total","imd_total","total_diff","iped_wet_days",
         "imd_wet_days","p95_diff","p99_diff"]
FIELDS = list(m11.FIELDS)+EXTRA
INTENSIVE = ["iped_mean","imd_mean","mean_ratio","mean_diff","pearson","spearman",
             "iped_p95","imd_p95","p95_diff","iped_p99","imd_p99","p99_diff"]
for t in (2.5,10,25,65):
    k=m11.tag(t)
    INTENSIVE += [f"iped_freq_{k}",f"imd_freq_{k}",f"freq_diff_{k}"]
for t in (10,25):
    INTENSIVE += [f"hit_rate_{t}",f"far_{t}",f"f1_{t}"]
STABILITY = INTENSIVE + ["iped_total","imd_total","total_diff","iped_wet_days","imd_wet_days"] + [
    f"{p}_count_{m11.tag(t)}" for t in (2.5,10,25,65) for p in ("iped","imd")]
CV = {k for k in STABILITY if k.startswith(("iped_","imd_"))} | {"mean_ratio"}
# CV is appropriate only for a nonnegative quantity with a positive, non-negligible mean.
require = m11.require

def log(*a): print(*a,flush=True)
def git(root,*a):
    return subprocess.check_output(["git",*a],cwd=root,text=True,encoding="utf-8").strip()
def check_git(root):
    require(git(root,"branch","--show-current")=="main","Expected main branch")
    require(git(root,"rev-parse","HEAD")==BASE,"HEAD differs from M12 checkpoint")
    for tag,sha in TAGS.items(): require(git(root,"rev-parse",tag+"^{commit}")==sha,f"Tag mismatch: {tag}")
    require(not git(root,"diff","--name-status","HEAD","--"),"Historical tracked files changed")
    require(not git(root,"diff","--cached","--name-status","HEAD","--"),"Staged changes present")

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def protected(root):
    # Tracked baseline plus historical outputs (including ignored/local figures and
    # geometry), analytical inputs, and processed inputs. No raw-data redistribution.
    paths=set()
    raw=subprocess.check_output(["git","ls-files","-z"],cwd=root).decode("utf-8")
    for k in raw.split("\0"):
        if k: paths.add(root/k)
    for d in ("docs","results","data/m9/common_grid","data/m9/processed","data/m12"):
        base=root/d
        if base.is_dir():
            paths.update(p for p in base.rglob("*") if p.is_file() and
                         not p.relative_to(root).as_posix().startswith(("docs/m13/","results/m13/")))
    # Any file named by either prior manifest must also be included.
    for n,expected in (("m11",23),("m12",51)):
        path=root/f"docs/{n}/protected_input_sha256.json"
        old=json.loads(path.read_text(encoding="utf-8-sig"))
        require(isinstance(old,dict) and len(old)==expected,f"{n} manifest count/format mismatch")
        for k,v in old.items():
            p=(root/k.replace("\\","/")).resolve()
            require(p.is_relative_to(root.resolve()) and p.is_file(),f"Missing/unsafe manifest path: {k}")
            paths.add(p)
    result={}
    for p in sorted(paths):
        require(p.is_file(),f"Missing protected file {p}")
        result[p.relative_to(root).as_posix()]=digest(p)
    for n,expected in (("m11",23),("m12",51)):
        old=json.loads((root/f"docs/{n}/protected_input_sha256.json").read_text(encoding="utf-8-sig"))
        require(all(result.get(k.replace("\\","/"))==v for k,v in old.items()),f"{n} protected input mismatch")
        log(f"{n.upper()} historical manifest: {expected}/{expected} PASS")
    return result

def season_mask(dates,season): return np.asarray(dates.month.isin(SEASONS[season]))
def stats(a,b,calendar):
    a=np.asarray(a,dtype=float); b=np.asarray(b,dtype=float)
    require(a.shape==b.shape==(calendar,),"Calendar/series length mismatch")
    good=np.isfinite(a)&np.isfinite(b); n=int(good.sum())
    require(not np.isinf(a).any() and not np.isinf(b).any(),"Infinite rainfall")
    require(not (a<0).any() and not (b<0).any(),"Negative rainfall")
    eligible=10*n>=9*calendar
    out=dict(calendar_days=calendar,paired_days=n,coverage_pct=100*n/calendar,eligible=eligible)
    out.update({k:np.nan for k in FIELDS})
    if not eligible: return out
    x=a[good]; y=b[good]; out.update(m11.cell_stats(x,y))
    out.update(mean_diff=out["imd_mean"]-out["iped_mean"],
               iped_wet_days=int((x>=2.5).sum()),imd_wet_days=int((y>=2.5).sum()),
               p95_diff=out["imd_p95"]-out["iped_p95"],
               p99_diff=out["imd_p99"]-out["iped_p99"])
    if n==calendar:
        out.update(iped_total=float(x.sum()),imd_total=float(y.sum()),total_diff=float(y.sum()-x.sum()))
    return out

def load_grid(root):
    import xarray as xr
    base=root/"data/m9/common_grid"
    with xr.open_dataset(base/"common_masks_2015_2023.nc") as ds:
        lat=ds.lat.values.copy(); lon=ds.lon.values.copy()
        mask=ds.common_complete_mask.transpose("lat","lon").values==1
        stored_count=ds.common_valid_days.transpose("lat","lon").values.copy()
        stored_ever=ds.common_ever_valid.transpose("lat","lon").values==1
    require(mask.shape==(121,117) and int(mask.sum())==4374,"M9 complete mask mismatch")
    ii,jj=np.where(mask); count=np.zeros(mask.shape,dtype=np.int32)
    area=m11.areas(lat,lon)[ii,jj]
    require(np.isclose(area.sum(),.0760532285203248,rtol=1e-7),"M10 fixed area mismatch")
    a=[]; b=[]
    for year in YEARS:
        with xr.open_dataset(base/f"rainfall_common_{year}.nc") as ds:
            d=pd.DatetimeIndex(ds.time.values)
            require(d.equals(pd.date_range(f"{year}-01-01",f"{year}-12-31")),f"{year}: calendar mismatch")
            require(np.array_equal(ds.lat.values,lat) and np.array_equal(ds.lon.values,lon),f"{year}: grid mismatch")
            require({"iped_rainfall","imd_rainfall","common_valid","valid_weight_fraction"}<=set(ds.data_vars),"Missing M9 variables")
            x=ds.iped_rainfall.transpose("time","lat","lon").values.astype(float)
            y=ds.imd_rainfall.transpose("time","lat","lon").values.astype(float)
            raw=ds.common_valid.transpose("time","lat","lon").values
            require(np.isin(raw[np.isfinite(raw)],[0,1]).all(),"Nonbinary M9 paired mask")
            good=raw==1
            require(np.array_equal(good,np.isfinite(x)&np.isfinite(y)),f"{year}: paired mask mismatch")
            require(not np.isinf(x).any() and not np.isinf(y).any() and not (x<0).any() and not (y<0).any(),"Invalid rainfall")
            count+=good.sum(axis=0).astype(np.int32)
            require(good[:,mask].all(),f"{year}: incomplete fixed mask")
            a.append(x[:,ii,jj]); b.append(y[:,ii,jj])
            log(f"{year}: original calendar and fixed complete support PASS")
    require(np.array_equal(count,stored_count) and np.array_equal(count>0,stored_ever) and
            np.array_equal(count==3287,mask),"Reconstructed M9 masks differ")
    require(int(count.sum())==14509312 and int(stored_ever.sum())==4417,"M9 common count mismatch")
    a=np.concatenate(a); b=np.concatenate(b)
    require(a.shape==b.shape==(3287,4374),"Complete-grid array shape mismatch")
    return a,b,lat,lon,ii,jj,area

def group_dates(dates):
    for s in SEASONS:
        for y in YEARS:
            yield s,int(y),season_mask(dates,s)&(dates.year==y)
        yield s,0,season_mask(dates,s)

def series_table(a,b,dates,metadata):
    return pd.DataFrame([{**metadata,"season":s,"year":y,**stats(a[m],b[m],int(m.sum()))}
                         for s,y,m in group_dates(dates)])

def grid_tables(a,b,lat,lon,ii,jj,area):
    n=len(ii); frames=[]
    ids=np.arange(n)
    for s,y,m in group_dates(DATES):
        x=a[m]; z=b[m]; days=int(m.sum())
        rows=[stats(x[:,i],z[:,i],days) for i in ids]
        frame=pd.DataFrame(rows)
        frame.insert(0,"year",y); frame.insert(0,"season",s)
        frame["cell_id"]=ids; frame["lat"]=lat[ii]; frame["lon"]=lon[jj]
        frame["cell_area_sr"]=area; frames.append(frame)
        log(f"Grid statistics: {s} {y or 'full period'} ({n} cells)")
    return pd.concat(frames,ignore_index=True)

def bool_array(s):
    v=s.astype(str).str.lower()
    require(v.isin(["true","false","1","0"]).all(),"Unexpected paired_valid encoding")
    return v.isin(["true","1"]).to_numpy()

def load_city(root):
    path=root/"results/m12/daily_series/city_daily_rainfall.csv"
    df=pd.read_csv(path,parse_dates=["date"])
    require(len(df)==52592 and set(df.city)==set(CITIES),"M12 city daily inventory differs")
    rows=[]
    for c,mapped,kept in zip(CITIES,MAPPED,RETAINED):
        g=df[df.city==c].sort_values("date")
        dates=pd.DatetimeIndex(g.date)
        require(dates.equals(DATES),f"{c}: date inventory differs")
        require(g.mapped_cells.eq(mapped).all() and g.retained_cells.eq(kept).all(),f"{c}: footprint counts changed")
        status="unavailable_no_complete_common_cell" if kept==0 else ("reduced_mapped_footprint" if kept<mapped else "full_mapped_footprint")
        require(g.primary_status.eq(status).all(),f"{c}: primary status changed")
        require(g.retained_area_pct.nunique()==1,f"{c}: varying retained area")
        x=g.iped_mm.to_numpy(float); y=g.imd_mm.to_numpy(float)
        valid=bool_array(g.paired_valid)
        require(np.array_equal(valid,np.isfinite(x)&np.isfinite(y)),f"{c}: M12 validity mismatch")
        require(valid.all() if kept else (np.isnan(x).all() and np.isnan(y).all()),f"{c}: unavailable/complete support changed")
        if kept: require(np.allclose(g.paired_area_pct_of_retained,100,rtol=0,atol=1e-8),f"{c}: daily retained support changed")
        rows.append(series_table(x,y,dates,dict(city=c,primary_status=status,mapped_cells=mapped,retained_cells=kept,
                                       retained_area_pct=float(g.retained_area_pct.iloc[0]))))
    result=pd.concat(rows,ignore_index=True)
    require(len(result[result.year>0])==432 and int(result.loc[result.year>0,"eligible"].sum())==405,"City record counts")
    baseline=pd.read_csv(root/"results/m12/tables/city_seasonal_statistics.csv")
    compare_baseline(result,baseline,["city","season"])
    pbase=root/"results/m12/kochi_proxy"
    meta=json.loads((pbase/"proxy_metadata.json").read_text(encoding="utf-8-sig"))
    require(meta["status"]=="available" and np.isclose(meta["target_lat"],10) and np.isclose(meta["target_lon"],76.5),"Kochi exploratory proxy metadata differs")
    p=pd.read_csv(pbase/"daily_series.csv",parse_dates=["date"]).sort_values("date")
    require(pd.DatetimeIndex(p.date).equals(DATES) and bool_array(p.paired_valid).all() and p.city.eq("Kochi").all(),"Proxy dates/coverage mismatch")
    require(p.scope.eq("secondary_nearby_grid_cell_proxy_not_municipal").all(),"Proxy scope mismatch")
    proxy=series_table(p.iped_mm.to_numpy(float),p.imd_mm.to_numpy(float),DATES,
                       dict(city="Kochi",scope="secondary_nearby_grid_cell_proxy_not_municipal",target_lat=10.,target_lon=76.5))
    compare_baseline(proxy,pd.read_csv(pbase/"seasonal_statistics.csv"),["city","season"])
    log("M12 primary and separate proxy full-period metrics reproduce saved M12: PASS")
    return result,proxy

def compare_baseline(new,old,keys):
    a=new[new.year==0].set_index(keys).sort_index(); b=old.set_index(keys).sort_index()
    require(a.index.equals(b.index),"Full-period baseline keys mismatch")
    for k in m11.FIELDS:
        require(np.allclose(a[k],b[k],rtol=1e-9,atol=1e-9,equal_nan=True),f"M12 full-period metric mismatch: {k}")

def add_departures(df,keys):
    # Only intensive metrics have a comparable full-period reference.
    ref=df[df.year==0].set_index(keys)
    yearly=df[df.year>0].copy()
    index=pd.MultiIndex.from_frame(yearly[keys]) if len(keys)>1 else pd.Index(yearly[keys[0]])
    for k in INTENSIVE:
        yearly[f"{k}_departure"]=yearly[k].to_numpy()-ref[k].reindex(index).to_numpy()
    return yearly

def stability_vectors(v,reference,metric):
    # v: [nine years, entities]; summaries retain partial finite series.
    v=np.asarray(v,dtype=float)
    require(v.ndim==2 and v.shape[0]==9,"Expected nine ordered annual values")
    n=np.isfinite(v).sum(axis=0)
    z=np.where(np.isfinite(v),v,np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        mean=np.nanmean(z,axis=0); med=np.nanmedian(z,axis=0)
        sd=np.nanstd(z,axis=0,ddof=1); lo=np.nanmin(z,axis=0); hi=np.nanmax(z,axis=0)
    slope=np.full(n.shape,np.nan)
    good=n==9
    t=YEARS.astype(float)-YEARS.mean()
    slope[good]=(t[:,None]*z[:,good]).sum(axis=0)/(t@t)
    cv=np.full(n.shape,np.nan)
    if metric in CV:
        valid=(n>=2)&(mean>1e-12)&(lo>=0)
        cv[valid]=sd[valid]/mean[valid]
    ref=np.asarray(reference,dtype=float)
    dep=np.where(np.isfinite(ref),mean-ref,np.nan) if metric in INTENSIVE else np.full(n.shape,np.nan)
    return dict(n_years=n,mean=mean,median=med,sample_sd=sd,minimum=lo,maximum=hi,
                interannual_range=hi-lo,cv=cv,ols_slope_per_year=slope,
                full_period_reference=ref,mean_annual_minus_full_period=dep)

def cube(df,season,key,entities):
    g=df[df.season==season]
    return np.stack([g[g.year==y].set_index(key).reindex(entities)[STABILITY].to_numpy(float) for y in [*YEARS,0]])
def stability_table(df,key,entities):
    out=[]
    for s in SEASONS:
        a=cube(df,s,key,entities)
        for j,k in enumerate(STABILITY):
            d=stability_vectors(a[:9,:,j],a[9,:,j],k)
            out.append(pd.DataFrame({key:entities,"season":s,"metric":k,**d}))
    return pd.concat(out,ignore_index=True)

def spatial_summary(grid,area):
    """Two explicit supports: yearly finite and common finite across all 9 + ref.
    Matched percentile comparisons use both datasets' finite metrics.
    """
    out=[]; matched=[]
    for s in SEASONS:
        g=grid[grid.season==s]
        blocks=[g[g.year==y].sort_values("cell_id") for y in [*YEARS,0]]
        for k in FIELDS:
            a=np.stack([b[k].to_numpy(float) for b in blocks])
            fixed=np.isfinite(a).all(axis=0)
            for j,y in enumerate([*YEARS,0]):
                for label,ok in (("year_specific_finite",np.isfinite(a[j])),("all_nine_and_reference_finite",fixed)):
                    w=area[ok]; val=a[j,ok]
                    out.append(dict(season=s,year=int(y),metric=k,support=label,finite_cells=int(ok.sum()),
                        support_area_sr=float(w.sum()),support_area_pct=float(100*w.sum()/area.sum()),
                        area_weighted_mean=float(np.average(val,weights=w)) if len(w) else np.nan,
                        pooled_cell_day_count=int(val.sum()) if len(w) and ("_count_" in k or k.startswith(("tp_","fp_","fn_","tn_"))) else np.nan))
        for k in ["mean","p95","p99"]+[f"freq_{m11.tag(t)}" for t in (2.5,10,25,65)]:
            a=np.stack([b[f"iped_{k}"].to_numpy(float) for b in blocks]); b=np.stack([c[f"imd_{k}"].to_numpy(float) for c in blocks])
            both=np.isfinite(a)&np.isfinite(b); fixed=both.all(axis=0)
            for j,y in enumerate([*YEARS,0]):
                for label,ok in (("year_specific_matched",both[j]),("all_nine_and_reference_matched",fixed)):
                    w=area[ok]; x=float(np.average(a[j,ok],weights=w)) if len(w) else np.nan
                    z=float(np.average(b[j,ok],weights=w)) if len(w) else np.nan
                    matched.append(dict(season=s,year=int(y),metric=k,support=label,finite_cells=int(ok.sum()),
                         support_area_pct=float(100*w.sum()/area.sum()),iped_area_weighted_mean=x,imd_area_weighted_mean=z,imd_minus_iped=z-x))
    return pd.DataFrame(out),pd.DataFrame(matched)

def equal_city_summary(city):
    out=[]
    for s in SEASONS:
        g=city[(city.season==s)&(city.city!="Kochi")]
        blocks=[g[g.year==y].set_index("city").reindex([c for c in CITIES if c!="Kochi"]) for y in [*YEARS,0]]
        for k in FIELDS:
            a=np.stack([b[k].to_numpy(float) for b in blocks])
            fixed=np.isfinite(a).all(axis=0)
            for j,y in enumerate([*YEARS,0]):
                for label,ok in (("year_specific_finite",np.isfinite(a[j])),("all_nine_and_reference_finite",fixed)):
                    out.append(dict(season=s,year=int(y),metric=k,support=label,finite_cities=int(ok.sum()),
                                    equal_city_mean=float(a[j,ok].mean()) if ok.any() else np.nan))
    return pd.DataFrame(out)

def summary_stability(df,value,support):
    g=df[df.support==support].copy()
    out=[]
    for s in SEASONS:
        for k in STABILITY:
            h=g[(g.season==s)&(g.metric==k)].set_index("year")
            d=stability_vectors(h.reindex(YEARS)[value].to_numpy()[:,None],np.array([h.loc[0,value]]),k)
            out.append(dict(season=s,metric=k,support=support,**{a:b[0] for a,b in d.items()}))
    return pd.DataFrame(out)

def validate(df,expected,eligible):
    yr=df[df.year>0]
    require(len(yr)==expected and int(yr.eligible.sum())==eligible,"Unexpected year-season record count")
    require((yr.loc[yr.eligible,"coverage_pct"]==100).all(),"Incomplete primary eligible support")
    require(yr.loc[~yr.eligible,FIELDS].isna().all().all(),"Unavailable statistic not NaN")
    for t in (2.5,10,25,65):
        k=m11.tag(t); good=yr[yr.eligible]
        for p in ("iped","imd"):
            require(np.allclose(good[f"{p}_freq_{k}"],100*good[f"{p}_count_{k}"]/good.paired_days),"Event frequency identity")
        require(np.allclose(good[f"freq_diff_{k}"],good[f"imd_freq_{k}"]-good[f"iped_freq_{k}"]),"Event difference identity")
        if t in (10,25):
            require(((good[f"tp_{k}"]+good[f"fp_{k}"]+good[f"fn_{k}"]+good[f"tn_{k}"])==good.paired_days).all(),"Event contingency identity")
    require(yr.loc[yr.season=="OND",["iped_p99","imd_p99"]].isna().all().all(),"OND yearly P99 must be undefined")
    good=yr[yr.eligible]
    for p in ("iped","imd"):
        require(np.allclose(good[f"{p}_total"],good[f"{p}_mean"]*good.calendar_days),"Cumulative rainfall identity")
        for q,n in ((95,20),(99,100)):
            require(np.array_equal(good[f"{p}_p{q}"].notna().to_numpy(),(good[f"{p}_wet_days"]>=n).to_numpy()),"Wet percentile eligibility mismatch")
    for y in YEARS:
        for s in SEASONS:
            g=yr[(yr.year==y)&(yr.season==s)]
            need=int((season_mask(DATES,s)&(DATES.year==y)).sum())
            require(g.calendar_days.eq(need).all(),"Calendar season length mismatch")

def self_test():
    m11.self_test()
    a=np.array([0.,2.5,10,25,65]); b=np.array([0.,0.,20,25,100])
    s=stats(a,b,5)
    require(s["iped_count_2p5"]==4 and s["imd_count_2p5"]==3 and s["iped_total"]==102.5,"Synthetic count/total test")
    require(stats(np.zeros(10),np.r_[np.zeros(9),np.nan],10)["eligible"],"90% eligibility")
    require(np.isnan(stats(np.zeros(10),np.r_[np.zeros(9),np.nan],10)["imd_total"]),"Incomplete total must be NaN")
    require(np.isnan(stats(np.full(10,np.nan),np.full(10,np.nan),10)["iped_count_10"]),"Unavailable counts must be NaN")
    z=np.column_stack([2.+.3*(YEARS-2015), np.r_[np.arange(8.),np.nan]])
    d=stability_vectors(z,np.array([3.,4.]),"mean_ratio")
    require(np.isclose(d["ols_slope_per_year"][0],.3) and np.isnan(d["ols_slope_per_year"][1]),"Slope/partial year test")
    require(np.isclose(d["sample_sd"][0],np.std(z[:,0],ddof=1)),"Sample SD test")
    require(sum((DATES.year==2016)&season_mask(DATES,"annual"))==366 and sum(season_mask(DATES,"OND"))==828,"Calendar test")
    log("M13 synthetic metrics, missing values, calendar and slope: PASS")

def figures(national,grid_summary,matched,cities,grid_stab,lat,lon,ii,jj,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm,Normalize
    plt.rcParams.update({"font.size":10,"axes.titlesize":11,"figure.dpi":120})
    colors=["#2563eb","#d97706","#059669","#7c3aed"]
    fixed="all_nine_and_reference_finite"
    def save(fig,name):
        fig.savefig(out/f"{name}.png",dpi=300,bbox_inches="tight")
        plt.close(fig)
    def series(ax,values,label,c):
        values=np.asarray(values,dtype=float)
        if np.isfinite(values).any(): ax.plot(YEARS,values,marker="o",ms=3,lw=1.5,label=label,color=c)
        else: ax.plot([],[],label=label+" (N/A)",color=c)
    def finish(ax,title,unit,ref=None):
        ax.set_title(title); ax.set_ylabel(unit); ax.set_xticks(YEARS); ax.tick_params(axis="x",rotation=45)
        if ref is not None: ax.axhline(ref,color="#64748b",ls="--",lw=.8)
        ax.grid(alpha=.22); ax.legend(fontsize=8)
    def nat(s,k): return national[(national.season==s)&(national.year>0)].set_index("year").reindex(YEARS)[k]
    def gs(s,k):
        return grid_summary[(grid_summary.season==s)&(grid_summary.metric==k)&(grid_summary.support==fixed)].set_index("year").reindex(YEARS).area_weighted_mean
    def panels(name,title,series_specs,unit,source,ref=None):
        fig,axes=plt.subplots(1,3,figsize=(15,4),layout="constrained",sharey=True)
        for s,ax in zip(SEASONS,axes):
            for j,(k,label) in enumerate(series_specs): series(ax,source(s,k),label,colors[j%4])
            finish(ax,s.upper(),unit,ref)
        fig.suptitle(title); save(fig,name)
    panels("01_national_mean","Fixed-domain daily rainfall mean", [("iped_mean","IPED"),("imd_mean","IMD")],"mm/day",nat)
    fig,axes=plt.subplots(1,3,figsize=(15,4),layout="constrained",sharey=True)
    for s,ax in zip(SEASONS,axes):
        series(ax,nat(s,"mean_ratio"),"Ratio of national means",colors[0])
        series(ax,gs(s,"mean_ratio"),"Area-weighted local ratios",colors[1]); finish(ax,s.upper(),"IMD / IPED",1)
    fig.suptitle("Yearly ratio: two distinct aggregation methods"); save(fig,"02_rainfall_ratio")
    panels("03_grid_correlations","Area-weighted grid-cell daily correlations (fixed metric support)",[("pearson","Pearson"),("spearman","Spearman")],"Correlation",gs)
    panels("04_event_frequency_difference","Area-weighted grid-cell event-frequency differences",
           [(f"freq_diff_{m11.tag(t)}",f"≥{t} mm") for t in (2.5,10,25,65)],"Percentage points",gs,0)
    fig,axes=plt.subplots(2,3,figsize=(15,8),layout="constrained",sharey="row")
    for i,q in enumerate((95,99)):
        for j,s in enumerate(SEASONS):
            ax=axes[i,j]
            g=matched[(matched.season==s)&(matched.metric==f"p{q}")&(matched.support=="all_nine_and_reference_matched")].set_index("year").reindex(YEARS)
            series(ax,g.iped_area_weighted_mean,"IPED",colors[0]); series(ax,g.imd_area_weighted_mean,"IMD",colors[1])
            if not g.iped_area_weighted_mean.notna().any(): ax.text(.5,.5,"No fixed matched support",transform=ax.transAxes,ha="center")
            finish(ax,f"{s.upper()} P{q}","mm")
    fig.suptitle("Wet-day extremes: fixed matched grid statistic support"); save(fig,"05_wet_day_percentiles")
    fig,axes=plt.subplots(2,3,figsize=(15,8),layout="constrained",sharey=True)
    for i,t in enumerate((10,25)):
        for j,s in enumerate(SEASONS):
            ax=axes[i,j]
            for k,label,c in zip(("hit_rate","far","f1"),("Hit rate","FAR","F1"),colors): series(ax,gs(s,f"{k}_{t}"),label,c)
            finish(ax,f"{s.upper()} ≥{t} mm","Fraction"); ax.set_ylim(-.03,1.03)
    fig.suptitle("Grid event agreement, fixed metric support (IPED reference)"); save(fig,"06_event_agreement")
    def heat(keys,name,title):
        fig,axes=plt.subplots(len(keys),3,figsize=(16,5.6*len(keys)),layout="constrained",squeeze=False)
        for i,k in enumerate(keys):
            vals=cities[(cities.year>0)][k].dropna().to_numpy()
            if k=="mean_ratio":
                extent=max(0.05,float(np.max(np.abs(vals-1))) if len(vals) else 1)
                norm=TwoSlopeNorm(vmin=0.,vcenter=1,vmax=1+extent)
            else: norm=Normalize(-1,1)
            cmap=plt.get_cmap("RdBu_r").copy(); cmap.set_bad("#d1d5db")
            for j,s in enumerate(SEASONS):
                ax=axes[i,j]; g=cities[(cities.season==s)&(cities.year>0)].pivot(index="city",columns="year",values=k).reindex(index=CITIES,columns=YEARS)
                im=ax.imshow(np.ma.masked_invalid(g.to_numpy(float)),norm=norm,cmap=cmap,aspect="auto",interpolation="nearest")
                ax.set_xticks(range(9),YEARS,rotation=45); ax.set_yticks(range(16),CITIES); ax.set_title(f"{s.upper()} | {k.replace('_',' ')}")
                if j==2: fig.colorbar(im,ax=axes[i,:],shrink=.75)
        fig.suptitle(title+" | gray = undefined"); save(fig,name)
    heat(["mean_ratio"],"07_city_ratio_heatmap","Primary city rainfall ratios")
    heat(["pearson","spearman"],"08_city_correlation_heatmap","Primary city daily correlations")
    def maps(field,name,title,div=False):
        subset=grid_stab[(grid_stab.metric=="mean_ratio") & (grid_stab.n_years==9)]
        v=subset[field].to_numpy(float); finite=v[np.isfinite(v)]
        lim=max(1e-9,float(np.max(np.abs(finite))) if len(finite) else 1.)
        norm=Normalize(-lim,lim) if div else Normalize(0,lim)
        cmap=plt.get_cmap("RdBu_r" if div else "viridis").copy(); cmap.set_bad("#e5e7eb")
        fig,axes=plt.subplots(1,3,figsize=(15,5),layout="constrained")
        for s,ax in zip(SEASONS,axes):
            vals=subset[subset.season==s].set_index("cell_id").reindex(range(len(ii)))[field]
            z=np.full((len(lat),len(lon)),np.nan); z[ii,jj]=vals.to_numpy()
            im=ax.pcolormesh(m11.edges(lon),m11.edges(lat),np.ma.masked_invalid(z),norm=norm,cmap=cmap,shading="flat")
            ax.set_title(s.upper()); ax.set_xlabel("Longitude (°E)"); ax.set_ylabel("Latitude (°N)")
            ax.set_aspect(1/np.cos(np.deg2rad(np.mean(lat))))
        fig.colorbar(im,ax=axes,shrink=.75,label="Ratio/year" if div else "Ratio SD")
        fig.suptitle(title+" | gray = undefined / outside fixed domain"); save(fig,name)
    maps("sample_sd","09_spatial_ratio_variability","Interannual variability of local rainfall ratios (nine defined years)")
    maps("ols_slope_per_year","10_spatial_ratio_drift","Descriptive OLS slopes of local rainfall ratios (nine defined years)",True)
    # Counts use pooled local cell-day events, explicitly not national aggregated days.
    fig,axs=plt.subplots(4,3,figsize=(15,13),layout="constrained",squeeze=False,sharey="row")
    for i,t in enumerate((2.5,10,25,65)):
        for j,s in enumerate(SEASONS):
            ax=axs[i,j]
            for p,c in (("iped",colors[0]),("imd",colors[1])):
                g=grid_summary[(grid_summary.season==s)&(grid_summary.metric==f"{p}_count_{m11.tag(t)}")&(grid_summary.support==fixed)].set_index("year").reindex(YEARS)
                series(ax,g.pooled_cell_day_count,p.upper(),c)
            finish(ax,f"{s.upper()} ≥{t} mm","Cell-day events")
    fig.suptitle("Year-wise event counts on all 4,374 complete cells"); save(fig,"11_grid_event_counts")

def report(national,gs,cs,stability,out):
    def fmt(x): return f"{x:.6f}" if np.isfinite(x) else "N/A"
    lines=["# M13 computed interannual findings (review draft)","",
      "These statements are generated from saved analytical tables, not a causal or significance assessment.",
      "The M13 domain is fixed at 4,374 cells; M11 used 4,413 season-eligible cells. Do not equate their spatial statistics.",
      "National ratio is the ratio of area-weighted daily-series means. Local ratio summary is an area-weighted mean of cell ratios. Equal-city averages include reduced footprints and exclude Kochi proxy.","",
      "| Season | National full ratio | National yearly min/max | National slope/year | Grid full ratio (fixed metric support) | Grid yearly min/max | Equal-city full ratio (fixed metric support) | Equal-city yearly min/max |",
      "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for s in SEASONS:
        a=national[national.season==s]; y=a[a.year>0].mean_ratio
        d=stability[(stability.season==s)&(stability.metric=="mean_ratio")].iloc[0]
        g=gs[(gs.season==s)&(gs.metric=="mean_ratio")&(gs.support=="all_nine_and_reference_finite")]
        c=cs[(cs.season==s)&(cs.metric=="mean_ratio")&(cs.support=="all_nine_and_reference_finite")]
        gv=g[g.year>0].area_weighted_mean; cv=c[c.year>0].equal_city_mean
        lines.append(f"| {s} | {fmt(a.loc[a.year==0,'mean_ratio'].iloc[0])} | {fmt(y.min())} / {fmt(y.max())} | {fmt(d.ols_slope_per_year)} | {fmt(g.loc[g.year==0,'area_weighted_mean'].iloc[0])} | {fmt(gv.min())} / {fmt(gv.max())} | {fmt(c.loc[c.year==0,'equal_city_mean'].iloc[0])} | {fmt(cv.min())} / {fmt(cv.max())} |")
    lines += ["","## Year-wise national comparison","",
      "| Year | Season | IPED mm/day | IMD mm/day | Ratio | Difference mm/day | Pearson | Spearman |",
      "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in national[national.year>0].sort_values(["year","season"]).itertuples():
        lines.append(f"| {r.year} | {r.season} | {fmt(r.iped_mean)} | {fmt(r.imd_mean)} | {fmt(r.mean_ratio)} | {fmt(r.mean_diff)} | {fmt(r.pearson)} | {fmt(r.spearman)} |")
    lines += ["","## Interpretation limits and M14 implications",
      "- Annual rainfall climatology varies; variation in bias can coincide with changing rainfall magnitude or frequency. This is descriptive, not causal evidence.",
      "- Compare ratio, signed difference and rainfall magnitude jointly. A slope is not a formal trend test or evidence of a station network change.",
      "- P99 is undefined for each individual OND year; sparse other wet samples can also make extremes undefined. Fixed metric-support summaries may be undefined even when individual years have defined values.",
      "- Primary city footprints are not equivalent to original preliminary footprints; Mumbai, Chennai and Surat are reduced; Kochi remains unavailable.",
      "- Preserve M14's 2015–2020 calibration and 2021–2023 independent evaluation periods. M13 full-period diagnostics must not be used for tuning the correction model or choosing new split boundaries.",
      "- No claim that stability guarantees correction performance. Visual and independent saved-output review remain pending M13.6."]
    out.write_text("\n".join(lines)+"\n",encoding="utf-8")

def run(root):
    check_git(root)
    target=root/"results/m13"; doc_target=root/"docs/m13"
    require(not target.exists() and not doc_target.exists(),"M13 outputs already exist; refusing overwrite")
    before=protected(root); log(f"Protected snapshot: {len(before)} files")
    a,b,lat,lon,ii,jj,area=load_grid(root)
    national=series_table(a@(area/area.sum()),b@(area/area.sum()),DATES,{"scope":"national_fixed_domain_daily_area_mean"})
    grid=grid_tables(a,b,lat,lon,ii,jj,area)
    city,proxy=load_city(root)
    validate(national,27,27); validate(grid,118098,118098); validate(city,432,405); validate(proxy,27,27)
    require(len(grid[grid.year==0])==13122,"Grid reference count")
    require(grid.loc[grid.year>0].groupby(["season","year"]).cell_id.nunique().eq(4374).all(),"Grid identity count")
    require(city.loc[(city.city=="Kochi")&(city.year>0),FIELDS].isna().all().all(),"Primary Kochi must remain undefined")
    log("Yearly counts, coverage, event identities, percentiles and totals: PASS")
    gs,matched=spatial_summary(grid,area); cs=equal_city_summary(city)
    ns=stability_table(national,"scope",["national_fixed_domain_daily_area_mean"])
    gst=stability_table(grid,"cell_id",np.arange(len(ii)))
    cst=stability_table(city,"city",CITIES); pst=stability_table(proxy,"city",["Kochi"])
    with tempfile.TemporaryDirectory(prefix="m13-stage-",dir=root) as tmp:
        tmp=Path(tmp); res=tmp/"results"; docs=tmp/"docs"; docs.mkdir()
        for name in ("national","maps","city_statistics","kochi_proxy","stability","tables","figures"): (res/name).mkdir(parents=True)
        def save(frame,path): frame.to_csv(res/path,index=False,compression="infer")
        save(pd.DataFrame({"date":DATES,"iped_mm":a@(area/area.sum()),"imd_mm":b@(area/area.sum())}),"national/daily_series.csv")
        save(add_departures(national,["scope","season"]),"national/yearly_statistics.csv")
        save(national[national.year==0],"national/full_period_reference.csv")
        save(add_departures(grid,["cell_id","season"]),"maps/grid_yearly_statistics.csv.gz")
        save(grid[grid.year==0],"maps/grid_full_period_reference.csv.gz")
        save(add_departures(city,["city","season"]),"city_statistics/city_yearly_statistics.csv")
        save(city[city.year==0],"city_statistics/city_full_period_reference.csv")
        save(add_departures(proxy,["city","season"]),"kochi_proxy/proxy_yearly_statistics.csv")
        save(proxy[proxy.year==0],"kochi_proxy/proxy_full_period_reference.csv")
        save(gs,"tables/grid_area_weighted_summary.csv"); save(matched,"tables/grid_matched_support_summary.csv")
        save(cs,"tables/equal_city_summary.csv")
        save(ns,"stability/national_stability.csv")
        gst["lat"]=lat[ii[gst.cell_id.to_numpy(int)]]; gst["lon"]=lon[jj[gst.cell_id.to_numpy(int)]]
        save(gst,"stability/grid_cell_stability.csv.gz")
        save(cst,"stability/city_stability.csv"); save(pst,"kochi_proxy/proxy_stability.csv")
        save(summary_stability(gs,"area_weighted_mean","all_nine_and_reference_finite"),"stability/grid_summary_stability.csv")
        save(summary_stability(cs,"equal_city_mean","all_nine_and_reference_finite"),"stability/equal_city_stability.csv")
        figures(national,gs,matched,city,gst,lat,lon,ii,jj,res/"figures")
        report(national,gs,cs,ns,docs/"scientific_findings.md")
        methodology="""# M13 approved methodology
Study 2015–2023, zero date shift; JJAS 122 and OND 92 calendar days per year; annual 365/366. Fixed M9 complete-period mask (4,374 target cells) for national and grid analysis. Area weights use the existing M11 spherical-cell calculation. Full-period reference recomputed on the same M13 domain; M11 historical results are not modified. National metrics use the area-weighted daily aggregate, not area-weighted averages of individual cell metrics. Grid summaries include year-specific finite and all-nine-plus-full-period finite support; matched dataset summaries use common finite support of both datasets. No geographically varying support in primary drift comparisons. Pooled event counts are cell-day counts, not national event days.

M11 cell_stats reused: paired eligibility >=90%, fixed support makes supported M13 series 100% complete; threshold >=2.5,10,25,65 mm; event frequencies in percent, differences IMD minus IPED in percentage points; IPED reference; Pearson, average-rank Spearman; P95 requires 20 wet days, P99 100, linear interpolation. No imputation. Totals only for full calendar coverage; wet percentiles selected separately per dataset on matched paired days; percentile differences require both defined. Annual OND P99 cannot be defined. Full-period raw counts/totals are nine-year values, not comparable as yearly departures; only intensive metrics receive departures.

City series are directly reused from M12 (16 primary cities, 15 supported, reduced Mumbai/Chennai/Surat, unavailable Kochi); fixed retained footprints unchanged. Equal-city summaries exclude Kochi; varying finite support is labeled, fixed metric support required for primary summary drift. Separate Kochi proxy is not municipal rainfall.

Descriptive stability: defined-year count, mean, median, sample SD (ddof=1), min, max, range, CV (nonnegative ratio-scale variables and mean >1e-12 only, fraction). OLS slope on actual calendar years requires all nine finite values; no significance tests, arbitrary classifications or causal conclusions. Mean annual statistic minus full-period reference only for intensive metrics; means of ratios and pooled ratios are distinct. year=0 denotes the pooled full period. Grid-cell stability summaries with fewer than nine finite observations retain descriptive variability and undefined slope. Full period reference may be defined even if yearly values are not. Maps depict grid-cell coordinates, not political boundaries.

No quantile mapping, no split selection or model tuning. M14 calibration 2015–2020 and evaluation 2021–2023 unchanged. M13 is descriptive only; rainfall climatology and station-network changes cannot be causally separated using these rainfall series alone. Physical accumulation-window equivalence and historical municipality equivalence remain unverified. Raw datasets are not opened or altered.
"""
        (docs/"methodology.md").write_text(methodology,encoding="utf-8")
        log("Checking protected files again before publishing...")
        after=protected(root); require(before==after,"Historical protected files changed")
        check_git(root)
        (docs/"protected_input_sha256.json").write_text(json.dumps(before,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        (docs/"statistical_validation.md").write_text(
            "# M13 batch analytical validation\n\n"
            "- M11 and M13 synthetic tests: PASS.\n"
            "- M9 exact calendars, grid coordinates, finite intersection, reconstructed paired masks and complete fixed support: PASS.\n"
            "- Expected year-season records national 27, grid 118098, primary cities 432 (405 supported), separate proxy 27: PASS.\n"
            "- M12 pooled primary and separate proxy statistics reproduced from saved daily series: PASS.\n"
            "- Event count/frequency/contingency identities, wet-percentile availability, complete-only cumulative totals, and OND yearly P99 undefined: PASS.\n"
            f"- Historical manifests M11 23/23 and M12 51/51 plus {len(before)} before/after protected files: PASS.\n"
            "- Protected snapshot covers tracked baseline, historical docs/results and processed analytical inputs; raw untracked files not rehashed unless named in a prior protected manifest.\n"
            "- Final independent saved-output validation, visual review, documentation closure and Git checkpoint remain M13.6.\n",encoding="utf-8")
        require(not target.exists() and not doc_target.exists(),"M13 output appeared unexpectedly")
        target.parent.mkdir(exist_ok=True); doc_target.parent.mkdir(exist_ok=True)
        shutil.move(str(res),str(target))
        try: shutil.move(str(docs),str(doc_target))
        except Exception:
            shutil.move(str(target),str(res))
            raise
    log("M13.2–M13.5 ANALYTICAL GENERATION COMPLETE; M13.6 review/closure pending")
    log(national[national.year>0][["year","season","iped_mean","imd_mean","mean_ratio","pearson","spearman"]].to_string(index=False))
    log("Read docs/m13/scientific_findings.md for computed descriptive results.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    self_test()
    if not args.self_test: run(args.root.resolve())

if __name__=="__main__": main()
