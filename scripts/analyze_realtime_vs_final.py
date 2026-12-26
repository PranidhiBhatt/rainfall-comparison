"""M15.2–M15.3: July 2025 IMD real-time endpoint vs final archive.
Run from the project root. Never modifies M8–M14 or original data.
Requires the official real-time GrADS control file in data/m15/metadata.
Date-label comparison; historical first-publication vintage and physical
accumulation-window equivalence are not established by these files alone.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import re
import shutil
import tempfile

import numpy as np
import pandas as pd
from scipy.stats import rankdata, ks_2samp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATES = pd.date_range("2025-07-01", "2025-07-31")
LAT = np.arange(129)*.25+6.5
LON = np.arange(135)*.25+66.5
THRESH = (2.5,10,25,65)
CITIES = ["Mumbai","Kochi","Chennai","Surat","Bhopal","Jabalpur","Ahmedabad","Rajkot",
          "Indore","Raipur","Vadodara","Kanpur","Nagpur","Nashik","Guwahati","Agra"]
RETAINED = dict(zip(CITIES,[2,0,1,3,3,4,3,2,4,2,4,3,4,2,6,2]))
M15_START = "a30d3f3e05b19025a7ca03e5c15d4d861bad8498"
LIMIT = ("Comparison of historical dates retrieved from the official real-time portal "
         "against the final archive; exact first-issued provisional vintage and physical "
         "accumulation-window equivalence have not been independently documented. "
         "No independent IPED observations for July 2025; mappings measure revision sensitivity only.")
NAN = float("nan")

def require(cond,msg):
    if not cond: raise ValueError(msg)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def dump(p,obj):
    p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False,default=str)+"\n",encoding="utf-8")

def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def div(a,b): return float(a/b) if b else NAN

def corr(a,b):
    if len(a)<2 or np.ptp(a)==0 or np.ptp(b)==0:return NAN
    return float(np.corrcoef(a,b)[0,1])

def fields():
    names=["mean_rt_mm","mean_final_mm","mean_revision_mm","ratio_rt_final","ratio_final_rt",
           "mae_mm","rmse_mm","pearson","spearman","changed_exact_pct","increase_pct","decrease_pct",
           "rt_p95_mm","final_p95_mm","rt_p99_mm","final_p99_mm","rt_max_mm","final_max_mm",
           "rt_total_mm","final_total_mm","total_revision_mm","ks_distance"]
    for t in THRESH:
        k=str(t).replace(".","p")
        names.extend(f"{s}_{k}" for s in ("rt_count","final_count","rt_freq_pct","final_freq_pct","revision_freq_pp","classification_changes"))
        if t in (10,25):
            names.extend(f"{s}_{k}" for s in ("hits","misses","false_alarms","correct_negatives","hit_rate","far","f1"))
    return names

def stats(rt,final,calendar=31):
    rt=np.asarray(rt,float);final=np.asarray(final,float)
    require(rt.shape==final.shape,"comparison shape mismatch")
    ok=np.isfinite(rt)&np.isfinite(final)
    x,y=rt[ok],final[ok];n=len(x)
    out={"calendar_days":calendar,"paired_days":n,"coverage_pct":100*n/calendar,"eligible":n>=int(np.ceil(.9*calendar)),
         **dict.fromkeys(fields(),NAN)}
    if not out["eligible"]:return out
    d=y-x
    out.update(mean_rt_mm=float(x.mean()),mean_final_mm=float(y.mean()),mean_revision_mm=float(d.mean()),
               ratio_rt_final=div(x.mean(),y.mean()),ratio_final_rt=div(y.mean(),x.mean()),
               mae_mm=float(np.abs(d).mean()),rmse_mm=float(np.sqrt(np.mean(d*d))),
               pearson=corr(x,y),spearman=corr(rankdata(x),rankdata(y)),
               changed_exact_pct=float(100*np.mean(d!=0)),increase_pct=float(100*np.mean(d>0)),
               decrease_pct=float(100*np.mean(d<0)),rt_max_mm=float(x.max()),final_max_mm=float(y.max()),
               ks_distance=float(ks_2samp(x,y,method="asymp").statistic))
    for name,v in (("rt",x),("final",y)):
        wet=v[v>=2.5]
        if len(wet)>=20:out[name+"_p95_mm"]=float(np.quantile(wet,.95,method="linear"))
        if len(wet)>=100:out[name+"_p99_mm"]=float(np.quantile(wet,.99,method="linear"))
    if n==calendar:out.update(rt_total_mm=float(x.sum()),final_total_mm=float(y.sum()),total_revision_mm=float(d.sum()))
    for t in THRESH:
        k=str(t).replace(".","p");a=x>=t;b=y>=t
        h=int(np.sum(a&b));m=int(np.sum(~a&b));f=int(np.sum(a&~b));c=int(np.sum(~a&~b))
        out.update({f"rt_count_{k}":h+f,f"final_count_{k}":h+m,f"rt_freq_pct_{k}":100*(h+f)/n,
                    f"final_freq_pct_{k}":100*(h+m)/n,f"revision_freq_pp_{k}":100*(m-f)/n,
                    f"classification_changes_{k}":m+f})
        if t in (10,25):
            out.update({f"hits_{k}":h,f"misses_{k}":m,f"false_alarms_{k}":f,f"correct_negatives_{k}":c,
                        f"hit_rate_{k}":div(h,h+m),f"far_{k}":div(f,h+f),f"f1_{k}":div(2*h,2*h+m+f)})
    return out

def control(root):
    meta=root/"data/m15/metadata"
    candidates=[]
    for p in meta.iterdir():
        if p.is_file() and p.suffix.lower() in (".ctl",".txt",".php",""):
            s=p.read_text(encoding="utf-8-sig",errors="replace")
            if re.search(r"(?im)^\s*XDEF\s+",s):candidates.append((p,s))
    require(len(candidates)==1,"Place exactly one official GrADS control file (.ctl or .txt) in data/m15/metadata; XDEF must be plain text.")
    p,s=candidates[0]
    for axis,count,start in (("XDEF",135,66.5),("YDEF",129,6.5)):
        match=re.search(rf"(?im)^\s*{axis}\s+(\d+)\s+LINEAR\s+([-\d.]+)\s+([-\d.]+)",s)
        require(match is not None,f"Cannot verify {axis} in {p.name}")
        require(tuple(map(float,match.groups()))==(count,start,.25),f"Unexpected {axis}: {match.group()}")
    m=re.search(r"(?im)^\s*UNDEF\s+([-+\d.eE]+)",s)
    require(m is not None and float(m.group(1))==-999,"Unexpected or missing UNDEF")
    options=" ".join(re.findall(r"(?im)^\s*OPTIONS\s+([^\r\n]+)",s)).lower().split()
    require(not set(options)&{"big_endian","byteswapped","yrev","xrev","sequential","cray_32bit","vax"},f"Unsupported control options: {options}")
    allowed={"little_endian","template","365_day_calendar"}
    require(set(options)<=allowed,f"Unreviewed control options: {options}")
    return p,s

def read_data(root):
    import xarray as xr
    p,ctl=control(root)
    base=root/"data/m15/raw"
    files=[base/"realtime"/f"rain_ind0.25_25_07_{d:02}.grd" for d in range(1,32)]
    require(all(f.is_file() and f.stat().st_size==69660 for f in files),"Missing or wrong-size real-time file")
    require(set(files)==set((base/"realtime").glob("*.grd")),"Unexpected additional .grd files")
    rt=np.stack([np.fromfile(f,dtype="<f4").reshape(129,135) for f in files]).astype(float)
    require(np.isfinite(rt).all() and np.all((rt>=0)|(rt==-999)),"Invalid real-time binary values")
    rt[rt==-999]=np.nan
    fn=base/"final/RF25_ind2025_rfp25.nc"
    with xr.open_dataset(fn) as ds:
        require(ds.RAINFALL.dims==("TIME","LATITUDE","LONGITUDE"),"Unexpected final dimension order")
        require(ds.RAINFALL.attrs.get("units","").lower()=="mm","Final units not mm")
        require(np.array_equal(ds.LATITUDE.values,LAT) and np.array_equal(ds.LONGITUDE.values,LON),"Grid mismatch")
        require(pd.DatetimeIndex(ds.TIME.values).equals(pd.date_range("2025-01-01","2025-12-31")),"Final dates invalid")
        f=ds.RAINFALL.sel(TIME=slice(DATES[0],DATES[-1])).values.astype(float)
        attrs=dict(ds.attrs); varattrs=dict(ds.RAINFALL.attrs)
    require(rt.shape==f.shape==(31,129,135),"Grid shape mismatch")
    require(not np.isinf(f).any() and not np.any(f[np.isfinite(f)]<0),"Invalid final values")
    return rt,f,files+[fn,p],{"control_file":p.name,"control_text":ctl,"final_global_attributes":attrs,"final_rainfall_attributes":varattrs}

def weights():
    low=np.deg2rad(LAT-.125);high=np.deg2rad(LAT+.125)
    return np.broadcast_to((6371**2*np.deg2rad(.25)*(np.sin(high)-np.sin(low)))[:,None],(129,135)).copy()

def cell_indices(lat,lon):
    i=int(round((lat-6.5)/.25));j=int(round((lon-66.5)/.25))
    require(0<=i<129 and 0<=j<135 and np.isclose(LAT[i],lat,atol=1e-9,rtol=0) and np.isclose(LON[j],lon,atol=1e-9,rtol=0),"Historical coordinates not on full grid")
    return i,j

def aggregate(rt,f,indices,w):
    if not indices: return np.full(31,NAN),np.full(31,NAN)
    i,j=zip(*indices);x,y=rt[:,i,j],f[:,i,j];ok=np.isfinite(x).all(axis=1)&np.isfinite(y).all(axis=1)
    a,b=np.full(31,NAN),np.full(31,NAN)
    a[ok]=np.average(x[ok],axis=1,weights=w);b[ok]=np.average(y[ok],axis=1,weights=w)
    return a,b

def extreme_rows(scope,city,x,y):
    ok=np.isfinite(x)&np.isfinite(y)
    ids=np.flatnonzero(ok)
    if len(ids)<28:return []
    a=sorted(ids,key=lambda i:(-x[i],i))[:20];b=sorted(ids,key=lambda i:(-y[i],i))[:20];overlap=len(set(a)&set(b))
    return [{"scope":scope,"city":city,"date":str(DATES[i].date()),"rt_mm":x[i],"final_mm":y[i],"revision_mm":y[i]-x[i],
             "rt_top20_rank":a.index(i)+1 if i in a else NAN,"final_top20_rank":b.index(i)+1 if i in b else NAN,
             "top20_overlap_count":overlap,"top20_overlap_pct":100*overlap/20} for i in sorted(set(a)|set(b))]

def figures(out,nat,grid,city,daily,sens,rt,f):
    p=out/"figures";p.mkdir()
    def save(fig,name):
        fig.savefig(p/name,dpi=180,bbox_inches="tight");plt.close(fig)
    extent=[LON[0]-.125,LON[-1]+.125,LAT[0]-.125,LAT[-1]+.125]
    fig,ax=plt.subplots(1,3,figsize=(13,5),constrained_layout=True)
    maps=[grid.mean_rt_mm.to_numpy().reshape(129,135),grid.mean_final_mm.to_numpy().reshape(129,135),grid.mean_revision_mm.to_numpy().reshape(129,135)]
    vmax=max(np.nanmax(maps[0]),np.nanmax(maps[1]),1e-9);lim=max(np.nanmax(np.abs(maps[2])),1e-9)
    for a,m,title in zip(ax,maps,["Real-time mean","Final mean","Revision: final − real-time"]):
        rev="Revision" in title
        im=a.imshow(m,origin="lower",extent=extent,cmap="RdBu_r" if rev else "Blues",vmin=-lim if rev else 0,vmax=lim if rev else vmax)
        a.set(title=title,xlabel="Longitude (°E)",ylabel="Latitude (°N)");fig.colorbar(im,ax=a,shrink=.65,label="mm/day")
    fig.suptitle("July 2025 | ≥90% paired coverage per cell");save(fig,"01_grid_mean_and_revision.png")
    fig,ax=plt.subplots(2,1,figsize=(11,6),sharex=True,constrained_layout=True)
    ax[0].plot(DATES,nat.rt_mm,label="Real-time");ax[0].plot(DATES,nat.final_mm,label="Final");ax[0].legend();ax[0].set_ylabel("Area-weighted mm/day")
    ax[1].bar(DATES,nat.revision_mm,color="#547a9e");ax[1].axhline(0,color="black",lw=.7);ax[1].set_ylabel("Final − real-time (mm)");fig.suptitle("July 2025 | Fixed complete paired grid");save(fig,"02_national_daily.png")
    fig,ax=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
    ok=np.isfinite(rt)&np.isfinite(f)
    a,b=rt[ok],f[ok]
    hb=ax[0].hexbin(a,b,gridsize=65,mincnt=1,bins="log",cmap="viridis");mx=max(a.max(),b.max(),1);ax[0].plot([0,mx],[0,mx],"k--");ax[0].set(xlabel="Real-time (mm)",ylabel="Final (mm)");fig.colorbar(hb,ax=ax[0],label="Cell-day count")
    for v,l in [(a,"Real-time"),(b,"Final")]:
        z=np.sort(v);ax[1].plot(z,np.arange(1,len(z)+1)/len(z),label=l)
    ax[1].set(xlabel="Rainfall (mm)",ylabel="Empirical CDF");ax[1].legend();fig.suptitle("July 2025 | All paired cell-days (unweighted)");save(fig,"03_scatter_ecdf.png")
    c=city[city.eligible].copy()
    if len(c):
        fig,ax=plt.subplots(figsize=(10,6),constrained_layout=True)
        y=np.arange(len(c));ax.barh(y-.18,c.mean_rt_mm,height=.35,label="Real-time");ax.barh(y+.18,c.mean_final_mm,height=.35,label="Final")
        ax.set(yticks=y,yticklabels=c.city,xlabel="Mean rainfall (mm/day)",title="July 2025 | Supported primary cities");ax.invert_yaxis();ax.legend();save(fig,"04_city_mean.png")
        fig,ax=plt.subplots(1,2,figsize=(12,6),constrained_layout=True)
        m=c[[f"revision_freq_pp_{str(t).replace('.','p')}" for t in THRESH]].to_numpy(float);lim=max(np.nanmax(abs(m)),1e-9)
        h=ax[0].imshow(m,aspect="auto",cmap="RdBu_r",vmin=-lim,vmax=lim);fig.colorbar(h,ax=ax[0],label="Final − real-time (pp)")
        ax[0].set(xticks=range(4),xticklabels=THRESH,yticks=y,yticklabels=c.city,title="Frequency revisions",xlabel="Threshold (mm)")
        h=ax[1].imshow(c[["f1_10","f1_25"]].to_numpy(float),aspect="auto",cmap="viridis",vmin=0,vmax=1);fig.colorbar(h,ax=ax[1],label="F1")
        ax[1].set(xticks=[0,1],xticklabels=[10,25],yticks=y,yticklabels=c.city,title="Real-time vs final event agreement",xlabel="Threshold (mm)")
        save(fig,"05_city_event_metrics.png")
    s=sens[(sens.scope=="primary")&(sens.eligible)]
    if len(s):
        fig,ax=plt.subplots(figsize=(10,6),constrained_layout=True);y=np.arange(len(s))
        ax.barh(y-.18,s.raw_mae_mm,height=.35,label="Raw revision magnitude");ax.barh(y+.18,s.mapped_mae_mm,height=.35,label="Mapped revision magnitude")
        ax.set(yticks=y,yticklabels=s.city,xlabel="Mean absolute revision (mm)",title="Frozen M14 mapping sensitivity (not IPED accuracy)");ax.invert_yaxis();ax.legend();save(fig,"06_mapping_sensitivity.png")
    fig,ax=plt.subplots(figsize=(10,5),constrained_layout=True)
    for cityname in ["Mumbai","Bhopal"]:
        d=daily[daily.city==cityname];ax.plot(DATES,d.revision_mm,label=cityname)
    ax.axhline(0,color="black",lw=.7);ax.legend();ax.set(ylabel="Final − real-time (mm)",title="July 2025 | Selected primary cities");save(fig,"07_city_revision_series.png")
    fig,ax=plt.subplots(1,2,figsize=(10,5),constrained_layout=True)
    for a,k in zip(ax,["mae_mm","f1_25"]):
        m=grid[k].to_numpy().reshape(129,135);im=a.imshow(m,origin="lower",extent=extent,cmap="viridis",vmin=0,vmax=1 if k.startswith("f1") else None)
        a.set(xlabel="Longitude (°E)",ylabel="Latitude (°N)",title="MAE (mm)" if k=="mae_mm" else "F1 ≥25 mm");fig.colorbar(im,ax=a,shrink=.7)
    fig.suptitle("July 2025 | Eligible grid cells");save(fig,"08_grid_agreement.png")

def main(root):
    import quantile_mapping as m14
    out=root/"results/m15";docs=root/"docs/m15"
    require(not out.exists() and not docs.exists(),"M15 outputs already exist; will not overwrite.")
    # Verify exact previously audited city footprint and model files.
    historical=load(root/"docs/m14/protected_input_sha256.json")
    for rel in ["results/m12/city_footprints/target_cells.csv","results/m12/city_footprints/city_footprints.csv",
                "results/m12/kochi_proxy/proxy_metadata.json"]:
        require(sha(root/rel)==historical[rel],f"Protected input changed: {rel}")
    m14root=root/"results/m14";manifest=load(root/"docs/m14/generated_output_sha256.json")
    frozen=load(m14root/"models/frozen_model_index.json")
    for rel,h in manifest.items():require(sha(m14root/rel)==h,f"Historical M14 output changed: {rel}")
    models=m14.frozen_models(m14root,frozen)
    rt,f,inputs,metadata=read_data(root)
    before={str(p.relative_to(root)):sha(p) for p in inputs}
    w=weights();paired=np.isfinite(rt)&np.isfinite(f);counts=paired.sum(axis=0);fixed=counts==31
    require(fixed.any(),"No fixed complete-period comparison cells")
    x=np.average(rt[:,fixed],axis=1,weights=w[fixed]);y=np.average(f[:,fixed],axis=1,weights=w[fixed])
    nat=pd.DataFrame({"date":DATES,"rt_mm":x,"final_mm":y,"revision_mm":y-x})
    national=pd.DataFrame([{"scope":"fixed_complete_common_cells","fixed_cells":int(fixed.sum()),"area_km2":float(w[fixed].sum()),**stats(x,y)}])
    rows=[]
    for i,j in np.ndindex(129,135):
        rows.append({"latitude":LAT[i],"longitude":LON[j],"area_km2":w[i,j],"rt_valid_days":int(np.isfinite(rt[:,i,j]).sum()),
                     "final_valid_days":int(np.isfinite(f[:,i,j]).sum()),**stats(rt[:,i,j],f[:,i,j])})
    grid=pd.DataFrame(rows)
    summary=[]
    for k in fields():
        valid=grid.eligible & np.isfinite(grid[k])
        summary.append({"metric":k,"defined_cells":int(valid.sum()),"area_weighted_mean":float(np.average(grid.loc[valid,k],weights=grid.loc[valid,"area_km2"])) if valid.any() else NAN})
    ft=pd.read_csv(root/"results/m12/city_footprints/target_cells.csv")
    fp=pd.read_csv(root/"results/m12/city_footprints/city_footprints.csv")
    require(fp.city.tolist()==CITIES and set(ft.city)==set(CITIES),"City order/definitions changed")
    selected=ft[ft.included_in_primary.astype(str).str.lower().eq("true")]
    days=[];metrics=[];ext=[];sensitivity=[];mapping_days=[]
    def process(city,scope,indices,areas,modelkey):
        a,b=aggregate(rt,f,indices,areas)
        row={"city":city,"scope":scope,"retained_cells":len(indices),**stats(a,b)}
        metrics.append(row);ext.extend(extreme_rows(scope,city,a,b))
        model=models[modelkey];am,af=m14.transform(model,a);bm,bf=m14.transform(model,b)
        assert np.array_equal(np.isfinite(am),np.isfinite(bm))
        for n,date in enumerate(DATES):
            days.append({"city":city,"scope":scope,"date":date,"rt_mm":a[n],"final_mm":b[n],"revision_mm":b[n]-a[n]})
            mapping_days.append({"city":city,"scope":scope,"date":date,"model_id":model["model_id"],"rt_raw_mm":a[n],"final_raw_mm":b[n],
                                 "rt_mapped_mm":am[n],"final_mapped_mm":bm[n],"rt_mapping_flag":af[n],"final_mapping_flag":bf[n],
                                 "mapped_revision_mm":bm[n]-am[n]})
        raw,mapped=stats(a,b),stats(am,bm)
        sensitivity.append({"city":city,"scope":scope,"model_id":model["model_id"],"paired_days":mapped["paired_days"],"eligible":mapped["eligible"],
                            **{"raw_"+k:raw[k] for k in fields()},**{"mapped_"+k:mapped[k] for k in fields()},
                            "rt_upper_tail_count":int(np.sum(af=="upper_tail_extrapolation")),"final_upper_tail_count":int(np.sum(bf=="upper_tail_extrapolation"))})
    for city in CITIES:
        g=selected[selected.city==city]
        indices=[cell_indices(a,b) for a,b in zip(g.target_lat,g.target_lon)]
        require(len(indices)==len(set(indices))==RETAINED[city],f"Footprint mismatch {city}")
        area=g.spherical_area_km2.to_numpy(float)
        require(all(np.isclose(wa,w[i,j],rtol=1e-9) for wa,(i,j) in zip(area,indices)),f"Area mismatch {city}")
        process(city,"primary",indices,area,"primary_"+city.lower())
    i,j=cell_indices(10.,76.5)
    process("Kochi proxy","separate_nearby_cell_proxy",[(i,j)],[w[i,j]],"kochi_proxy")
    met=pd.DataFrame(metrics);daily=pd.DataFrame(days);sens=pd.DataFrame(sensitivity);md=pd.DataFrame(mapping_days);ex=pd.DataFrame(ext)
    require(len(daily)==527 and len(met)==17,"City/proxy row count mismatch")
    require(not met.loc[(met.city=="Kochi")&(met.scope=="primary"),"eligible"].any(),"Primary Kochi unexpectedly supported")
    require(grid.rt_p99_mm.isna().all() and grid.final_p99_mm.isna().all(),"P99 should be undefined")
    with tempfile.TemporaryDirectory(prefix="m15-",dir=root) as tmp:
        tmp=Path(tmp);r=tmp/"results";d=tmp/"docs";r.mkdir();d.mkdir()
        def csv(name,df):df.to_csv(r/name,index=False)
        csv("national_daily.csv",nat);csv("national_statistics.csv",national);csv("grid_statistics.csv",grid);csv("grid_area_weighted_summary.csv",pd.DataFrame(summary))
        for scope,sub in [("primary","city"),("separate_nearby_cell_proxy","kochi_proxy")]:
            for name,df in [("daily",daily),("statistics",met),("mapping_daily",md),("mapping_sensitivity",sens),("top20_extremes",ex)]:
                csv(sub+"_"+name+".csv",df[df.scope==scope] if "scope" in df else df)
        # Numerical monthly grid data for independent validation, no copies of raw source files.
        np.savez_compressed(r/"paired_support.npz",latitude=LAT,longitude=LON,paired_days=counts,fixed_complete_mask=fixed)
        figures(r,nat,grid,met[met.scope=="primary"],daily[daily.scope=="primary"],sens,rt,f)
        dump(d/"data_provenance.json",{"status":LIMIT,"analysis_period":"2025-07-01 to 2025-07-31","retrieval_date_user_context":"2026-12-26; exact retrieval time unverified",
          "real_time_source":"https://imdpune.gov.in/cmpg/Realtimedata/Rainfall/Rain_Download.html","final_source":"https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html",
          "baseline_checkpoint":M15_START,"source_sha256":before,"frozen_index_sha256":sha(m14root/"models/frozen_model_index.json"),**metadata})
        (d/"methodology.md").write_text("# M15 July 2025 methodology\n\n"+LIMIT+"\n\nNative 0.25° IMD grid; little-endian float32, longitude fastest, south-to-north, -999 missing; verify control grid and final coordinate/date metadata. No shift or regridding. Final is event reference; revision = final minus real-time; both rainfall ratios stated. Coverage ≥28/31; grid fixed complete cells for national series. City days require all originally retained cells valid in both products; never alter footprint. Primary Kochi unavailable, proxy separate. P95 minimum 20 wet observations per product on paired days; P99 minimum 100 (undefined). Top-20 dates rank on eligible paired days; chronological tie break. Exact changes are byte-decoded numeric inequalities, not significance. Mapping uses unmodified M14 city models; no refitting or IPED accuracy claims. Area-weighted grid summaries are means of local metrics, not pooled metrics. National event metrics apply to daily area-mean rainfall.\n",encoding="utf-8")
        require(all(sha(root/rel)==h for rel,h in before.items()),"Raw input modified")
        require(all(sha(m14root/rel)==h for rel,h in manifest.items()),"M14 output modified")
        dump(d/"generated_output_sha256.json",{p.relative_to(r).as_posix():sha(p) for p in sorted(r.rglob("*")) if p.is_file()})
        dump(d/"protected_input_sha256.json",{**before,**{rel:historical[rel] for rel in ["results/m12/city_footprints/target_cells.csv","results/m12/city_footprints/city_footprints.csv","results/m12/kochi_proxy/proxy_metadata.json"]},**{"results/m14/"+rel:h for rel,h in manifest.items()}})
        require(not out.exists() and not docs.exists(),"Publication collision")
        shutil.move(str(r),out)
        try:shutil.move(str(d),docs)
        except Exception:
            shutil.move(str(out),r);raise
    print("M15.2–M15.3 GENERATION COMPLETE (independent audit pending)")
    print("Real-time valid cell-days:",int(np.isfinite(rt).sum()),"Final valid:",int(np.isfinite(f).sum()))
    print("Paired cell-days:",int(paired.sum()),"Fixed complete cells:",int(fixed.sum()),"Eligible grid cells:",int(grid.eligible.sum()))
    print("Supported primary cities:",int(met[met.scope=="primary"].eligible.sum()))
    print(national.to_string(index=False,columns=["fixed_cells","mean_rt_mm","mean_final_mm","mean_revision_mm","mae_mm","rmse_mm","pearson","spearman"]))
    print(met[["city","scope","paired_days","mean_revision_mm","mae_mm","f1_10","f1_25"]].to_string(index=False))
    print("CAVEAT:",LIMIT)

def self_test():
    a=np.array([0,10,25,65]+[2.5]*27,float)
    b=np.array([10,0,25,65]+[2.5]*27,float)
    s=stats(a,b)
    assert s["paired_days"]==31 and s["mean_revision_mm"]==0 and s["hits_10"]==2 and s["misses_10"]==1 and s["false_alarms_10"]==1 and s["f1_10"]==2/3
    assert np.isnan(s["rt_p99_mm"])
    a[:4]=np.nan
    assert not stats(a,b)["eligible"]
    assert cell_indices(19,73)==(50,26)
    x=np.ones((31,129,135));y=x*2;x[0,50,26]=np.nan
    a,b=aggregate(x,y,[(50,26),(51,26)],[1,1])
    assert np.isnan(a[0]) and np.isnan(b[0]) and np.all(a[1:]==1) and np.all(b[1:]==2)
    with tempfile.TemporaryDirectory() as p:
        r=Path(p);(r/"data/m15/metadata").mkdir(parents=True);(r/"data/m15/metadata/sample.ctl").write_text("XDEF 135 LINEAR 66.5 0.25\nYDEF 129 LINEAR 6.5 0.25\nUNDEF -999\nOPTIONS little_endian\n")
        control(r)
    print("M15 SYNTHETIC SELF-TEST PASS (not real-data validation)")

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--self-test",action="store_true");parser.add_argument("--root",type=Path,default=Path.cwd());args=parser.parse_args()
    if args.self_test:self_test()
    else:main(args.root.resolve())
