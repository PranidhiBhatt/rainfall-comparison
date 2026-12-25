"""M13 visual and scientific closure after the independently reported audit PASS.
Run once from rainfall-comparison root. Does not commit, push or recalculate data.
"""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import tempfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

ROOT=Path.cwd()
RES=ROOT/"results/m13"
DOC=ROOT/"docs/m13"
BASE="ac6aafffee065a5f741fab8ff7564ea417259d8a"
YEARS=list(range(2015,2024))
SEASONS=["JJAS","OND","annual"]
NAMES=["02_rainfall_ratio.png","05_wet_day_percentiles.png","07_city_ratio_heatmap.png",
       "09_spatial_ratio_variability.png","10_spatial_ratio_drift.png"]
plt.rcParams.update({"font.size":10,"axes.titlesize":11,"figure.dpi":120})

def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()
def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
def read(p): return pd.read_csv(RES/p)
def save(fig,out,name):
    fig.savefig(out/name,dpi=300,bbox_inches="tight"); plt.close(fig)
def append(p,text):
    with p.open("a",encoding="utf-8") as f: f.write("\n\n"+text.strip()+"\n")

def ratio_figure(nat,grid,out):
    fig,axes=plt.subplots(2,3,figsize=(15,8),layout="constrained",sharex=True)
    colors=["#2563eb","#d97706"]
    series=[]
    for s in SEASONS:
        n=nat[nat.season.eq(s)].set_index("year").reindex(YEARS).mean_ratio.to_numpy(float)
        g=grid[(grid.season.eq(s))&(grid.metric.eq("mean_ratio"))&(grid.support.eq("all_nine_and_reference_finite"))].set_index("year").reindex(YEARS).area_weighted_mean.to_numpy(float)
        series.append((n,g))
    fullmax=max(2,float(np.nanmax(np.concatenate([v for z in series for v in z])))*1.5)
    for j,(s,ss) in enumerate(zip(SEASONS,series)):
        for i,a in enumerate(axes[:,j]):
            a.axhline(1,color="#64748b",ls="--",lw=1)
            a.grid(alpha=.22); a.set_xticks(YEARS); a.tick_params(axis="x",rotation=45)
            a.set_xlim(2014.65,2023.35)
            a.set_title(s.upper()+(" | full range (symlog)" if i==0 else " | detail: 0–2"))
            if i==0:
                a.set_yscale("symlog",linthresh=1); a.set_ylim(0,fullmax)
            else: a.set_ylim(0,2.15)
            for z,label,c in zip(ss,["Ratio of national means","Area-weighted local ratios"],colors):
                a.plot(YEARS,z if i==0 else np.where(z<=2,z,np.nan),"o-",ms=3,color=c,label=label)
                for year,v in zip(YEARS,z):
                    if np.isfinite(v) and v>2:
                        if i==0:
                            a.annotate(f"{v:,.2f}",(year,v),xytext=(10,-12),textcoords="offset points",ha="left",va="top",fontsize=8,color=c)
                        else:
                            a.plot(year,2,marker="^",color=c,ms=7)
                            a.annotate(f"{v:,.2f} off scale",(year,2),xytext=(0,-14),textcoords="offset points",ha="center",va="top",fontsize=8,color=c)
            if j==0: a.set_ylabel("IMD / IPED")
            if i==0 and j==0: a.legend(fontsize=8)
    fig.suptitle("Yearly rainfall ratios | full values above, detail below",fontsize=14)
    save(fig,out,NAMES[0])

