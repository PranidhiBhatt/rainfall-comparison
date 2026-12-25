"""M13 figure-only review candidates. No numeric data or original figures changed.
Run from rainfall-comparison repository root after M13 analytical generation.
"""
from pathlib import Path
import hashlib
import tempfile
import shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, SymLogNorm

ROOT=Path.cwd()
RES=ROOT/"results/m13"
YEARS=list(range(2015,2024))
SEASONS=["JJAS","OND","annual"]
CITIES=["Mumbai","Kochi","Chennai","Surat","Bhopal","Jabalpur","Ahmedabad","Rajkot","Indore","Raipur","Vadodara","Kanpur","Nagpur","Nashik","Guwahati","Agra"]
plt.rcParams.update({"font.size":10,"axes.titlesize":11,"figure.dpi":120})

def require(ok,msg):
    if not ok: raise ValueError(msg)
def hashfile(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def read(p): return pd.read_csv(p,float_precision="round_trip")
def save(fig,out,name):
    fig.savefig(out/name,dpi=300,bbox_inches="tight"); plt.close(fig)

def ratio_figure(nat,grid,out):
    fig,ax=plt.subplots(2,3,figsize=(15,8),layout="constrained",sharex=True)
    palette=["#2563eb","#d97706"]
    series=[]
    for s in SEASONS:
        n=nat[nat.season.eq(s)].set_index("year").reindex(YEARS).mean_ratio.to_numpy(float)
        g=grid[(grid.season.eq(s))&(grid.metric.eq("mean_ratio"))&(grid.support.eq("all_nine_and_reference_finite"))].set_index("year").reindex(YEARS).area_weighted_mean.to_numpy(float)
        series.append((n,g))
    vals=np.concatenate([z for ss in series for z in ss]); finite=vals[np.isfinite(vals)]
    require(len(finite)>0 and np.min(finite)>=0,"No valid nonnegative ratios")
    fullmax=max(2,float(np.max(finite))*1.15)
    zoom=2.0 # Display-only window, not a data exclusion or scientific threshold.
    for j,(s,ss) in enumerate(zip(SEASONS,series)):
        for i,a in enumerate(ax[:,j]):
            a.axhline(1,color="#64748b",ls="--",lw=1)
            a.grid(alpha=.22); a.set_xticks(YEARS); a.tick_params(axis="x",rotation=45)
            a.set_title(s.upper()+(" | full range (symlog)" if i==0 else " | detail: 0–2"))
            if i==0:
                a.set_yscale("symlog",linthresh=1); a.set_ylim(0,fullmax)
            else: a.set_ylim(0,zoom+.12)
            for z,label,c in zip(ss,["Ratio of national means","Area-weighted local ratios"],palette):
                if i==0:
                    a.plot(YEARS,z,"o-",ms=3,color=c,label=label)
                    for year,v in zip(YEARS,z):
                        if np.isfinite(v) and v>zoom:
                            a.annotate(f"{v:.3g}",(year,v),xytext=(0,5),textcoords="offset points",ha="center",fontsize=8,color=c)
                else:
                    a.plot(YEARS,np.where(z<=zoom,z,np.nan),"o-",ms=3,color=c)
                    for year,v in zip(YEARS,z):
                        if np.isfinite(v) and v>zoom:
                            a.plot(year,zoom,marker="^",color=c,ms=7)
                            a.annotate(f"{v:.3g} off scale",(year,zoom),xytext=(0,-13),textcoords="offset points",ha="center",fontsize=8,color=c)
            if j==0: a.set_ylabel("IMD / IPED")
            if i==0 and j==0: a.legend(fontsize=8,loc="best")
    fig.suptitle("Yearly rainfall ratios | full values above, detail below",fontsize=14)
    save(fig,out,"02_rainfall_ratio.png")

def city_figure(city,out):
    fig,axes=plt.subplots(1,3,figsize=(16,7),layout="constrained")
    v=city.mean_ratio.to_numpy(float)
    lim=max(1,float(np.max(np.abs(v[np.isfinite(v)]-1))))
    norm=SymLogNorm(linthresh=.2,linscale=1,vmin=-lim,vmax=lim,base=10)
    cmap=plt.get_cmap("RdBu_r").copy(); cmap.set_bad("#d1d5db")
    for s,ax in zip(SEASONS,axes):
        z=city[city.season.eq(s)].pivot(index="city",columns="year",values="mean_ratio").reindex(index=CITIES,columns=YEARS).to_numpy(float)
        im=ax.imshow(np.ma.masked_invalid(z-1),norm=norm,cmap=cmap,aspect="auto",interpolation="nearest")
        ax.set_title(s.upper()); ax.set_xticks(range(9),YEARS,rotation=45); ax.set_yticks(range(16),CITIES)
        for i,j in zip(*np.where(np.isfinite(z)&((z>=2)|(z<=.25)))):
            ax.text(j,i,f"{z[i,j]:.2g}",ha="center",va="center",fontsize=7,color="white" if z[i,j]>=2 or z[i,j]<=.1 else "#172554")
    cb=fig.colorbar(im,ax=axes,shrink=.85,label="IMD / IPED ratio (nonlinear colour scale)")
    ticks=[0,.25,.5,.8,1,1.2,1.5,2,3,5,8,10,20,50,100]
    ticks=[t for t in ticks if t<=1+lim]
    cb.set_ticks([t-1 for t in ticks]); cb.set_ticklabels([str(t) for t in ticks])
    fig.suptitle("Primary city rainfall ratios | white = 1; gray = undefined | selected extremes labelled",fontsize=13)
    save(fig,out,"07_city_ratio_heatmap.png")

def map_figure(stab,field,out,name,divergent):
    data=stab[(stab.metric.eq("mean_ratio"))&(stab.n_years.eq(9))].copy()
    # Use full source coordinates from all metric records, not only defined ratio records.
    lat=np.sort(stab.lat.unique()); lon=np.sort(stab.lon.unique())
    values=data[field].to_numpy(float); finite=values[np.isfinite(values)]
    require(len(finite)>0,"No finite map values")
    require(divergent or np.min(finite)>=0,"Negative variability")
    absolute=np.abs(finite)
    maxval=max(float(absolute.max()),1e-12)
    # Focused color limits only: underlying values are not clipped or modified.
    focus=max(float(np.percentile(absolute,98)),1e-12)
    nonzero=absolute[absolute>0]
    lin=max(float(np.percentile(nonzero,50)) if len(nonzero) else 1e-12,1e-12)
    fullnorm=SymLogNorm(linthresh=lin,base=10,vmin=-maxval if divergent else 0,vmax=maxval)
    detailnorm=Normalize(vmin=-focus if divergent else 0,vmax=focus,clip=False)
    cmap=plt.get_cmap("RdBu_r" if divergent else "viridis").copy()
    cmap.set_bad("#e5e7eb"); cmap.set_over("#9123a3" if not divergent else "#641414")
    if divergent: cmap.set_under("#062d59")
    fig,axes=plt.subplots(2,3,figsize=(15,10),layout="constrained")
    for j,s in enumerate(SEASONS):
        g=data[data.season.eq(s)]
        z=g.pivot(index="lat",columns="lon",values=field).reindex(index=lat,columns=lon).to_numpy(float)
        for i,norm in enumerate([fullnorm,detailnorm]):
            ax=axes[i,j]
            im=ax.pcolormesh(lon,lat,np.ma.masked_invalid(z),shading="nearest",norm=norm,cmap=cmap)
            ax.set_title(s.upper()+(" | full range" if i==0 else " | focused colour scale"))
            ax.set_xlabel("Longitude (°E)"); ax.set_ylabel("Latitude (°N)")
            ax.set_aspect(1/np.cos(np.deg2rad(np.mean(lat))))
            if j==2:
                label="Ratio/year" if divergent else "Ratio SD"
                fig.colorbar(im,ax=axes[i,:],shrink=.85,label=label,extend="neither" if i==0 else ("both" if divergent else "max"))
    title="Descriptive local rainfall-ratio slopes" if divergent else "Interannual variability of local rainfall ratios"
    fig.suptitle(f"{title} | nine defined years; gray = unavailable/outside domain\n"
                 f"Full nonlinear color scale: max |value| {maxval:.4g}; focused display: 98th percentile |value| {focus:.4g} (over-range colors, no data changed)",fontsize=12)
    save(fig,out,name)

def main():
    paths=[RES/"national/yearly_statistics.csv",RES/"tables/grid_area_weighted_summary.csv",RES/"city_statistics/city_yearly_statistics.csv",RES/"stability/grid_cell_stability.csv.gz"]
    originals=sorted((RES/"figures").glob("*.png"))
    require(len(originals)==11,"Expected 11 original figures")
    before={p:hashfile(p) for p in paths+originals}
    target=RES/"figure_review"
    require(not target.exists(),"Review directory already exists; refusing overwrite")
    with tempfile.TemporaryDirectory(prefix="m13-review-",dir=ROOT) as d:
        tmp=Path(d)
        ratio_figure(read(paths[0]),read(paths[1]),tmp)
        city_figure(read(paths[2]),tmp)
        stab=read(paths[3])
        map_figure(stab,"sample_sd",tmp,"09_spatial_ratio_variability.png",False)
        map_figure(stab,"ols_slope_per_year",tmp,"10_spatial_ratio_drift.png",True)
        require(before=={p:hashfile(p) for p in paths+originals},"Original files changed")
        require(len(list(tmp.glob("*.png")))==4,"Candidate count mismatch")
        shutil.copytree(tmp,target)
    print("FOUR REVIEW FIGURES GENERATED; original tables and 11 original figures unchanged: PASS")
    print(target)
if __name__=="__main__": main()
