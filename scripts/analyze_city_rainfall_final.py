"""M12.2–M12.5: approved municipal-boundary proxy analysis.

Run from rainfall-comparison root. No download or modification of old outputs.
Uses the approved combined boundary collection, positive-area source-cell intersection, fixed complete paired support, and separate Kochi proxy. Primary and secondary outputs never mix.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import shutil
import sys

import numpy as np
import pandas as pd

BASE = "a419d627559c34e31c0384329607fa6f3bf37226"
TAGS = {"m9-complete": "1f8ac1661dd15cd4fd17e40afb5e49130aa2de15",
        "m10-complete": "09f2d8a7e7598c60ca9e5f220a5f52053ee1af7b",
        "m11-complete": BASE}
CITIES = {
    "Mumbai": ("Maharashtra", ("mumbai", "bombay", "brihanmumbai")),
    "Kochi": ("Kerala", ("kochi", "cochin", "ernakulam")),
    "Chennai": ("Tamil Nadu", ("chennai", "madras")),
    "Surat": ("Gujarat", ("surat",)),
    "Bhopal": ("Madhya Pradesh", ("bhopal",)),
    "Jabalpur": ("Madhya Pradesh", ("jabalpur",)),
    "Ahmedabad": ("Gujarat", ("ahmedabad", "ahmadabad", "amdavad")),
    "Rajkot": ("Gujarat", ("rajkot",)),
    "Indore": ("Madhya Pradesh", ("indore",)),
    "Raipur": ("Chhattisgarh", ("raipur",)),
    "Vadodara": ("Gujarat", ("vadodara", "baroda")),
    "Kanpur": ("Uttar Pradesh", ("kanpur", "cawnpore")),
    "Nagpur": ("Maharashtra", ("nagpur",)),
    "Nashik": ("Maharashtra", ("nashik", "nasik")),
    "Guwahati": ("Assam", ("guwahati", "gauhati")),
    "Agra": ("Uttar Pradesh", ("agra",)),
}
SEASONS = {"JJAS": ([6,7,8,9],1098), "OND": ([10,11,12],828),
           "annual": (list(range(1,13)),3287)}
DATES = pd.date_range("2015-01-01", "2023-12-31")
SOURCE_URL = "https://bharatlas.com/view/sbm_ulbs"
SOURCE_DOWNLOAD = "https://data.bharatlas.com/boundaries/sbm-ulbs/SBM_ULBs.geojson"
R = 6371.0  # km, physical area reporting; cancels in weights

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def git(root,*args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

def check_git(root):
    require(git(root,"branch","--show-current") == "main","Expected main")
    require(git(root,"rev-parse","HEAD") == BASE,"HEAD differs from verified M11 checkpoint")
    for tag,sha in TAGS.items():
        require(git(root,"rev-parse",tag+"^{commit}") == sha, f"Checkpoint mismatch: {tag}")
    require(not git(root,"diff","--name-status","HEAD","--"),"Tracked files differ from M11 HEAD")
    require(not git(root,"diff","--cached","--name-status","HEAD","--"),"Staged changes present")

def protected(root):
    dirs = ["data/m9/common_grid","docs/m9","docs/m10","results/m10","docs/m11","results/m11"]
    result = {}
    for d in dirs:
        require((root/d).is_dir(), f"Missing protected directory: {d}")
        for p in sorted((root/d).rglob("*")):
            if p.is_file():
                result[p.relative_to(root).as_posix()] = digest(p)
    for d in ("scripts/analyze_grid_seasonal.py","scripts/analyze_temporal.py","scripts/prepare_multiyear.py"):
        require((root/d).is_file(),f"Missing protected script: {d}")
        result[d]=digest(root/d)
    return result

def norm(s):
    return re.sub(r"[^a-z0-9]+"," ",str(s).lower()).strip()

def read_source(path):
    with Path(path).open(encoding="utf-8-sig") as f:
        obj=json.load(f)
    require(obj.get("type")=="FeatureCollection", "Expected GeoJSON FeatureCollection")
    crs=obj.get("crs")
    if crs:
        require(any(x in str(crs).lower() for x in ("4326","crs84")), "Boundary CRS must be WGS84")
    require(len(obj.get("features",[]))>0,"No boundary features")
    return obj["features"]

def inventory(source, work):
    features=read_source(source); sha=digest(source)
    work.mkdir(parents=True,exist_ok=True)
    candidates=[]; full=[]
    for i,f in enumerate(features):
        props=f.get("properties") or {}
        proptext=" | ".join(f"{k}={v}" for k,v in props.items())
        values=norm(" ".join(str(v) for v in props.values()))
        full.append({"feature_index":i,"properties":proptext})
        for city,(state,aliases) in CITIES.items():
            if any(re.search(r"\b"+re.escape(norm(a))+r"\b",values) for a in aliases):
                candidates.append({"city":city,"expected_state":state,"feature_index":i,
                                   "properties":proptext,"source_sha256":sha})
    pd.DataFrame(full).to_csv(work/"boundary_inventory_all.csv",index=False)
    cols=["city","expected_state","feature_index","properties","source_sha256"]
    c=pd.DataFrame(candidates,columns=cols)
    c.to_csv(work/"boundary_candidates.csv",index=False)
    template=work/"city_boundary_selection.csv"
    if not template.exists():
        pd.DataFrame([{"city":city,"feature_index":"","source_sha256":sha}
                      for city in CITIES]).to_csv(template,index=False)
    print("GeoJSON features:",len(features),"SHA256:",sha)
    print(c.to_string(index=False))
    print("Review candidate identity and state; enter exactly one feature_index for each city in",template)

def load_selected(source, selection):
    from shapely.geometry import shape
    features=read_source(source)
    rows=pd.read_csv(selection,dtype=str,keep_default_na=False)
    require(set(["city","feature_index","source_sha256"])<=set(rows.columns),"Selection columns missing")
    require(len(rows)==16 and set(rows.city)==set(CITIES) and rows.city.is_unique,"Selection must list each of 16 cities exactly once")
    require((rows.source_sha256==digest(source)).all(),"Selection source checksum mismatch")
    require(rows.feature_index.str.fullmatch(r"[0-9]+").all(),"Fill all feature indices explicitly")
    require(rows.feature_index.astype(int).is_unique,"A municipality cannot be used for two cities")
    out={}
    for row in rows.itertuples(index=False):
        i=int(row.feature_index)
        require(0<=i<len(features),f"{row.city}: feature index outside source")
        f=features[i]; g=shape(f["geometry"])
        require(g.geom_type in ("Polygon","MultiPolygon") and not g.is_empty and g.is_valid,
                f"{row.city}: invalid/nonpolygon geometry; inspect source, do not auto-repair")
        minx,miny,maxx,maxy=g.bounds
        require(66<=minx<maxx<=100 and 6<=miny<maxy<=39, f"{row.city}: geometry outside expected India coordinate bounds")
        out[row.city]=(i,f,g)
    return out

def edges(v, spacing):
    v=np.asarray(v,dtype=float)
    require(v.ndim==1 and len(v)>1 and np.allclose(np.diff(v),spacing,rtol=0,atol=1e-5),
            f"Expected ascending regular {spacing} degree coordinates")
    return np.r_[v[0]-(v[1]-v[0])/2,(v[1:]+v[:-1])/2,v[-1]+(v[-1]-v[-2])/2]

def containing(v, e):
    # Half-open cells [lower, upper); final outer edge included.
    j=int(np.searchsorted(e,v,side="right")-1)
    if j==len(e)-1 and v==e[-1]: j-=1
    require(0<=j<len(e)-1,"IPED point outside IMD grid")
    return j

def sphere_areas(lat_edges,lon_edges):
    return R**2 * np.diff(np.sin(np.deg2rad(lat_edges)))[:,None] * np.diff(np.deg2rad(lon_edges))[None,:]

def footprint(geom, native_lat,native_lon,target_lat,target_lon):
    from shapely.geometry import box
    minx,miny,maxx,maxy=geom.bounds
    nle,noe=edges(native_lat,.1),edges(native_lon,.1)
    le,oe=edges(target_lat,.25),edges(target_lon,.25)
    points=[]
    for i,la in enumerate(native_lat):
        if nle[i+1]<=miny or nle[i]>=maxy: continue
        for j,lo in enumerate(native_lon):
            if noe[j+1]<=minx or noe[j]>=maxx: continue
            if geom.intersection(box(noe[j],nle[i],noe[j+1],nle[i+1])).area>0:
                y,x=containing(la,le),containing(lo,oe)
                points.append((float(la),float(lo),y,x))
    require(points,"No native IPED cell has positive-area intersection with municipality")
    cells=sorted({(p[2],p[3]) for p in points})
    return points,cells

def aggregate(a,b,m,w):
    require(a.shape==b.shape==m.shape and a.shape[1]==len(w),"Aggregation shape mismatch")
    require(np.array_equal(m,np.isfinite(a)&np.isfinite(b)),"Stored mask does not equal finite intersection")
    require(np.all(a[np.isfinite(a)]>=0) and np.all(b[np.isfinite(b)]>=0),"Negative rainfall")
    w=np.asarray(w,dtype=float); require(np.all(w>0),"Invalid weights")
    good=m.all(axis=1)
    x=np.full(len(a),np.nan); y=x.copy()
    x[good]=a[good]@w/w.sum(); y[good]=b[good]@w/w.sum()
    coverage=100*(m@w)/w.sum()
    return x,y,good,coverage

PROXY_RADIUS_KM=50.0
APPROVED_COMBINED_SHA="689bddcbeb47b6200a3b7b8bd9cded317939301a97e922fde8c0a31819555a2b"
EXPECTED_COUNTS={"Mumbai":(12,4),"Kochi":(5,1),"Chennai":(10,3),"Surat":(11,4),
                 "Bhopal":(8,3),"Jabalpur":(9,4),"Ahmedabad":(12,3),"Rajkot":(5,2),
                 "Indore":(8,4),"Raipur":(6,2),"Vadodara":(8,4),"Kanpur":(9,3),
                 "Nagpur":(6,4),"Nashik":(8,2),"Guwahati":(8,6),"Agra":(7,2)}

def distance_km(lat0,lon0,lat1,lon1):
    a,b,c,d=np.deg2rad([lat0,lon0,lat1,lon1])
    h=np.sin((c-a)/2)**2+np.cos(a)*np.cos(c)*np.sin((d-b)/2)**2
    return float(2*R*np.arcsin(np.sqrt(np.clip(h,0,1))))

def nearby_candidates(lat,lon,lat0,lon0):
    out=[]
    for y,la in enumerate(lat):
        for x,lo in enumerate(lon):
            # Cheap conservative latitude filter; distance evaluated exactly below.
            if abs(float(la)-lat0)>PROXY_RADIUS_KM/100: continue
            d=distance_km(lat0,lon0,float(la),float(lo))
            if d<=PROXY_RADIUS_KM:
                out.append((d,y,x))
    return sorted(out,key=lambda q:(q[0],q[1],q[2]))

def support_status(city, retained, full):
    if not retained: return "unavailable_no_complete_common_cell"
    return "full_mapped_footprint" if retained==full else "reduced_mapped_footprint"

def ranks(dates, x):
    return pd.Series(np.arange(1,len(x)+1), index=pd.DataFrame({"date":dates,"rain":x})
                     .sort_values(["rain","date"],ascending=[False,True],kind="mergesort").date)

def extreme_tables(city, dates, a,b):
    require(len(dates)>=20,f"{city}: fewer than 20 paired days")
    r1,r2=ranks(dates,a),ranks(dates,b)
    p,q=set(r1.index[:20]),set(r2.index[:20])
    lookup=pd.DataFrame({"date":dates,"iped_mm":a,"imd_mm":b}).set_index("date")
    rows=[]
    for date in sorted(p|q):
        x,y=lookup.loc[date,["iped_mm","imd_mm"]]
        rows.append(dict(city=city,date=date,iped_mm=x,imd_mm=y,imd_minus_iped_mm=y-x,
                         iped_rank=int(r1[date]),imd_rank=int(r2[date]),
                         imd_minus_iped_rank=int(r2[date]-r1[date]),
                         iped_top20=date in p,imd_top20=date in q,overlap=date in p&q))
    df=pd.DataFrame(rows)
    both=df[df.overlap]
    s={"city":city,"paired_days":len(dates),"overlap_count":len(p&q),"overlap_percent":100*len(p&q)/20,
       "union_count":len(p|q),"matched_mean_iped_mm":both.iped_mm.mean(),
       "matched_mean_imd_mm":both.imd_mm.mean(),"matched_mean_difference_mm":both.imd_minus_iped_mm.mean()}
    for name,r,values in (("iped",r1,a),("imd",r2,b)):
        cut=float(lookup.loc[r.index[19],name+"_mm"])
        s[name+"_rank20_mm"]=cut
        s[name+"_rank20_tie_count"]=int((values==cut).sum())
        s[name+"_tie_crosses_boundary"]=len(values)>20 and cut==float(lookup.loc[r.index[20],name+"_mm"])
    return df,s

def self_test():
    require(len(DATES)==3287,"Calendar length")
    for months,n in SEASONS.values(): require(DATES.month.isin(months).sum()==n,"Season length")
    e=edges([0.,.25,.5],.25)
    require(containing(.125,e)==1 and containing(e[-1],e)==2,"Half-open mapping")
    a=np.array([[1.,3.],[0.,0.],[2.,np.nan]])
    b=np.array([[2.,6.],[0.,0.],[5.,9.]])
    x,y,m,c=aggregate(a,b,np.isfinite(a)&np.isfinite(b),[1.,3.])
    require(np.allclose(x[:2],[2.5,0]) and np.allclose(y[:2],[5,0]) and np.isnan(x[2]) and np.isnan(y[2]),"Area mean and missing")
    require(m.tolist()==[True,True,False] and np.allclose(c,[100,100,25]),"Coverage diagnostics")
    dates=pd.date_range("2020-01-01",periods=25)
    a=np.ones(25); b=np.arange(25,dtype=float)
    df,s=extreme_tables("synthetic",dates,a,b)
    require(s["overlap_count"]==15 and s["iped_tie_crosses_boundary"] and not s["imd_tie_crosses_boundary"],"Tie and overlap")
    require(df.iped_top20.sum()==20 and df.imd_top20.sum()==20 and len(df)==25,"Ranking union")
    require(distance_km(10,76,10,76)==0,"Distance identity")
    candidates=nearby_candidates(np.array([10.,10.25,10.5]),np.array([76.,76.25]),10.,76.)
    require(candidates[0]==(0.,0,0) and all(q[0]<=PROXY_RADIUS_KM for q in candidates),"Proxy radius and sort")
    require(support_status("Kochi",[],[(0,0)])=="unavailable_no_complete_common_cell","Unavailable status")
    print("Synthetic calendar, mapping edge, area-weighted aggregation, missingness, ranking, tie and proxy selection tests: PASS")

def geometry_test():
    from shapely.geometry import Polygon
    geom=Polygon([(0,0),(.21,0),(.21,.21),(0,.21)])
    pts,cells=footprint(geom,np.array([0.,.1,.2]),np.array([0.,.1,.2]),
                         np.array([0.,.25,.5]),np.array([0.,.25,.5]))
    require(len(pts)==9 and len(cells)==4,"Polygon selection or deduplication failed")
    print("Synthetic polygon mapping: PASS")

def write_figures(cities, points, cells, retained, lat,lon, stats,summary,out, *, plot_footprints=True):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
    def save(fig,name):
        fig.savefig(out/(name+".png"),dpi=250,bbox_inches="tight")
        plt.close(fig)
    if plot_footprints:
        fig,axes=plt.subplots(4,4,figsize=(14,14),constrained_layout=True)
        for ax,city in zip(axes.flat,CITIES):
            g=cities[city][2]
            for poly in (list(g.geoms) if g.geom_type=="MultiPolygon" else [g]):
                xx,yy=poly.exterior.xy; ax.plot(xx,yy,color="#172554",lw=1.2)
                for ring in poly.interiors:
                    xx,yy=ring.xy; ax.plot(xx,yy,color="#172554",lw=.7)
            le,oe=edges(lat,.25),edges(lon,.25)
            for y,x in cells[city]:
                used=(y,x) in retained[city]
                ax.add_patch(Rectangle((oe[x],le[y]),oe[x+1]-oe[x],le[y+1]-le[y],
                                       facecolor="#56a3a6" if used else "#fca5a5",alpha=.32,
                                       edgecolor="#0e7490" if used else "#b91c1c",hatch=None if used else "//"))
            pp=np.array(points[city]); ax.scatter(pp[:,1],pp[:,0],s=9,c="#1d4ed8",zorder=4)
            ax.autoscale(); ax.set_aspect("equal"); ax.set_title(city); ax.tick_params(labelsize=7)
        fig.suptitle("Municipal boundaries and mapped IMD cells\nTeal: retained complete cells · Red hatched: excluded cells · Blue: overlapping IPED cell centres",fontsize=13)
        save(fig,"city_spatial_footprints")
    def panel(keys,titles,units,name,ref=None):
        fig,axs=plt.subplots(len(keys),3,figsize=(14,3.5*len(keys)),squeeze=False,constrained_layout=True)
        for j,(key,title,unit) in enumerate(zip(keys,titles,units)):
            for k,season in enumerate(SEASONS):
                ax=axs[j,k]; s=stats[stats.season==season].set_index("city").reindex(CITIES)
                vals=s[key].to_numpy(float); ax.barh(list(CITIES),vals,color="#147d92")
                ax.set_ylim(len(CITIES)-.5,-.5); ax.set_title(f"{season} · {title}"); ax.set_xlabel("IMD minus IPED (percentage points)" if unit=="percentage points" else unit)  # M12 visual review: explicit common city row limits
                allvals=stats[key].to_numpy(float); finite=allvals[np.isfinite(allvals)]
                if unit in ("r","rho"): ax.set_xlim(-1,1)
                elif unit=="fraction": ax.set_xlim(0,1)
                elif unit=="percentage points":
                    mx=max(1.,float(np.abs(finite).max()) if len(finite) else 1.); ax.set_xlim(-mx*1.05,mx*1.05)
                elif unit=="ratio": ax.set_xlim(0,max(1.1,float(finite.max())*1.05 if len(finite) else 1.1))
                for n,v in enumerate(vals):
                    if not np.isfinite(v): ax.text(.98,n,"N/A",transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=7,color="#64748b")
                if ref is not None: ax.axvline(ref,color="#334155",lw=.8,ls="--")
                if k: ax.tick_params(labelleft=False)
        save(fig,name)
    panel(["mean_ratio"],["IMD / IPED"],["ratio"],"seasonal_rainfall_ratio",1)
    panel(["pearson","spearman"],["Pearson","Spearman"],["r","rho"],"seasonal_correlations")
    panel(["freq_diff_2p5","freq_diff_10","freq_diff_25","freq_diff_65"],
          ["≥2.5 mm","≥10 mm","≥25 mm","≥65 mm"],["percentage points"]*4,"event_frequency_differences",0)
    def paired(keys,titles,name,unit):
        fig,axs=plt.subplots(len(keys),3,figsize=(14,4.2*len(keys)),squeeze=False,constrained_layout=True)
        for j,((ka,kb),title) in enumerate(zip(keys,titles)):
            for k,season in enumerate(SEASONS):
                ax=axs[j,k]; s=stats[stats.season==season].set_index("city").reindex(CITIES); y=np.arange(16)
                ax.barh(y-.17,s[ka],height=.32,color="#2563eb",label="IPED")
                ax.barh(y+.17,s[kb],height=.32,color="#e07a26",label="IMD")
                ax.set_yticks(y,list(CITIES)); ax.set_ylim(len(CITIES)-.5,-.5); ax.set_xlabel(unit); ax.set_title(f"{season} · {title}")
                allvals=stats[[ka,kb]].to_numpy(float); finite=allvals[np.isfinite(allvals)]
                ax.set_xlim(0,max(1.,float(finite.max())*1.05 if len(finite) else 1.))
                for n,(va,vb) in enumerate(zip(s[ka],s[kb])):
                    if not np.isfinite(va) or not np.isfinite(vb):
                        label="Both N/A" if not np.isfinite(va) and not np.isfinite(vb) else "IPED N/A" if not np.isfinite(va) else "IMD N/A"
                        offset=0 if label=="Both N/A" else -.17 if label=="IPED N/A" else .17
                        ax.text(.98,n+offset,label,transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=7,color="#64748b",bbox=dict(facecolor="white",edgecolor="none",pad=.5))
                if k: ax.tick_params(labelleft=False)
                if j==k==0: ax.legend()
        save(fig,name)
    paired([("iped_mean","imd_mean")],["Mean daily rainfall"],"seasonal_mean_rainfall","mm/day")
    paired([("iped_p95","imd_p95"),("iped_p99","imd_p99")],["Wet-day P95","Wet-day P99"],"wet_day_percentiles","mm")
    for t in (10,25):
        panel([f"hit_rate_{t}",f"far_{t}",f"f1_{t}"],[f"Hit rate (≥{t} mm)",f"FAR (≥{t} mm)",f"F1 (≥{t} mm)"],["fraction"]*3,f"event_agreement_{t}")
    s=summary.set_index("city").reindex(CITIES)
    fig,ax=plt.subplots(figsize=(9,6),constrained_layout=True)
    ax.barh(list(CITIES),s.overlap_percent,color="#147d92")
    ax.set_xlim(0,100); ax.set_ylim(len(CITIES)-.5,-.5); ax.set_xlabel("Overlap (%) of 20 dates"); ax.set_title("Primary top-20 wettest city-day overlap, 2015–2023")
    for n,v in enumerate(s.overlap_percent):
        if not np.isfinite(v): ax.text(.98,n,"N/A",transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=8)
    save(fig,"top20_date_overlap")
    fig,ax=plt.subplots(figsize=(10,6),constrained_layout=True); y=np.arange(16)
    ax.barh(y-.17,s.matched_mean_iped_mm,height=.32,label="IPED",color="#2563eb")
    ax.barh(y+.17,s.matched_mean_imd_mm,height=.32,label="IMD",color="#e07a26")
    ax.set_yticks(y,list(CITIES)); ax.set_ylim(len(CITIES)-.5,-.5); ax.legend(); ax.set_xlabel("Mean rainfall (mm) on overlapping dates"); ax.set_title("Primary top-20 matched event magnitudes")
    for n,(va,vb) in enumerate(zip(s.matched_mean_iped_mm,s.matched_mean_imd_mm)):
        if not np.isfinite(va) and not np.isfinite(vb): ax.text(.98,n,"N/A",transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=8)
    save(fig,"top20_matched_event_magnitudes")

def run(root,source,selection):
    import xarray as xr
    import analyze_grid_seasonal as m11
    check_git(root); self_test(); geometry_test(); m11.self_test()
    for p in ("results/m12","docs/m12"):
        require(not (root/p).exists(),f"{p} already exists; refusing overwrite")
    before=protected(root)
    # Existing M11 checksum manifest must agree with the M9/M10 files.
    manifest=json.loads((root/"docs/m11/protected_input_sha256.json").read_text(encoding="utf-8-sig"))
    require(isinstance(manifest,dict) and len(manifest)==23 and all(isinstance(v,str) for v in manifest.values()),
            "Unexpected M11 checksum manifest format; inspect before proceeding")
    require(all(before.get(k.replace("\\","/"))==v for k,v in manifest.items()),"M11 protected input checksum mismatch")
    selected=load_selected(source,selection)
    require(all(isinstance(f.get("properties",{}).get("m12_boundary_provenance"),dict) for _,f,_ in selected.values()),"Expected approved mixed-source boundary provenance for all 16 cities")
    source_sha=digest(source); selection_sha=digest(selection)
    require(source_sha==APPROVED_COMBINED_SHA,"Combined boundary bytes differ from verified preparation output")
    data=root/"data/m9/common_grid"
    with xr.open_dataset(root/"data/m9/processed/iped_mean_2015.nc") as ds:
        native_lat=np.sort(ds.lat.values.astype(float)); native_lon=np.sort(ds.lon.values.astype(float))
        edges(native_lat,.1); edges(native_lon,.1)
    with xr.open_dataset(data/"rainfall_common_2015.nc") as ds:
        lat=ds.lat.values.astype(float); lon=ds.lon.values.astype(float)
    require((len(lat),len(lon))==(121,117),"Unexpected M9 grid shape")
    le,oe=edges(lat,.25),edges(lon,.25); area=sphere_areas(le,oe)
    points={}; cells={}; point_rows=[]; cell_rows=[]; footprint_rows=[]
    for city in CITIES:
        i,f,g=selected[city]
        try: pp,cc=footprint(g,native_lat,native_lon,lat,lon)
        except ValueError as exc: raise ValueError(f"{city}: {exc}") from exc
        require((len(pp),len(cc))==EXPECTED_COUNTS[city],f"{city}: mapped footprint differs from approved diagnostic")
        points[city]=pp; cells[city]=cc
        for nla,nlo,y,x in pp:
            point_rows.append(dict(city=city,native_lat=nla,native_lon=nlo,target_lat_index=y,target_lon_index=x,
                                   target_lat=lat[y],target_lon=lon[x]))
        for y,x in cc:
            cell_rows.append(dict(city=city,target_lat_index=y,target_lon_index=x,target_lat=lat[y],target_lon=lon[x],
                                  lat_min=le[y],lat_max=le[y+1],lon_min=oe[x],lon_max=oe[x+1],
                                  spherical_area_km2=area[y,x],source_point_count=sum(p[2:]==(y,x) for p in pp)))
        minx,miny,maxx,maxy=g.bounds
        footprint_rows.append(dict(city=city,expected_state=CITIES[city][0],source_feature_index=i,
                                   properties=json.dumps(f.get("properties",{}),ensure_ascii=False),
                                   native_points=len(pp),target_cells=len(cc),footprint_area_km2=sum(area[y,x] for y,x in cc),
                                   boundary_lon_min=minx,boundary_lon_max=maxx,boundary_lat_min=miny,boundary_lat_max=maxy,
                                   target_lon_min=min(oe[x] for y,x in cc),target_lon_max=max(oe[x+1] for y,x in cc),
                                   target_lat_min=min(le[y] for y,x in cc),target_lat_max=max(le[y+1] for y,x in cc)))
    centroid=selected["Kochi"][2].centroid
    proxy_candidates=nearby_candidates(lat,lon,float(centroid.y),float(centroid.x))
    union=sorted(set().union(*map(set,cells.values()),{(y,x) for _,y,x in proxy_candidates}))
    idx={p:i for i,p in enumerate(union)}
    yi=xr.DataArray([p[0] for p in union],dims="cell"); xi=xr.DataArray([p[1] for p in union],dims="cell")
    arrays=[]; masks=[]; dates=[]; fractions=[]
    for year in range(2015,2024):
        with xr.open_dataset(data/f"rainfall_common_{year}.nc") as ds:
            require(np.array_equal(ds.lat.values,lat) and np.array_equal(ds.lon.values,lon),f"{year} target grid changed")
            dt=pd.DatetimeIndex(ds.time.values)
            require(dt.equals(pd.date_range(f"{year}-01-01",f"{year}-12-31")),f"{year}: calendar mismatch")
            def pick(k): return ds[k].isel(lat=yi,lon=xi).transpose("time","cell").values
            a=pick("iped_rainfall").astype(float); b=pick("imd_rainfall").astype(float)
            raw=pick("common_valid")
            require(np.isin(raw[np.isfinite(raw)],[0,1]).all(),"Nonbinary common mask")
            mask=raw==1
            require(np.array_equal(mask,np.isfinite(a)&np.isfinite(b)),"M9 paired mask mismatch")
            frac=pick("valid_weight_fraction").astype(float)
            arrays.append((a,b)); masks.append(mask); dates.extend(dt); fractions.append(frac)
        print("Read",year,flush=True)
    dates=pd.DatetimeIndex(dates); require(dates.equals(DATES),"Combined calendar mismatch")
    a=np.concatenate([p[0] for p in arrays]); b=np.concatenate([p[1] for p in arrays])
    m=np.concatenate(masks); frac=np.concatenate(fractions)
    complete=m.all(axis=0)
    retained={city:[p for p in cc if complete[idx[p]]] for city,cc in cells.items()}
    require([city for city in CITIES if not retained[city]]==["Kochi"],"Availability differs from approved diagnostic; inspect before proceeding")
    expected_reduced={"Mumbai":2,"Chennai":1,"Surat":3,"Kochi":0}
    for city in CITIES:
        require(len(retained[city])==expected_reduced.get(city,len(cells[city])),f"{city}: retained support differs from diagnostic")
    for row in cell_rows:
        city=row["city"]; p=(row["target_lat_index"],row["target_lon_index"])
        row["included_in_primary"]=p in retained[city]
        row["paired_days"]=int(m[:,idx[p]].sum())
        row["iped_valid_days"]=int(np.isfinite(a[:,idx[p]]).sum())
        row["imd_valid_days"]=int(np.isfinite(b[:,idx[p]]).sum())
    for row in point_rows:
        p=(row["target_lat_index"],row["target_lon_index"])
        row["target_included_in_primary"]=p in retained[row["city"]]
        row["native_selection"]="positive_area_cell_intersection"
    for row in footprint_rows:
        city=row["city"]; full=cells[city]; used=retained[city]
        row.update(retained_target_cells=len(used),retained_area_km2=sum(area[p] for p in used),
                   retained_area_pct=100*sum(area[p] for p in used)/sum(area[p] for p in full),
                   primary_status=support_status(city,used,full),
                   native_selection="positive_area_cell_intersection")
    footprints_by_city={row["city"]:row for row in footprint_rows}
    percity=[]; seasonrows=[]; extremeframes=[]; extremesummary=[]; cover=[]; cellcover=[]
    for city in CITIES:
        full=cells[city]; cc=retained[city]; ii=[idx[p] for p in cc]
        allidx=[idx[p] for p in full]; allw=np.array([area[p] for p in full])
        full_cov=100*(m[:,allidx]@allw)/allw.sum()
        support=footprints_by_city[city]; status=support["primary_status"]
        if cc:
            x,y,good,cov=aggregate(a[:,ii],b[:,ii],m[:,ii],[area[p] for p in cc])
            f=frac[:,ii]; fmin=np.min(np.where(np.isfinite(f),f,np.inf),axis=1)
            fmin[~np.isfinite(fmin)]=np.nan
            require(good.all(),f"{city}: complete-period support changed")
        else:
            x=np.full(len(dates),np.nan); y=x.copy(); good=np.zeros(len(dates),dtype=bool)
            cov=np.full(len(dates),np.nan); fmin=cov.copy()
        frame=pd.DataFrame(dict(city=city,date=dates,iped_mm=x,imd_mm=y,paired_valid=good,
                                paired_cells_on_mapped_footprint=m[:,allidx].sum(axis=1),
                                mapped_cells=len(full),retained_cells=len(cc),
                                retained_area_pct=support["retained_area_pct"],
                                paired_area_pct_of_mapped=full_cov,
                                paired_area_pct_of_retained=cov,
                                primary_status=status,min_source_valid_weight_fraction=fmin))
        percity.append(frame)
        for season,(months,n) in SEASONS.items():
            sm=dates.month.isin(months); dm=sm&good; count=int(dm.sum())
            eligible=bool(cc) and 10*count>=9*n
            for pos,(gy,gx) in enumerate(full):
                valid_days=int(m[sm,allidx[pos]].sum())
                cellcover.append(dict(city=city,season=season,target_lat_index=gy,target_lon_index=gx,
                                      included_in_primary=(gy,gx) in cc,
                                      calendar_days=n,paired_days=valid_days,coverage_pct=100*valid_days/n))
            row=dict(city=city,season=season,calendar_days=n,paired_days=count,
                     missing_days=n-count,coverage_pct=100*count/n,eligible=eligible,
                     primary_status=status,mapped_cells=len(full),retained_cells=len(cc),
                     retained_area_pct=support["retained_area_pct"],
                     iped_wet_days=int((x[dm]>=2.5).sum()) if eligible else np.nan,
                     imd_wet_days=int((y[dm]>=2.5).sum()) if eligible else np.nan)
            cover.append({**row,"min_daily_paired_area_pct_of_mapped":float(full_cov[sm].min()),
                          "mean_daily_paired_area_pct_of_mapped":float(full_cov[sm].mean()),
                          "min_daily_paired_area_pct_of_retained":float(cov[sm].min()) if cc else np.nan})
            row.update(m11.cell_stats(x[dm],y[dm]) if eligible else {k:np.nan for k in m11.FIELDS})
            seasonrows.append(row)
        if cc:
            df,e=extreme_tables(city,dates[good],x[good],y[good])
            df["primary_status"]=status; e["primary_status"]=status
            extremeframes.append(df); extremesummary.append(e)
        else:
            extremesummary.append(dict(city=city,paired_days=0,primary_status=status))
    coverage=pd.DataFrame(cover)
    stats=pd.DataFrame(seasonrows); daily=pd.concat(percity,ignore_index=True)
    ex=pd.concat(extremeframes,ignore_index=True); summary=pd.DataFrame(extremesummary)
    require(len(stats)==48 and len(daily)==52592 and len(summary)==16,"Expected row counts failed")
    require(daily.groupby("city").date.nunique().eq(3287).all(),"Missing or duplicate city dates")
    require(int(stats.eligible.sum())==45 and (~stats.loc[stats.city=="Kochi","eligible"]).all(),"Expected 45 supported primary rows")
    require(stats.loc[stats.city=="Kochi",m11.FIELDS].isna().all().all(),"Unsupported Kochi stats must be NaN")
    require(daily.loc[daily.city=="Kochi",["iped_mm","imd_mm"]].isna().all().all(),"Unsupported daily values must be NaN")
    require(ex.city.nunique()==15 and len(ex[ex.iped_top20])==300 and len(ex[ex.imd_top20])==300 and
            ex.groupby("city").iped_top20.sum().eq(20).all() and ex.groupby("city").imd_top20.sum().eq(20).all(),"Primary top 20 lists invalid")
    for t in (10,25):
        ok=stats[stats.eligible]
        require(((ok[f"tp_{t}"]+ok[f"fp_{t}"]+ok[f"fn_{t}"]+ok[f"tn_{t}"])==ok.paired_days).all(),"Contingency identities")
    # Secondary Kochi proxy only: closest complete target-centre to municipal polygon centroid.
    # Never added to primary footprints/series/statistics, even if available.
    acceptable=[(d,y,x) for d,y,x in proxy_candidates if complete[idx[(y,x)]]]
    proxy_meta=dict(city="Kochi",scope="secondary_nearby_grid_cell_proxy_not_municipal",
                    rule="nearest complete-period M9 target-cell centre by spherical distance to municipality polygon centroid; tie by latitude then longitude index",
                    centroid_lat=float(centroid.y),centroid_lon=float(centroid.x),
                    max_distance_km=PROXY_RADIUS_KM,candidate_count=len(proxy_candidates),
                    complete_candidate_count=len(acceptable),primary_status="unavailable_no_complete_common_cell")
    proxy_daily=proxy_stats=proxy_events=proxy_summary=None
    if acceptable:
        d,y,x=acceptable[0]; z=idx[(y,x)]
        require((y,x) not in retained["Kochi"],"Proxy accidentally part of primary retained support")
        px,py=a[:,z],b[:,z]
        require(np.isfinite(px).all() and np.isfinite(py).all(),"Proxy complete support mismatch")
        proxy_meta.update(status="available",target_lat=float(lat[y]),target_lon=float(lon[x]),
                          target_lat_index=y,target_lon_index=x,distance_km=d,
                          cell_area_km2=float(area[y,x]),original_mapped_cell=(y,x) in cells["Kochi"])
        proxy_daily=pd.DataFrame(dict(city="Kochi",scope=proxy_meta["scope"],date=dates,iped_mm=px,imd_mm=py,paired_valid=True))
        rs=[]
        for season,(months,n) in SEASONS.items():
            sm=dates.month.isin(months); xx,yy=px[sm],py[sm]
            r=dict(city="Kochi",scope=proxy_meta["scope"],season=season,calendar_days=n,paired_days=n,coverage_pct=100.,
                   iped_wet_days=int((xx>=2.5).sum()),imd_wet_days=int((yy>=2.5).sum()))
            r.update(m11.cell_stats(xx,yy)); rs.append(r)
        proxy_stats=pd.DataFrame(rs)
        proxy_events,pe=extreme_tables("Kochi",dates,px,py)
        proxy_events["scope"]=proxy_meta["scope"]; pe["scope"]=proxy_meta["scope"]
        proxy_summary=pd.DataFrame([pe])
        require(len(proxy_daily)==3287 and len(proxy_stats)==3 and proxy_events.iped_top20.sum()==20 and proxy_events.imd_top20.sum()==20,"Proxy output counts")
    else:
        proxy_meta.update(status="unavailable_no_complete_cell_within_radius")
    print(pd.DataFrame(footprint_rows)[["city","target_cells","retained_target_cells","retained_area_pct","primary_status"]].to_string(index=False))
    print("Kochi secondary proxy:",json.dumps(proxy_meta,ensure_ascii=False),flush=True)
    # Stage official outputs, only publish on successful validation.
    with tempfile.TemporaryDirectory(prefix="m12-stage-",dir=root) as tmp:
        tmp=Path(tmp); res=tmp/"results"; docs=tmp/"docs"
        for d in ("city_footprints","daily_series","tables","extremes","figures","kochi_proxy"):(res/d).mkdir(parents=True)
        docs.mkdir()
        pd.DataFrame(point_rows).to_csv(res/"city_footprints/native_iped_points.csv",index=False)
        pd.DataFrame(cell_rows).to_csv(res/"city_footprints/target_cells.csv",index=False)
        pd.DataFrame(footprint_rows).to_csv(res/"city_footprints/city_footprints.csv",index=False)
        outfeatures=[]
        for city,(i,f,g) in selected.items():
            outfeatures.append({"type":"Feature","properties":{"city":city,"source_feature_index":i,"source_properties":f.get("properties",{})},"geometry":f["geometry"]})
        (res/"city_footprints/selected_boundaries.geojson").write_text(json.dumps({"type":"FeatureCollection","features":outfeatures},ensure_ascii=False),encoding="utf-8")
        shutil.copyfile(selection,res/"city_footprints/city_boundary_selection.csv")
        daily.to_csv(res/"daily_series/city_daily_rainfall.csv",index=False)
        coverage.to_csv(res/"tables/city_coverage.csv",index=False)
        pd.DataFrame(cellcover).to_csv(res/"tables/city_cell_coverage.csv",index=False)
        stats.to_csv(res/"tables/city_seasonal_statistics.csv",index=False)
        ex.to_csv(res/"extremes/top20_event_union.csv",index=False)
        ex[ex.iped_top20].sort_values(["city","iped_rank"]).to_csv(res/"extremes/iped_top20.csv",index=False)
        ex[ex.imd_top20].sort_values(["city","imd_rank"]).to_csv(res/"extremes/imd_top20.csv",index=False)
        summary.to_csv(res/"extremes/top20_overlap_summary.csv",index=False)
        write_figures(selected,points,cells,retained,lat,lon,stats,summary,res/"figures")
        (res/"kochi_proxy/proxy_metadata.json").write_text(json.dumps(proxy_meta,indent=2),encoding="utf-8")
        if proxy_daily is not None:
            proxy_daily.to_csv(res/"kochi_proxy/daily_series.csv",index=False)
            proxy_stats.to_csv(res/"kochi_proxy/seasonal_statistics.csv",index=False)
            proxy_events.to_csv(res/"kochi_proxy/top20_event_union.csv",index=False)
            proxy_events[proxy_events.iped_top20].sort_values("iped_rank").to_csv(res/"kochi_proxy/iped_top20.csv",index=False)
            proxy_events[proxy_events.imd_top20].sort_values("imd_rank").to_csv(res/"kochi_proxy/imd_top20.csv",index=False)
            proxy_summary.to_csv(res/"kochi_proxy/top20_overlap_summary.csv",index=False)
        jj=stats[stats.season=="JJAS"].copy()
        jj["relative_25mm_frequency_change_pct"]=100*(jj.imd_freq_25-jj.iped_freq_25)/jj.iped_freq_25.replace(0,np.nan)
        jj[["city","primary_status","retained_area_pct","pearson","mean_ratio","iped_freq_25","imd_freq_25","relative_25mm_frequency_change_pct"]].to_csv(res/"tables/jjas_preliminary_comparison.csv",index=False)
        benchmarks={"city_equal_weight_mean_pearson":float(jj.pearson.mean()),
                    "city_equal_weight_mean_ratio":float(jj.mean_ratio.mean()),
                    "city_equal_weight_mean_frequency_25_relative_change_pct":float(jj.relative_25mm_frequency_change_pct.mean()),
                    "city_relative_frequency_defined_count":int(jj.relative_25mm_frequency_change_pct.notna().sum()),
                    "preliminary_pearson":0.80,"preliminary_ratio":1.18,"preliminary_relative_frequency_25_change_pct":50,
                    "primary_supported_city_count":int(jj.eligible.sum()),"primary_unavailable_city":"Kochi",
                    "caution":"Equal-city means over supported primary cities with finite statistics, including three reduced footprints; Kochi proxy excluded. Preliminary city footprints and aggregation method are unknown; these are not a strict replication or grid-level summaries."}
        (res/"tables/jjas_preliminary_comparison.json").write_text(json.dumps(benchmarks,indent=2,allow_nan=False),encoding="utf-8") if all(np.isfinite(v) for v in benchmarks.values() if isinstance(v,float)) else (res/"tables/jjas_preliminary_comparison.json").write_text(json.dumps({k:(None if isinstance(v,float) and not np.isfinite(v) else v) for k,v in benchmarks.items()},indent=2),encoding="utf-8")
        provenance={"source":"approved mixed-source municipality geometry collection",
                    "source_sha256":source_sha,"selection_sha256":selection_sha,
                    "city_sources":{city:f["properties"]["m12_boundary_provenance"] for city,(_,f,_) in selected.items()},
                    "boundary_reference_year":"varies by city; see city_sources","kochi_secondary_proxy":proxy_meta,
                    "m11_commit":BASE,
                    "python":sys.version,"numpy":np.__version__,"pandas":pd.__version__,"xarray":xr.__version__}
        (docs/"boundary_provenance.json").write_text(json.dumps(provenance,indent=2),encoding="utf-8")
        (docs/"methodology.md").write_text("""# M12 approved methodology