def percentile_figure(matched,out):
    fig,axes=plt.subplots(2,3,figsize=(15,7.6),layout="constrained",sharex=True,sharey="row")
    for i,q in enumerate((95,99)):
        for j,s in enumerate(SEASONS):
            ax=axes[i,j]
            d=matched[(matched.season.eq(s))&(matched.metric.eq(f"p{q}"))&(matched.support.eq("all_nine_and_reference_matched"))&(matched.year.gt(0))].set_index("year").reindex(YEARS)
            require(len(d)==9 and not d.finite_cells.isna().any(),f"Missing support records: {s} P{q}")
            n=int(d.finite_cells.iloc[0]); require(d.finite_cells.eq(n).all(),"Matched fixed support varies")
            ax.set_title(f"{s.upper()} P{q} | {n:,} matched cells")
            ax.set_xlim(2014.65,2023.35); ax.set_xticks(YEARS); ax.tick_params(axis="x",rotation=45)
            ax.grid(alpha=.22); ax.set_ylabel("mm")
            if n:
                ax.plot(YEARS,d.iped_area_weighted_mean,"o-",ms=3,color="#2563eb",label="IPED")
                ax.plot(YEARS,d.imd_area_weighted_mean,"o-",ms=3,color="#d97706",label="IMD")
                ax.legend(fontsize=8)
            else:
                ax.text(.5,.5,"No fixed matched support",transform=ax.transAxes,ha="center",va="center",fontsize=11)
    fig.suptitle("Wet-day percentiles | fixed matched spatial support across all nine years and full-period reference",fontsize=13)
    save(fig,out,NAMES[1])

