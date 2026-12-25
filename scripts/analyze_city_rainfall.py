"""M12.2–M12.5: approved municipal-boundary proxy analysis.

Run from rainfall-comparison root. No download or modification of old outputs.
Inspect the source first; explicitly select one municipality per city in CSV.
Then run the full pipeline. No fallback spatial support is applied.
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
    from shapely.geometry import Point
    from shapely.prepared import prep
    pg=prep(geom); minx,miny,maxx,maxy=geom.bounds
    le,oe=edges(target_lat,.25),edges(target_lon,.25)
    points=[]
    for la in native_lat[(native_lat>=miny)&(native_lat<=maxy)]:
        for lo in native_lon[(native_lon>=minx)&(native_lon<=maxx)]:
            if pg.covers(Point(float(lo),float(la))):
                y,x=containing(la,le),containing(lo,oe)
                points.append((float(la),float(lo),y,x))
    require(points,"No native IPED grid centre inside municipality; approval required for alternative")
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
    print("Synthetic calendar, mapping edge, area-weighted aggregation, missingness, ranking and tie tests: PASS")

def geometry_test():
    from shapely.geometry import Polygon
    geom=Polygon([(0,0),(.21,0),(.21,.21),(0,.21)])
    pts,cells=footprint(geom,np.array([0.,.1,.2]),np.array([0.,.1,.2]),
                         np.array([0.,.25,.5]),np.array([0.,.25,.5]))
    require(len(pts)==9 and len(cells)==4,"Polygon selection or deduplication failed")
    print("Synthetic polygon mapping: PASS")

def write_figures(cities, points, cells, lat,lon, stats,summary,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
    def save(fig,name):
        fig.savefig(out/(name+".png"),dpi=250,bbox_inches="tight")
        plt.close(fig)
    fig,axes=plt.subplots(4,4,figsize=(14,14),constrained_layout=True)
    for ax,city in zip(axes.flat,CITIES):
        g=cities[city][2]
        for poly in (list(g.geoms) if g.geom_type=="MultiPolygon" else [g]):
            xx,yy=poly.exterior.xy; ax.plot(xx,yy,color="#172554",lw=1.2)
            for ring in poly.interiors:
                xx,yy=ring.xy; ax.plot(xx,yy,color="#172554",lw=.7)
        le,oe=edges(lat,.25),edges(lon,.25)
        for y,x in cells[city]:
            ax.add_patch(Rectangle((oe[x],le[y]),oe[x+1]-oe[x],le[y+1]-le[y],facecolor="#56a3a6",alpha=.19,edgecolor="#0e7490"))
        pp=np.array(points[city]); ax.scatter(pp[:,1],pp[:,0],s=9,c="#1d4ed8",zorder=4)
        ax.autoscale(); ax.set_aspect("equal"); ax.set_title(city); ax.tick_params(labelsize=7)
    fig.suptitle("Municipality polygon, selected 0.1° centres and unique 0.25° cells",fontsize=14)
    save(fig,"city_spatial_footprints")
    def panel(keys,titles,units,name,ref=None):
        fig,axs=plt.subplots(len(keys),3,figsize=(14,3.5*len(keys)),squeeze=False,constrained_layout=True)
        for j,(key,title,unit) in enumerate(zip(keys,titles,units)):
            for k,season in enumerate(SEASONS):
                ax=axs[j,k]; s=stats[stats.season==season].set_index("city").reindex(CITIES)
                vals=s[key].to_numpy(float); ax.barh(list(CITIES),vals,color="#147d92")
                ax.invert_yaxis(); ax.set_title(f"{season} · {title}"); ax.set_xlabel(unit)
                allvals=stats[key].to_numpy(float); finite=allvals[np.isfinite(allvals)]
                if unit in ("r","rho"): ax.set_xlim(-1,1)
                elif unit=="fraction": ax.set_xlim(0,1)
                elif unit=="percentage points":
                    mx=max(1.,float(np.abs(finite).max()) if len(finite) else 1.); ax.set_xlim(-mx*1.05,mx*1.05)
                elif unit=="ratio": ax.set_xlim(0,max(1.1,float(finite.max())*1.05 if len(finite) else 1.1))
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
                ax.set_yticks(y,list(CITIES)); ax.invert_yaxis(); ax.set_xlabel(unit); ax.set_title(f"{season} · {title}")
                allvals=stats[[ka,kb]].to_numpy(float); finite=allvals[np.isfinite(allvals)]
                ax.set_xlim(0,max(1.,float(finite.max())*1.05 if len(finite) else 1.))
                if k: ax.tick_params(labelleft=False)
                if j==k==0: ax.legend()
        save(fig,name)
    paired([("iped_mean","imd_mean")],["Mean daily rainfall"],"seasonal_mean_rainfall","mm/day")
    paired([("iped_p95","imd_p95"),("iped_p99","imd_p99")],["Wet-day P95","Wet-day P99"],"wet_day_percentiles","mm")
    for t in (10,25):
        panel([f"hit_rate_{t}",f"far_{t}",f"f1_{t}"],["Hit rate","False-alarm ratio","F1"],["fraction"]*3,f"event_agreement_{t}")
    s=summary.set_index("city").reindex(CITIES)
    fig,ax=plt.subplots(figsize=(9,6),constrained_layout=True)
    ax.barh(list(CITIES),s.overlap_percent,color="#147d92")
    ax.set_xlim(0,100); ax.invert_yaxis(); ax.set_xlabel("Overlap (%) of 20 dates"); ax.set_title("Top-20 wettest city-day overlap, 2015–2023")
    save(fig,"top20_date_overlap")
    fig,ax=plt.subplots(figsize=(10,6),constrained_layout=True); y=np.arange(16)
    ax.barh(y-.17,s.matched_mean_iped_mm,height=.32,label="IPED",color="#2563eb")
    ax.barh(y+.17,s.matched_mean_imd_mm,height=.32,label="IMD",color="#e07a26")
    ax.set_yticks(y,list(CITIES)); ax.invert_yaxis(); ax.legend(); ax.set_xlabel("Mean rainfall (mm) on overlapping dates"); ax.set_title("Top-20 matched event magnitudes")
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
    union=sorted(set().union(*map(set,cells.values()))); idx={p:i for i,p in enumerate(union)}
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
    percity=[]; seasonrows=[]; extremeframes=[]; extremesummary=[]; cover=[]; cellcover=[]
    for city in CITIES:
        cc=cells[city]; ii=[idx[p] for p in cc]; w=[area[p] for p in cc]
        x,y,good,cov=aggregate(a[:,ii],b[:,ii],m[:,ii],w)
        f=frac[:,ii]
        fmin=np.min(np.where(np.isfinite(f),f,np.inf),axis=1)
        fmin[~np.isfinite(fmin)]=np.nan
        frame=pd.DataFrame(dict(city=city,date=dates,iped_mm=x,imd_mm=y,paired_valid=good,
                                paired_cells=m[:,ii].sum(axis=1),total_cells=len(ii),paired_area_pct=cov,
                                min_source_valid_weight_fraction=fmin))
        percity.append(frame)
        for season,(months,n) in SEASONS.items():
            sm=dates.month.isin(months); dm=sm&good; count=int(dm.sum())
            eligible=10*count>=9*n
            for pos,(gy,gx) in enumerate(cc):
                valid_days=int(m[sm,ii[pos]].sum())
                cellcover.append(dict(city=city,season=season,target_lat_index=gy,target_lon_index=gx,
                                      calendar_days=n,paired_days=valid_days,coverage_pct=100*valid_days/n))
            row=dict(city=city,season=season,calendar_days=n,paired_days=count,
                     missing_days=n-count,coverage_pct=100*count/n,eligible=eligible,
                     iped_wet_days=int((x[dm]>=2.5).sum()),imd_wet_days=int((y[dm]>=2.5).sum()))
            cover.append({**row,"min_daily_paired_area_pct":float(cov[sm].min()),
                          "mean_daily_paired_area_pct":float(cov[sm].mean())})
            row.update(m11.cell_stats(x[dm],y[dm]) if eligible else {k:np.nan for k in m11.FIELDS})
            seasonrows.append(row)
        if good.sum()>=20:
            df,s=extreme_tables(city,dates[good],x[good],y[good])
            extremeframes.append(df); extremesummary.append(s)
    coverage=pd.DataFrame(cover)
    work=root/"data/m12"; work.mkdir(parents=True,exist_ok=True)
    diagnostic=work/"city_coverage_preflight.csv"
    coverage.to_csv(diagnostic,index=False)
    pd.DataFrame(cellcover).to_csv(work/"city_cell_coverage_preflight.csv",index=False)
    print(coverage[["city","season","paired_days","coverage_pct","eligible"]].to_string(index=False))
    require(coverage.eligible.all(),f"One or more city-seasons fail 90% full-footprint coverage; see {diagnostic}. No fallback or official M12 outputs generated.")
    stats=pd.DataFrame(seasonrows); daily=pd.concat(percity,ignore_index=True)
    ex=pd.concat(extremeframes,ignore_index=True); summary=pd.DataFrame(extremesummary)
    require(len(stats)==48 and len(daily)==52592 and len(summary)==16,"Expected row counts failed")
    require(daily.groupby("city").date.nunique().eq(3287).all(),"Missing or duplicate city dates")
    require(ex.groupby("city").iped_top20.sum().eq(20).all() and ex.groupby("city").imd_top20.sum().eq(20).all(),"Top 20 lists invalid")
    for t in (10,25):
        require(((stats[f"tp_{t}"]+stats[f"fp_{t}"]+stats[f"fn_{t}"]+stats[f"tn_{t}"])==stats.paired_days).all(),"Contingency identities")
    # Stage official outputs, only publish on successful validation.
    with tempfile.TemporaryDirectory(prefix="m12-stage-",dir=root) as tmp:
        tmp=Path(tmp); res=tmp/"results"; docs=tmp/"docs"
        for d in ("city_footprints","daily_series","tables","extremes","figures"):(res/d).mkdir(parents=True)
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
        write_figures(selected,points,cells,lat,lon,stats,summary,res/"figures")
        jj=stats[stats.season=="JJAS"].copy()
        jj["relative_25mm_frequency_change_pct"]=100*(jj.imd_freq_25-jj.iped_freq_25)/jj.iped_freq_25.replace(0,np.nan)
        jj[["city","pearson","mean_ratio","iped_freq_25","imd_freq_25","relative_25mm_frequency_change_pct"]].to_csv(res/"tables/jjas_preliminary_comparison.csv",index=False)
        benchmarks={"city_equal_weight_mean_pearson":float(jj.pearson.mean()),
                    "city_equal_weight_mean_ratio":float(jj.mean_ratio.mean()),
                    "city_equal_weight_mean_frequency_25_relative_change_pct":float(jj.relative_25mm_frequency_change_pct.mean()),
                    "city_relative_frequency_defined_count":int(jj.relative_25mm_frequency_change_pct.notna().sum()),
                    "preliminary_pearson":0.80,"preliminary_ratio":1.18,"preliminary_relative_frequency_25_change_pct":50,
                    "caution":"Preliminary city footprints and aggregation method are unknown; these equal-city summaries are not a strict replication or grid-level summaries."}
        (res/"tables/jjas_preliminary_comparison.json").write_text(json.dumps(benchmarks,indent=2,allow_nan=False),encoding="utf-8") if all(np.isfinite(v) for v in benchmarks.values() if isinstance(v,float)) else (res/"tables/jjas_preliminary_comparison.json").write_text(json.dumps({k:(None if isinstance(v,float) and not np.isfinite(v) else v) for k,v in benchmarks.items()},indent=2),encoding="utf-8")
        provenance={"source":"approved mixed-source municipality geometry collection",
                    "source_sha256":source_sha,"selection_sha256":selection_sha,
                    "city_sources":{city:f["properties"]["m12_boundary_provenance"] for city,(_,f,_) in selected.items()},
                    "boundary_reference_year":"varies by city; see city_sources",
                    "m11_commit":BASE,
                    "python":sys.version,"numpy":np.__version__,"pandas":pd.__version__,"xarray":xr.__version__}
        (docs/"boundary_provenance.json").write_text(json.dumps(provenance,indent=2),encoding="utf-8")
        (docs/"methodology.md").write_text("""# M12 approved methodology