The original city IPED points were not located. Fixed municipal boundaries are approved replacements, not reproductions of the preliminary footprints. Fourteen cities use SBM ULB polygons (boundary reference year unverified): thirteen unchanged and Jabalpur with approved make_valid topology repair (area and extent checks passed). Kochi uses the exact union of 74 OpenCity municipal wards (2024); Guwahati uses a sequential exact union of 60 OpenCity municipal wards (2022), with ward feature 22 first and membership equivalence on native IPED centres verified. Ward layers are distributed by Bharatlas. Source metadata, original checksums, boundary editions and construction are recorded per city in boundary_provenance.json. Fixed geometry is used for every 2015–2023 date; boundary editions differ and historical equivalence is not established. Guwahati source license labels conflict; verify before redistribution of derived geometry. Select each native 0.1-degree WGS84 grid cell having positive-area intersection with the municipality, using midpoint-inferred cell edges. Map the selected native-cell centre to its containing 0.25-degree target cell, using half-open intervals and the outer edge inclusive. Remove duplicates. The approval covers all 16 cities consistently. The mapped footprint consists of entire unique target cells; retain only target cells paired-valid on all 3,287 calendar dates in M9. Spherical area weights use radius 6371 km over retained cells, not clipped municipal area. Report retained area as percentage of mapped full-cell area. Mumbai, Chennai and Surat have reduced fixed spatial support; results are conditional on that support, not total municipal rainfall. Kochi has no complete common-grid cell in its mapped footprint; its 3 seasonal rows and 3,287 daily records are explicitly unavailable/NaN, not zero rainfall. Its primary top-20 ranks are undefined. A separate secondary Kochi proxy is the nearest complete-period target-cell centre to the fixed municipal polygon centroid by spherical great-circle distance (maximum 50 km, ties by ascending grid indices). If no complete cell lies within 50 km, no proxy is generated. This nearby-cell proxy is NOT the municipal footprint, and is excluded from primary comparisons, benchmark summaries and figures. No shifting or zero imputation. Seasonal eligibility >=90% of calendar days; M11 cell_stats applied to city aggregate daily series, not spatial averages of grid statistics. IPED is reference; event thresholds, wet sample minima, percentiles, correlations, undefined cases and frequency differences are unchanged from M11. Top 20 independent rankings use the same valid daily dates, rainfall descending and earliest date for exact ties, with tie-boundary diagnostics. Primary ranking period is full 2015–2023. Overlap is intersection size / 20. Benchmark summaries are equal-city arithmetic averages, not comparable as exact replication; preliminary weighting and original footprints are not documented. No independent accuracy or causal claims.