def main():
    require(git("rev-parse","HEAD")==BASE,"Expected M12 baseline HEAD")
    require(not git("diff","--name-status","HEAD","--"),"Unexpected tracked changes")
    require(not (DOC/"M13_COMPLETION_REPORT.md").exists(),"M13 already finalized or report exists")
    old=json.loads((DOC/"protected_input_sha256.json").read_text(encoding="utf-8-sig"))
    require(len(old)==246,"Expected 246 protected files")
    for k,h in old.items(): require((ROOT/k).is_file() and digest(ROOT/k)==h,f"Historical input changed: {k}")
    originals=RES/"figures"
    review=RES/"figure_review"
    require(len(list(originals.glob("*.png")))==11,"Expected original 11 figures")
    require(len(list(review.glob("*.png")))==4,"Expected 4 reviewed candidates")
    backup=ROOT.parent/"rainfall-comparison-m13-visual-backup"
    require(not backup.exists(),f"Backup already exists: {backup}")
    # Protect all numerical outputs, including compressed CSVs.
    numerical={p:digest(p) for p in RES.rglob("*") if p.is_file() and p.name.endswith((".csv",".csv.gz"))}
    nat=read("national/yearly_statistics.csv")
    gs=read("tables/grid_area_weighted_summary.csv")
    matched=read("tables/grid_matched_support_summary.csv")
    grid=read("maps/grid_yearly_statistics.csv.gz")
    ref=read("maps/grid_full_period_reference.csv.gz")
    chosen=gs[(gs.season.eq("OND"))&(gs.year.eq(2018))&(gs.metric.eq("mean_ratio"))&(gs.support.eq("all_nine_and_reference_finite"))].iloc[0]
    require(int(chosen.finite_cells)==4334 and np.isclose(chosen.area_weighted_mean,1102.160677489,rtol=1e-9),"2018 audited ratio mismatch")
    cell=grid[(grid.season.eq("OND"))&(grid.year.eq(2018))&(grid.cell_id.eq(1380))].iloc[0]
    require(np.isclose(cell.iped_mean,2.078876526e-08,rtol=1e-8,atol=0) and np.isclose(cell.imd_mean,.0967115111973,rtol=1e-9),"Audited cell mismatch")
    # Independent contribution decomposition from saved values (matching the user-provided audit).
    blocks=[grid[(grid.season.eq("OND"))&(grid.year.eq(y))].sort_values("cell_id") for y in YEARS]
    blocks.append(ref[ref.season.eq("OND")].sort_values("cell_id"))
    fixed=np.isfinite(np.stack([d.mean_ratio.to_numpy(float) for d in blocks])).all(axis=0)
    g=blocks[YEARS.index(2018)].loc[fixed,["cell_id","lat","lon","iped_mean","imd_mean","mean_ratio","cell_area_sr"]].copy()
    g["weighted_contribution"]=g.mean_ratio*g.cell_area_sr/g.cell_area_sr.sum()
    g=g.sort_values("weighted_contribution",ascending=False)
    require(int(g.iloc[0].cell_id)==1380 and np.isclose(g.iloc[0].weighted_contribution,1097.19630004,rtol=1e-9),"Audited contribution mismatch")
    require(np.isclose(g.weighted_contribution.sum(),chosen.area_weighted_mean,rtol=1e-9),"Contribution sum mismatch")
    with tempfile.TemporaryDirectory(prefix="m13-final-",dir=ROOT) as d:
        tmp=Path(d)
        ratio_figure(nat,gs,tmp); percentile_figure(matched,tmp)
        for name in NAMES[2:]: shutil.copy2(review/name,tmp/name)
        for name in NAMES:
            a=mpimg.imread(tmp/name); require(a.ndim==3 and min(a.shape[:2])>500,f"Bad final image {name}")
        # Preserve the original visual files and reviewed candidates outside the repository.
        shutil.copytree(originals,backup/"original_figures")
        shutil.copytree(review,backup/"review_candidates")
        for name in NAMES: shutil.copy2(tmp/name,originals/name)
        require(len(list(originals.glob("*.png")))==11,"Final figure count")
        for name in NAMES: require(digest(tmp/name)==digest(originals/name),f"Figure publication failed: {name}")
    # Move the review directory rather than delete it; preserve every candidate.
    shutil.move(str(review),str(backup/"review_working_directory"))
    require(numerical=={p:digest(p) for p in numerical},"Numerical table bytes changed")
    for k,h in old.items(): require(digest(ROOT/k)==h,f"Protected file changed before documentation: {k}")
    # Diagnostic table is a new, explicitly labeled derivative, not a changed scientific result.
    g.to_csv(RES/"tables/ond_2018_ratio_contributions.csv.gz",index=False,compression="gzip")
    top=float(g.iloc[0].weighted_contribution); total=float(g.weighted_contribution.sum()); share=100*top/total
    top10=float(g.weighted_contribution.head(10).sum())
    diagnosis=f"""## 2018 OND local ratio instability: independently verified

The fixed all-nine-years-and-reference finite ratio support contains 4,334 of the 4,374 geographically complete cells. Forty complete cells lack a finite annual or pooled ratio for this metric; this is metric-specific availability, not altered geographical support. The 2018 area-weighted mean of local ratios is {total:.12f}, while the ratio of national means is 0.578567 (rounded). They are mathematically distinct.

Cell 1380 at 21.00 N, 74.75 E has seasonal daily mean IPED rainfall 2.078876526e-08 mm/day, IMD 0.0967115111973 mm/day, local ratio 4,652,104.63382. Its contribution to the weighted mean is {top:.12f}, or {share:.4f}% of the total. The top ten contributions sum to {top10:.12f}. The independent source recomputation confirms the saved arithmetic. Extremely small positive denominators make the local ratio unstable; no conclusion about whether the underlying rainfall observations are erroneous is warranted. No threshold, clipping, cell removal, imputation or scientific result alteration was introduced. Use the ratio of national means for regional magnitude alongside signed differences, event metrics and local diagnostics. The anomaly strongly affects local ratio variability and OLS slope maps, but is not a regional rainfall multiplier or a climate trend.

Final Figures 02, 07, 09 and 10 retain original values, showing both full-range and focused views where applicable; the maps' 98th percentile limits are display-only. Figure 05 explicitly labels the matched cell counts and fixes empty-panel axes. The original and review figures are preserved in a separate local backup, not committed. Complete numerical results remain unchanged. Independent saved-output numeric validation passed; the prior user-provided visual review checked all eleven figures; the two minor layout adjustments require final visual confirmation by the user.
"""
    findings=DOC/"scientific_findings.md"
    text=findings.read_text(encoding="utf-8-sig").replace("# M13 computed interannual findings (review draft)","# M13 computed interannual findings")
    text=text.replace("Visual and independent saved-output review remain pending M13.6.","Independent saved-output validation passed; see final validation and anomaly diagnosis.")
    findings.write_text(text.rstrip()+"\n\n"+diagnosis,encoding="utf-8")
    (DOC/"M13_FINAL_VALIDATION.md").write_text(f"""# M13 final validation

Based on the user's local independent audit output (validate_m13.py):
- 246/246 historical protected file hashes passed; M11 23/23 and M12 51/51 checked in analytical generation.
- All national, supported primary city and separate proxy yearly/full-period metrics independently reproduced; 27 national, 432 primary city (405 supported), 27 proxy design records.
- 2015–2023 original source national series; all grid-cell yearly means, ratios, totals, threshold counts and frequency differences; sampled grid metrics independently checked in every year/season.
- Fixed ratio aggregation, sampled independent descriptive slope and sample SD, 11 original PNG decoding passed.
- Undefined primary Kochi and yearly OND P99 preserved. No quantile mapping.
- User supplied all eleven images for visual review. Four enhanced plots reviewed; figure 02 annotation and figure 05 blank-panel axis layouts corrected in finalization. The five final replacement PNGs were decoded; final visual confirmation of the two layout fixes is required.
- Original and reviewed figures preserved outside repo; no numerical tables changed. New OND 2018 contribution diagnostic is a derived table.
- Pandas float_precision deprecation warning was non-blocking; no dependency or scientific method changed.

Finalizer reverified all {len(old)} baseline protected files before changing README.md and PROGRESS.md, the only intended tracked documentation changes. Original M8–M12 analytical outputs remain untouched. Raw untracked files not rehashed unless covered by historical manifests.

{diagnosis}
""",encoding="utf-8")
    (DOC/"M13_COMPLETION_REPORT.md").write_text(f"""# M13 Completion Report — Interannual Stability and Drift

## Status
Analytical execution and independent numerical validation complete. Scientific visual review of eleven figures complete, with final minor layout corrections prepared for user confirmation. Git closure: create m13-complete after confirmation. M14 not started.

## Method
2015–2023, 3,287 calendar days, original dates, fixed 4,374 complete common-grid cells, spherical area weights. JJAS, OND, annual. Reused M11 statistics and validated M12 daily rainfall; no additional sources, raw data changes or boundary reconstruction. Separate national aggregate, area-weighted local statistics and equal-city comparisons. Metric-specific finite support clearly labelled. 27 national records; 118,098 grid year-season records; 432 primary city records, 405 supported; 27 separate Kochi proxy records. Primary Kochi unavailable; Mumbai, Chennai and Surat retain reduced footprints. Cumulative rainfall requires complete calendar coverage. Wet-day threshold 2.5 mm, P95 >=20 wet days, P99 >=100, linear interpolation. Event frequencies at 2.5/10/25/65 mm; event agreement at 10/25 mm, IPED reference. OLS descriptive slopes require all nine defined years; no formal significance testing.

## National results on fixed domain
| Season | Full-period IMD/IPED | Yearly min | Yearly max | OLS slope/year |
|---|---:|---:|---:|---:|
| JJAS | 1.073199 | 1.001266 | 1.197257 | +0.016096 |
| OND | 0.703403 | 0.570951 | 0.919167 | -0.015205 |
| Annual | 0.908739 | 0.826841 | 0.958181 | -0.006497 |

JJAS IMD wetter in all nine years; OND and annual IMD drier in all nine years. Bias magnitude varies: annual 2023 deficit approximately 17.32%. Grid area-weighted ratios using fixed metric-defined supports (full-period): JJAS 1.086781, OND 0.635667, annual 0.920907. Equal-city full-period ratios: 1.133872, 0.695552, 1.009579 respectively. These aggregations differ; M11 used 4,413 seasonal eligible cells and cannot be directly equated with M13.

Plots show fewer IMD wet-day events, generally higher intense-event occurrence and higher matched P95; higher event thresholds exhibit lower agreement. OND yearly P99 is always undefined by the 100-day minimum; JJAS P99 has no all-nine-years fixed matched grid support. Spatial ratio variation is not uniform.

{diagnosis}

## Validation and limitations
See M13_FINAL_VALIDATION.md and statistical_validation.md. User's independent saved-output audit passed. Descriptive nine-year slopes do not establish trend significance, climate change, station-network changes or causality. Rainfall climatology changes across years; accumulation-window equivalence and independent accuracy remain unverified. City footprint caveats from M12 remain. Raw data and geometry redistribution restrictions unchanged.

## M14 implications
Use the pre-established 2015–2020 calibration and 2021–2023 evaluation periods. No tuning, split selection, quantile mapping or held-out model evaluation performed in M13. Temporal and geographical variability motivates independent evaluation but does not guarantee successful correction.

## Deliverables
scripts/analyze_interannual.py, scripts/validate_m13.py, scripts/m13_review_figures.py, scripts/finalize_m13.py; results/m13 national/grid/city/secondary proxy statistics, stability outputs, 11 scientific figures and the OND ratio contribution diagnostic; docs/m13 methodology, protected hashes, findings, statistical validation, final validation and completion report.
""",encoding="utf-8")
    append(ROOT/"README.md", """## Research checkpoint: Milestone 13 scientific completion

- Master Project Plan v2.0; 2015–2023 fixed complete-period common support: 4,374 cells.
- National 27, grid 118,098, primary city 432 (405 supported), separate proxy 27 year-season records.
- Independent saved-output audit passed; 246 historical files preserved before authorized README/PROGRESS updates.
- OND 2018 extreme local ratio traced to an almost-zero IPED denominator; no observations removed or modified.
- Eleven scientific figures; see docs/m13/M13_COMPLETION_REPORT.md and M13_FINAL_VALIDATION.md.
- Milestones: 13/15 (86.67%) upon final visual confirmation and Git closure at m13-complete.
- Next: M14 — Quantile Mapping and Independent Test-Period Evaluation; not started.
""")
    append(ROOT/"PROGRESS.md","""## Milestone 13 — Interannual Stability and Drift Analysis

- M13.1 preparation and methodology approved.
- M13.2–M13.5 analytical generation complete; yearly national, grid and city statistics, descriptive stability and drift and eleven figures.
- M13.6 independent saved-output audit passed; OND 2018 denominator anomaly documented, final figure layout corrections prepared.
- Completion report: docs/m13/M13_COMPLETION_REPORT.md.
- Target closure: m13-complete after final visual confirmation and commit.
- Completed milestones upon closure: 13/15 (86.67%).
- Next: M14 — Quantile Mapping and Independent Test-Period Evaluation. M14 has not been started.
""")
    for k,h in old.items():
        if k not in ("README.md","PROGRESS.md"):
            require(digest(ROOT/k)==h,f"Unexpected historical change: {k}")
    require(numerical=={p:digest(p) for p in numerical},"Existing numerical tables changed")
    logfiles=sorted(originals.glob("*.png"))
    for p in logfiles: require(mpimg.imread(p).ndim==3,f"Invalid final PNG {p}")
    print(f"M13 FINALIZATION PREPARED: {len(logfiles)} PNGs; historical analytical files and existing numerical tables unchanged.")
    print(f"Visual backup: {backup}")
    print("Confirm final figure 02 and 05 readability, then commit/tag/push. Do not start M14.")
if __name__=="__main__": main()