The original city IPED points were not located. Fixed municipal boundaries are approved replacements, not reproductions of the preliminary footprints. Fourteen cities use SBM ULB polygons (boundary reference year unverified): thirteen unchanged and Jabalpur with an approved, validated make_valid topology correction. Kochi uses the exact union of 74 OpenCity municipal wards (2024); Guwahati uses the exact union of 60 OpenCity municipal wards (2022). Ward layers are distributed by Bharatlas. Source metadata, original checksums, boundary editions and construction are recorded per city in boundary_provenance.json. Fixed geometry is used for every 2015–2023 date; boundary editions differ and historical equivalence is not established. Guwahati source license labels conflict; verify before redistribution of derived geometry. WGS84 native 0.1-degree grid centres covered by each polygon (including its boundary, excluding hole interiors) map to containing 0.25-degree cells, using half-open cell intervals and the outer edge inclusive. Duplicate target indices are removed. Entire selected cells are used, not clipped to administrative polygons. Spherical cell area weights use radius 6371 km. A day is valid only if every selected target cell is paired-valid in the M9 common mask; both series are NaN otherwise. No shifting or zero imputation. Seasonal eligibility >=90% of calendar days; M11 cell_stats applied to city aggregate daily series, not spatial averages of grid statistics. IPED is reference; event thresholds, wet sample minima, percentiles, correlations, undefined cases and frequency differences are unchanged from M11. Top 20 independent rankings use the same valid daily dates, rainfall descending and earliest date for exact ties, with tie-boundary diagnostics. Primary ranking period is full 2015–2023. Overlap is intersection size / 20. Benchmark summaries are equal-city arithmetic averages, not comparable as exact replication; preliminary weighting and original footprints are not documented. No independent accuracy or causal claims.

