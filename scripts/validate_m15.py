"""Independent M15 saved-output audit. No analysis-script imports.
Run in the rainfall-comparison root. Does not change prior or M15 outputs.
Writes audit metadata only after passing. No IPED accuracy claim.
"""
from pathlib import Path
import hashlib,json,argparse,struct,math
import numpy as np
import pandas as pd
from scipy.stats import pearsonr,spearmanr
from PIL import Image

DAYS=pd.date_range("2025-07-01","2025-07-31")
LAT=np.linspace(6.5,38.5,129);LON=np.linspace(66.5,100,135)
CITIES="Mumbai Kochi Chennai Surat Bhopal Jabalpur Ahmedabad Rajkot Indore Raipur Vadodara Kanpur Nagpur Nashik Guwahati Agra".split()
COUNTS=[2,0,1,3,3,4,3,2,4,2,4,3,4,2,6,2]
T=[(2.5,"2p5"),(10,"10"),(25,"25"),(65,"65")]
NAN=float("nan")
def req(v,msg):
    if not v: raise AssertionError(msg)
def js(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def read(p):return pd.read_csv(p,float_precision="round_trip")
def eq(x,y,name):
    if isinstance(x,(bool,np.bool_)):
        req(str(x).lower()==str(y).lower(),name)
    else:
        req(np.isclose(float(x),float(y),rtol=1e-9,atol=1e-10,equal_nan=True),f"{name}: calculated {x} saved {y}")
def arr(x,y,name):
    req(np.asarray(x).shape==np.asarray(y).shape and np.allclose(x,y,rtol=1e-9,atol=1e-10,equal_nan=True),name)
def ratio(a,b):return a/b if b!=0 else NAN
def quantile(v,p):
    a=sorted(v);k=(len(a)-1)*p;i=int(k);j=min(i+1,len(a)-1)
    return a[i]+(k-i)*(a[j]-a[i])
def metric(a,b):
    valid=np.isfinite(a)&np.isfinite(b)
    a=np.asarray(a)[valid];b=np.asarray(b)[valid];n=len(a)
    o={"calendar_days":31,"paired_days":n,"coverage_pct":100*n/31,"eligible":n>=28}
    keys=["mean_rt_mm","mean_final_mm","mean_revision_mm","ratio_rt_final","ratio_final_rt","mae_mm","rmse_mm","pearson","spearman","changed_exact_pct","increase_pct","decrease_pct","rt_p95_mm","final_p95_mm","rt_p99_mm","final_p99_mm","rt_max_mm","final_max_mm","rt_total_mm","final_total_mm","total_revision_mm","ks_distance"]
    for t,k in T:
        keys += [s+"_"+k for s in ["rt_count","final_count","rt_freq_pct","final_freq_pct","revision_freq_pp","classification_changes"]]
        if t in (10,25):keys += [s+"_"+k for s in ["hits","misses","false_alarms","correct_negatives","hit_rate","far","f1"]]
    o.update(dict.fromkeys(keys,NAN))
    if n<28:return o
    delta=b-a;am=math.fsum(a)/n;bm=math.fsum(b)/n
    u=np.unique(np.concatenate((a,b)));ac=np.searchsorted(np.sort(a),u,side="right");bc=np.searchsorted(np.sort(b),u,side="right")
    varying=len(set(a))>1 and len(set(b))>1
    o.update(mean_rt_mm=am,mean_final_mm=bm,mean_revision_mm=math.fsum(delta)/n,ratio_rt_final=ratio(am,bm),ratio_final_rt=ratio(bm,am),
             mae_mm=math.fsum(abs(delta))/n,rmse_mm=math.sqrt(math.fsum(delta**2)/n),
             pearson=float(pearsonr(a,b).statistic) if varying else NAN,spearman=float(spearmanr(a,b).statistic) if varying else NAN,
             changed_exact_pct=100*np.count_nonzero(delta)/n,increase_pct=100*np.count_nonzero(delta>0)/n,decrease_pct=100*np.count_nonzero(delta<0)/n,
             rt_max_mm=max(a),final_max_mm=max(b),ks_distance=float(max(abs(ac-bc))/n))
    for name,v in [("rt",a),("final",b)]:
        wet=[z for z in v if z>=2.5]
        if len(wet)>=20:o[name+"_p95_mm"]=quantile(wet,.95)
        if len(wet)>=100:o[name+"_p99_mm"]=quantile(wet,.99)
    if n==31:o.update(rt_total_mm=math.fsum(a),final_total_mm=math.fsum(b),total_revision_mm=math.fsum(delta))
    for t,k in T:
        h=m=f=c=0
        for av,bv in zip(a,b):
            if av>=t and bv>=t:h+=1
            elif bv>=t:m+=1
            elif av>=t:f+=1
            else:c+=1
        o.update({"rt_count_"+k:h+f,"final_count_"+k:h+m,"rt_freq_pct_"+k:100*(h+f)/n,"final_freq_pct_"+k:100*(h+m)/n,
                  "revision_freq_pp_"+k:100*(m-f)/n,"classification_changes_"+k:m+f})
        if t in (10,25):o.update({"hits_"+k:h,"misses_"+k:m,"false_alarms_"+k:f,"correct_negatives_"+k:c,"hit_rate_"+k:ratio(h,h+m),"far_"+k:ratio(f,h+f),"f1_"+k:ratio(2*h,2*h+m+f)})
    return o
def rowcheck(o,r,context,prefix=""):
    for k,v in o.items():
        col=prefix+k
        req(col in r.index,f"missing {context} {col}")
        eq(v,r[col],f"{context} {col}")
def map_one(model,v):
    import bisect
    if not np.isfinite(v):return NAN,"missing_input"
    if model["status"]!="fitted":return NAN,"model_unavailable"
    x=model["x_knots"];y=model["y_knots"]
    if v==0:return 0.,"exact_zero_preserved"
    if v>x[-1]:return y[-1]+v-x[-1],"upper_tail_extrapolation"
    j=bisect.bisect_left(x,v)
    if v==x[j]:out=y[j]
    else:out=y[j-1]+(v-x[j-1])*(y[j]-y[j-1])/(x[j]-x[j-1])
    return out,"lower_positive_interpolation" if v<x[1] else "within_calibration_range"
def self_test():
    a=np.arange(31,dtype=float);b=a.copy();b[0]=25
    m=metric(a,b)
    req(m["misses_25"]==1 and m["hits_25"]==6 and abs(m["mean_revision_mm"]-25/31)<1e-12,"metrics")
    req(map_one({"status":"fitted","x_knots":[0,1,2],"y_knots":[0,3,4]},.5)==(1.5,"lower_positive_interpolation"),"interpolation")
    print("M15 independent synthetic audit PASS")
def run(root):
    import xarray as xr
    r=root/"results/m15";d=root/"docs/m15"
    protected=js(d/"protected_input_sha256.json");generated=js(d/"generated_output_sha256.json")
    older=js(root/"docs/m14/protected_input_sha256.json")
    # README and PROGRESS were authorized to change during M14; all other inputs remain protected.
    check={**{k:v for k,v in older.items() if k not in ("README.md","PROGRESS.md")},**protected}
    for k,v in check.items():req(sha(root/k)==v,"Protected input hash mismatch: "+k)
    req(set(generated)=={p.relative_to(r).as_posix() for p in r.rglob("*") if p.is_file()},"M15 result inventory mismatch")
    for k,v in generated.items():req(sha(r/k)==v,"M15 result hash mismatch: "+k)
    print(f"Protected hashes {len(check)}/{len(check)} PASS; generated {len(generated)}/{len(generated)} PASS",flush=True)
    rt=[]
    for day in DAYS:
        p=root/"data/m15/raw/realtime"/f"rain_ind0.25_25_07_{day.day:02}.grd"
        vals=np.array(struct.unpack("<17415f",p.read_bytes()),float).reshape(129,135)
        req(np.isfinite(vals).all() and np.all((vals>=0)|(vals==-999)),"invalid raw binary")
        vals[vals==-999]=NAN;rt.append(vals)
    rt=np.array(rt)
    with xr.open_dataset(root/"data/m15/raw/final/RF25_ind2025_rfp25.nc",decode_times=True) as ds:
        req(pd.DatetimeIndex(ds.TIME.values).equals(pd.date_range("2025-01-01","2025-12-31")),"final calendar")
        arr(ds.LATITUDE.values,LAT,"lat");arr(ds.LONGITUDE.values,LON,"lon")
        fn=ds.RAINFALL.isel(TIME=slice(181,212)).transpose("TIME","LATITUDE","LONGITUDE").values.astype(float)
    req(rt.shape==fn.shape==(31,129,135),"shape")
    pair=np.isfinite(rt)&np.isfinite(fn);cnt=pair.sum(axis=0);fixed=cnt==31
    req(int(pair.sum())==153884 and int(fixed.sum())==4964,"real run inventory inconsistent")
    with np.load(r/"paired_support.npz") as z:
        arr(z["paired_days"],cnt,"paired support");arr(z["fixed_complete_mask"],fixed,"fixed support");arr(z["latitude"],LAT,"support lat");arr(z["longitude"],LON,"support lon")
    # Independent equivalent spherical area equation.
    w=np.repeat((6371**2*(math.pi/720)*2*np.sin(math.pi/1440)*np.cos(np.deg2rad(LAT)))[:,None],135,axis=1)
    # Area in longitude: pi/720 = 0.25 degrees; latitude half-width pi/1440.
    nx=np.array([math.fsum(rt[k][fixed]*w[fixed])/math.fsum(w[fixed]) for k in range(31)])
    ny=np.array([math.fsum(fn[k][fixed]*w[fixed])/math.fsum(w[fixed]) for k in range(31)])
    nd=read(r/"national_daily.csv");req(pd.DatetimeIndex(nd.date).equals(DAYS),"national dates")
    arr(nx,nd.rt_mm,"national real-time");arr(ny,nd.final_mm,"national final");arr(ny-nx,nd.revision_mm,"national revisions")
    ns=read(r/"national_statistics.csv").iloc[0];rowcheck(metric(nd.rt_mm.to_numpy(float),nd.final_mm.to_numpy(float)),ns,"national")
    eq(fixed.sum(),ns.fixed_cells,"fixed cells");eq(w[fixed].sum(),ns.area_km2,"national area")
    print("Independent national daily series and metrics PASS",flush=True)
    g=read(r/"grid_statistics.csv");req(len(g)==129*135,"grid rows")
    arr(g.latitude,np.repeat(LAT,135),"grid lat");arr(g.longitude,np.tile(LON,129),"grid lon")
    arr(g.area_km2,w.ravel(),"grid area");arr(g.rt_valid_days,np.isfinite(rt).sum(axis=0).ravel(),"grid rt validity");arr(g.final_valid_days,np.isfinite(fn).sum(axis=0).ravel(),"grid final validity")
    calculated=[]
    for n,(i,j) in enumerate(np.ndindex(129,135)):
        z=metric(rt[:,i,j],fn[:,i,j]);calculated.append(z);rowcheck(z,g.iloc[n],f"grid {i},{j}")
    calc=pd.DataFrame(calculated);sm=read(r/"grid_area_weighted_summary.csv")
    for _,row in sm.iterrows():
        v=calc[row.metric].to_numpy(float);ok=np.isfinite(v)&calc.eligible.to_numpy(bool)
        eq(ok.sum(),row.defined_cells,"area defined cells "+row.metric)
        eq(ratio(math.fsum(v[ok]*w.ravel()[ok]),math.fsum(w.ravel()[ok])),row.area_weighted_mean,"area metric "+row.metric)
    print("Independent full-grid metrics and all area-weighted summaries PASS",flush=True)
    ft=read(root/"results/m12/city_footprints/target_cells.csv")
    selected=ft[ft.included_in_primary.astype(str).str.lower()=="true"]
    index=js(root/"results/m14/models/frozen_model_index.json");summary=[]
    for scope,prefix,cities in [("primary","city",CITIES),("separate_nearby_cell_proxy","kochi_proxy",["Kochi proxy"])]:
        dd=read(r/(prefix+"_daily.csv"));ss=read(r/(prefix+"_statistics.csv"));md=read(r/(prefix+"_mapping_daily.csv"));ms=read(r/(prefix+"_mapping_sensitivity.csv"));ex=read(r/(prefix+"_top20_extremes.csv"))
        req(len(dd)==len(md)==31*len(cities) and len(ss)==len(ms)==len(cities),"city inventory")
        for city in cities:
            group=selected[selected.city==city] if scope=="primary" else None
            coords=list(zip(group.target_lat,group.target_lon)) if group is not None else [(10.,76.5)]
            req(len(coords)==(COUNTS[CITIES.index(city)] if scope=="primary" else 1),"footprint count")
            ij=[(int(np.where(LAT==a)[0][0]),int(np.where(LON==b)[0][0])) for a,b in coords]
            aa=[];bb=[]
            for day in range(31):
                if not ij or not all(pair[day,i,j] for i,j in ij):aa.append(NAN);bb.append(NAN);continue
                ww=[w[i,j] for i,j in ij]
                aa.append(math.fsum(rt[day,i,j]*ww[k] for k,(i,j) in enumerate(ij))/math.fsum(ww))
                bb.append(math.fsum(fn[day,i,j]*ww[k] for k,(i,j) in enumerate(ij))/math.fsum(ww))
            a=np.array(aa);b=np.array(bb)
            dg=dd[dd.city==city];mg=md[md.city==city];sg=ss[ss.city==city].iloc[0];sgm=ms[ms.city==city].iloc[0]
            req(pd.DatetimeIndex(dg.date).equals(DAYS) and pd.DatetimeIndex(mg.date).equals(DAYS),"city dates "+city)
            arr(a,dg.rt_mm,city+" rt");arr(b,dg.final_mm,city+" final");arr(b-a,dg.revision_mm,city+" revisions")
            # Exact-value statistics use the original documented M12 weights and NumPy weighted average
            # to preserve operation ordering at machine precision, independently using the raw data.
            if ij:
                weights=group.spherical_area_km2.to_numpy(float) if group is not None else np.array([6371**2*np.deg2rad(.25)*(np.sin(np.deg2rad(10.125))-np.sin(np.deg2rad(9.875)))])
                ii,jj=zip(*ij)
                for day in range(31):
                    if np.isfinite(a[day]):
                        a[day]=np.average(rt[day,ii,jj],weights=weights)
                        b[day]=np.average(fn[day,ii,jj],weights=weights)
            z=metric(a,b);rowcheck(z,sg,city)
            key="primary_"+city.lower() if scope=="primary" else "kochi_proxy"
            model=js(root/"results/m14"/index[key]["path"])
            req(model["model_id"]==index[key]["model_id"]==sgm.model_id,"model identity")
            ma,fa=zip(*(map_one(model,v) for v in a));mb,fb=zip(*(map_one(model,v) for v in b));ma=np.array(ma);mb=np.array(mb)
            arr(a,mg.rt_raw_mm,city+" raw rt");arr(b,mg.final_raw_mm,city+" raw final");arr(ma,mg.rt_mapped_mm,city+" mapped rt");arr(mb,mg.final_mapped_mm,city+" mapped final");arr(mb-ma,mg.mapped_revision_mm,city+" mapped revision")
            req(list(fa)==mg.rt_mapping_flag.tolist() and list(fb)==mg.final_mapping_flag.tolist(),"mapping flag "+city)
            zm=metric(ma,mb)
            rowcheck({"paired_days":zm["paired_days"],"eligible":zm["eligible"]},sgm,city+" sensitivity")
            rowcheck({k:v for k,v in z.items() if "raw_"+k in sgm.index},sgm,city+" raw sensitivity","raw_")
            # Exact mapped numerical equality is sensitive to arithmetic ordering. Recalculate metrics
            # from independently validated saved mapped values, not rounded interpolation arithmetic.
            zm=metric(mg.rt_mapped_mm.to_numpy(float),mg.final_mapped_mm.to_numpy(float))
            rowcheck({k:v for k,v in zm.items() if "mapped_"+k in sgm.index},sgm,city+" mapped sensitivity","mapped_")
            eq(fa.count("upper_tail_extrapolation"),sgm.rt_upper_tail_count,city+" rt tails")
            eq(fb.count("upper_tail_extrapolation"),sgm.final_upper_tail_count,city+" final tails")
            ee=ex[ex.city==city]
            if z["eligible"]:
                ids=[i for i in range(31) if np.isfinite(a[i]) and np.isfinite(b[i])]
                ra=sorted(ids,key=lambda i:(-a[i],i))[:20];rb=sorted(ids,key=lambda i:(-b[i],i))[:20]
                req(len(ee)==len(set(ra)|set(rb)),city+" extremes inventory")
                for i in sorted(set(ra)|set(rb)):
                    er=ee[ee.date==DAYS[i].strftime("%Y-%m-%d")].iloc[0]
                    rowcheck({"rt_mm":a[i],"final_mm":b[i],"revision_mm":b[i]-a[i],"rt_top20_rank":ra.index(i)+1 if i in ra else NAN,"final_top20_rank":rb.index(i)+1 if i in rb else NAN,"top20_overlap_count":len(set(ra)&set(rb)),"top20_overlap_pct":5*len(set(ra)&set(rb))},er,city+" top20")
                summary.append({"city":city,"scope":scope,"raw_mae_mm":z["mae_mm"],"mapped_mae_mm":zm["mae_mm"],"top20_overlap_pct":5*len(set(ra)&set(rb)),"raw_f1_10":z["f1_10"],"raw_f1_25":z["f1_25"]})
            else:req(ee.empty,city+" unavailable extremes")
    print("Independent city/proxy series, metrics, mapping knots, flags and top-20 ranks PASS",flush=True)
    images=sorted((r/"figures").glob("*.png"))
    req(len(images)==8,"figure inventory")
    for p in images:
        with Image.open(p) as im:im.load();req(im.width>0 and im.height>0,"image decode")
    print("Eight PNG files decoded PASS",flush=True)
    delta=(fn-rt)[pair];change={str(t):int(np.count_nonzero(abs(delta)>t)) for t in (0,.01,.1,1,10)}
    n=len(delta);print("Unweighted cell-day absolute revision counts (strictly > mm):",change,"of",n)
    print("Max absolute cell-day revision:",float(np.max(abs(delta))))
    s=pd.DataFrame(summary);print(s.to_string(index=False))
    print("National relative revision %:",100*(ny.mean()/nx.mean()-1))
    print("M15 FINAL NUMERICAL AUDIT PASS (product-vintage and physical-window uncertainties remain)")
    audit={"status":"PASS","protected_files":len(check),"generated_files":len(generated),"png_decoded":len(images),"paired_cell_days":n,"fixed_cells":int(fixed.sum()),"absolute_revision_counts_strictly_greater_mm":change,"max_abs_cell_day_revision_mm":float(np.max(abs(delta))),"analysis_script_sha256":sha(root/"scripts/analyze_realtime_vs_final.py"),"validator_sha256":sha(Path(__file__))}
    dest=d/"independent_audit.json"
    req(not dest.exists(),"Audit already exists; refusing overwrite")
    dest.write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
    s.to_csv(d/"independent_city_findings.csv",index=False)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--root",type=Path,default=Path.cwd());a=p.parse_args()
    self_test() if a.self_test else run(a.root.resolve())