The selected municipal geometry will not necessarily represent the original model footprint or historical boundaries. City footprints can include entire grid cells beyond municipal limits and can overlap geographically. All city results are conditional on these proxy footprints. Physical accumulation-window equivalence is unverified.
""",encoding="utf-8")
        (docs/"city_footprint_validation.md").write_text("# M12 footprint validation\n\n- 16 explicitly selected unique polygon features.\n- Native cells selected by positive-area municipal intersection, their centres mapped to unique target cells.\n- Complete-period paired-valid subset retained; mapped and retained cell counts and spherical areas documented.\n- 45 primary city-season rows meet coverage; Kochi 3 rows explicitly unavailable.\n- Separate Kochi proxy provenance and complete-cell validation retained; no proxy in primary statistics.\n- Coverage diagnostics retained.\n- Source feature identity requires visual/manual review of source selection.\n",encoding="utf-8")
        require(digest(source)==source_sha and digest(selection)==selection_sha,"Boundary inputs changed during analysis")
        require(protected(root)==before,"Protected input/output checksums changed")
        check_git(root)
        (docs/"protected_input_sha256.json").write_text(json.dumps(before,indent=2),encoding="utf-8")
        (docs/"statistical_validation.md").write_text("# M12 batch 2 validation\n\n- Synthetic tests: PASS.\n- Dates, target grid, paired validity, complete-period support, 48 rows (45 eligible), 15 primary ranking pairs, and unavailable Kochi NaNs verified: PASS.\n- Separate Kochi proxy validation conditional on candidate availability; see proxy_metadata.json.\n- M11 protected checksums: 23/23 PASS.\n- Protected M9/M10/M11 files before/after: PASS.\n- Final saved-output verification, scientific interpretation, Git closure and figure review remain M12.6.\n",encoding="utf-8")
        (root/"results").mkdir(exist_ok=True); (root/"docs").mkdir(exist_ok=True)
        shutil.move(str(res),str(root/"results/m12")); shutil.move(str(docs),str(root/"docs/m12"))
    print("M12.2–M12.5 analytical generation complete; final scientific review and Git closure pending.")
    print(stats[["city","season","coverage_pct","mean_ratio","pearson","spearman"]].to_string(index=False))
    print(summary.to_string(index=False))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=Path.cwd())
    ap.add_argument("--source",type=Path,default=Path("data/m12/city_boundaries_combined.geojson"))
    ap.add_argument("--selection",type=Path,default=Path("data/m12/city_boundary_selection_combined.csv"))
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inspect",action="store_true"); mode.add_argument("--run",action="store_true")
    mode.add_argument("--self-test",action="store_true")
    args=ap.parse_args(); root=args.root.resolve()
    source=args.source if args.source.is_absolute() else root/args.source
    selection=args.selection if args.selection.is_absolute() else root/args.selection
    if args.self_test:
        self_test()
        try: geometry_test()
        except ModuleNotFoundError: print("Polygon test not run: install shapely")
    elif args.inspect: inventory(source,root/"data/m12")
    else: run(root,source,selection)

if __name__=="__main__":
    main()