The selected municipal geometry will not necessarily represent the original model footprint or historical boundaries. City footprints can include entire grid cells beyond municipal limits and can overlap geographically. All city results are conditional on these proxy footprints. Physical accumulation-window equivalence is unverified.
""",encoding="utf-8")
        (docs/"city_footprint_validation.md").write_text("# M12 footprint validation\n\n- 16 explicitly selected unique polygon features.\n- Native centres selected by polygon coverage; unique target cells.\n- All 48 city-season combinations meet 90% full-footprint paired daily coverage.\n- Coverage diagnostics retained.\n- Source feature identity requires visual/manual review of source selection.\n",encoding="utf-8")
        require(digest(source)==source_sha and digest(selection)==selection_sha,"Boundary inputs changed during analysis")
        require(protected(root)==before,"Protected input/output checksums changed")
        check_git(root)
        (docs/"protected_input_sha256.json").write_text(json.dumps(before,indent=2),encoding="utf-8")
        (docs/"statistical_validation.md").write_text("# M12 batch 2 validation\n\n- Synthetic tests: PASS.\n- Dates, target grid, paired validity, coverage, expected row counts, contingency identities and ranking counts: PASS.\n- M11 protected checksums: 23/23 PASS.\n- Protected M9/M10/M11 files before/after: PASS.\n- Final saved-output verification, scientific interpretation, Git closure and figure review remain M12.6.\n",encoding="utf-8")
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
