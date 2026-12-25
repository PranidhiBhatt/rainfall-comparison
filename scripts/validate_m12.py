"""M12.6 saved-output scientific verification and completion report.
Run from project root after analyze_city_rainfall_final.py --run.
No prior result or raw input is modified; only new M12 reports are created.
"""
from pathlib import Path
import json
import math
import numpy as np
import pandas as pd
import xarray as xr
from PIL import Image
import analyze_city_rainfall_final as m
import analyze_grid_seasonal as m11

def req(ok,msg):
    if not ok: raise ValueError(msg)

def close(a,b,msg):
    req(np.allclose(np.asarray(a,dtype=float),np.asarray(b,dtype=float),
                    rtol=1e-9,atol=1e-8,equal_nan=True),msg)

def boolean(series):
    return series.astype(str).str.lower().eq("true").to_numpy()

def check_stats(actual,daily,city,scope):
    for season,(months,n) in m.SEASONS.items():
        row=actual.loc[actual.season==season]
        req(len(row)==1,f"{city} {scope} {season}: duplicate/missing stats")
        r=row.iloc[0]
        sm=daily.date.dt.month.isin(months)
        req(int(sm.sum())==n,"Season calendar mismatch")
        match=sm&daily.paired_valid
        x=daily.loc[match,"iped_mm"].to_numpy(); y=daily.loc[match,"imd_mm"].to_numpy()
        req(int(r.calendar_days)==n and int(r.paired_days)==len(x),f"{city}: sample counts")
        close(r.coverage_pct,100*len(x)/n,f"{city}: coverage")
        if not len(x):
            req(r[m11.FIELDS].isna().all(),f"{city}: unsupported metric nonmissing")
            continue
        expected=m11.cell_stats(x,y)
        for k,v in expected.items(): close(r[k],v,f"{city}/{season}/{k} differs")
        for name,z in (("iped",x),("imd",y)):
            req(int(r[name+"_wet_days"])==int(np.sum(z>=2.5)),f"{city}: wet counts")
        if "eligible" in r: req(str(r.eligible).lower()=="true",f"{city}: eligible flag")
        close(r.mean_ratio,np.mean(y)/np.mean(x) if np.mean(x) else np.nan,"Ratio definition")
        if np.ptp(x)>0 and np.ptp(y)>0:
            close(r.pearson,np.corrcoef(x,y)[0,1],"Independent Pearson")
        for t in (10,25):
            a=x>=t;b=y>=t
            tp,fp,fn,tn=map(int,[(a&b).sum(),(~a&b).sum(),(a&~b).sum(),(~a&~b).sum()])
            req((tp,fp,fn,tn)==tuple(int(r[f"{k}_{t}"]) for k in ("tp","fp","fn","tn")),"Independent contingency counts")

def check_rank(daily,union,ip,im,summary,city):
    valid=daily[daily.paired_valid].copy()
    req(len(valid)==3287,f"{city}: ranking calendar")
    actual=union.sort_values("date").reset_index(drop=True)
    req(actual.date.is_unique,"Duplicate union date")
    x=valid.sort_values(["iped_mm","date"],ascending=[False,True],kind="stable").reset_index(drop=True)
    y=valid.sort_values(["imd_mm","date"],ascending=[False,True],kind="stable").reset_index(drop=True)
    p=set(x.date.iloc[:20]); q=set(y.date.iloc[:20])
    req(set(actual.date)==p|q and set(ip.date)==p and set(im.date)==q,"Top-20 calendar mismatch")
    req(len(ip)==len(im)==20 and ip.iped_rank.tolist()==list(range(1,21)) and im.imd_rank.tolist()==list(range(1,21)),"Top-20 rank order")
    ranksx=dict(zip(x.date,range(1,len(x)+1))); ranksy=dict(zip(y.date,range(1,len(y)+1)))
    lookup=valid.set_index("date")
    for r in actual.itertuples(index=False):
        z=lookup.loc[r.date]
        close([r.iped_mm,r.imd_mm,r.imd_minus_iped_mm],[z.iped_mm,z.imd_mm,z.imd_mm-z.iped_mm],"Event amounts")
        req(r.iped_rank==ranksx[r.date] and r.imd_rank==ranksy[r.date],"Full ranks")
        req(r.imd_minus_iped_rank==r.imd_rank-r.iped_rank,"Rank difference")
        req(bool(r.iped_top20)==(r.date in p) and bool(r.imd_top20)==(r.date in q) and bool(r.overlap)==(r.date in p&q),"Rank flags")
    req(int(summary.overlap_count)==len(p&q) and int(summary.union_count)==len(p|q),"Overlap counts")
    close(summary.overlap_percent,100*len(p&q)/20,"Overlap percentage")
    both=lookup.loc[list(p&q)]
    close([summary.matched_mean_iped_mm,summary.matched_mean_imd_mm,summary.matched_mean_difference_mm],
          [both.iped_mm.mean(),both.imd_mm.mean(),(both.imd_mm-both.iped_mm).mean()],"Matched event magnitude")
    for name,z in (("iped",x),("imd",y)):
        cutoff=z[name+"_mm"].iloc[19]
        close(summary[name+"_rank20_mm"],cutoff,"Rank-20 cutoff")
        req(int(summary[name+"_rank20_tie_count"])==int((z[name+"_mm"]==cutoff).sum()),"Rank-20 exact ties")
        req(str(summary[name+"_tie_crosses_boundary"]).lower()==str(bool(z[name+"_mm"].iloc[20]==cutoff)).lower(),"Boundary tie")

def read(path):
    return pd.read_csv(path)

def daily_read(path):
    df=pd.read_csv(path,parse_dates=["date"])
    df["paired_valid"]=boolean(df.paired_valid)
    return df

def events_read(path):
    df=pd.read_csv(path,parse_dates=["date"])
    for col in ("iped_top20","imd_top20","overlap"):
        df[col]=boolean(df[col])
    return df

def main():
    root=Path.cwd(); res=root/"results/m12"; docs=root/"docs/m12"
    m.check_git(root)
    before=m.protected(root)
    saved=json.loads((docs/"protected_input_sha256.json").read_text(encoding="utf-8"))
    req(before==saved,"Protected M9/M10/M11 checksum mismatch")
    old=json.loads((root/"docs/m11/protected_input_sha256.json").read_text(encoding="utf-8"))
    req(len(old)==23 and all(before.get(k.replace("\\","/"))==v for k,v in old.items()),"23 M11 protected hashes differ")
    source=root/"data/m12/city_boundaries_combined.geojson"; sel=root/"data/m12/city_boundary_selection_combined.csv"
    provenance=json.loads((docs/"boundary_provenance.json").read_text(encoding="utf-8"))
    req(m.digest(source)==provenance["source_sha256"] and m.digest(sel)==provenance["selection_sha256"],"Boundary input hashes differ")
    selected=m.load_selected(source,sel)
    daily=daily_read(res/"daily_series/city_daily_rainfall.csv")
    stats=read(res/"tables/city_seasonal_statistics.csv")
    coverage=read(res/"tables/city_coverage.csv")
    cells=read(res/"city_footprints/target_cells.csv")
    points=read(res/"city_footprints/native_iped_points.csv")
    footprints=read(res/"city_footprints/city_footprints.csv")
    ec=events_read(res/"extremes/top20_event_union.csv")
    ip=events_read(res/"extremes/iped_top20.csv")
    im=events_read(res/"extremes/imd_top20.csv")
    summary=read(res/"extremes/top20_overlap_summary.csv")
    proxy=json.loads((res/"kochi_proxy/proxy_metadata.json").read_text(encoding="utf-8"))
    req(proxy==provenance["kochi_secondary_proxy"],"Proxy provenance differs")
    req(len(daily)==52592 and len(stats)==48 and len(coverage)==48 and len(footprints)==16 and len(summary)==16,"Output row counts")
    req(int(boolean(stats.eligible).sum())==45 and len(ip)==len(im)==300,"Primary count mismatch")
    req(not stats.duplicated(["city","season"]).any() and not daily.duplicated(["city","date"]).any(),"Duplicate rows")
    req(set(stats.city)==set(m.CITIES) and set(daily.city)==set(m.CITIES),"City set mismatch")
    req(set(ec.city)==set(m.CITIES)-{"Kochi"} and set(ip.city)==set(im.city)==set(ec.city),"Kochi proxy contamination")
    req(not cells.duplicated(["city","target_lat_index","target_lon_index"]).any(),"Duplicate target mapping")
    data=root/"data/m9/common_grid"
    with xr.open_dataset(root/"data/m9/processed/iped_mean_2015.nc") as ds:
        nla=np.sort(ds.lat.values.astype(float)); nlo=np.sort(ds.lon.values.astype(float))
    with xr.open_dataset(data/"rainfall_common_2015.nc") as ds:
        lat=ds.lat.values.astype(float);lon=ds.lon.values.astype(float)
    le,oe=m.edges(lat,.25),m.edges(lon,.25); areas=m.sphere_areas(le,oe)
    mapped={}; kept={}
    for city in m.CITIES:
        pp,cc=m.footprint(selected[city][2],nla,nlo,lat,lon)
        sf=cells[cells.city==city]
        got=list(zip(sf.target_lat_index.astype(int),sf.target_lon_index.astype(int)))
        req(sorted(got)==cc,f"{city}: target cells differ")
        sr=points[points.city==city]
        ready=sorted(zip(sr.native_lat,sr.native_lon,sr.target_lat_index,sr.target_lon_index))
        close(ready,sorted(pp),f"{city}: native cell mapping differs")
        mapped[city]=cc
        kept[city]=[(int(r.target_lat_index),int(r.target_lon_index)) for r in sf[boolean(sf.included_in_primary)].itertuples(index=False)]
        f=footprints[footprints.city==city].iloc[0]
        full=sum(areas[p] for p in cc); retained=sum(areas[p] for p in kept[city])
        close([f.footprint_area_km2,f.retained_area_km2,f.retained_area_pct],[full,retained,100*retained/full],f"{city}: retained area")
    centroid=selected["Kochi"][2].centroid
    candidates=m.nearby_candidates(lat,lon,centroid.y,centroid.x)
    union=sorted(set().union(*map(set,mapped.values()),{(y,x) for _,y,x in candidates}))
    idx={p:i for i,p in enumerate(union)}
    yi=xr.DataArray([p[0] for p in union],dims="cell"); xi=xr.DataArray([p[1] for p in union],dims="cell")
    aa=[];bb=[];mm=[];dates=[]
    for year in range(2015,2024):
        with xr.open_dataset(data/f"rainfall_common_{year}.nc") as ds:
            req(np.array_equal(ds.lat.values,lat) and np.array_equal(ds.lon.values,lon),"Source grid mismatch")
            dates.extend(pd.DatetimeIndex(ds.time.values))
            def pick(k): return ds[k].isel(lat=yi,lon=xi).transpose("time","cell").values
            a=pick("iped_rainfall").astype(float); b=pick("imd_rainfall").astype(float); v=pick("common_valid")==1
            req(np.array_equal(v,np.isfinite(a)&np.isfinite(b)),"Source paired mask mismatch")
            aa.append(a);bb.append(b);mm.append(v)
        print("Rechecked source year",year,flush=True)
    dates=pd.DatetimeIndex(dates); req(dates.equals(m.DATES),"Source calendar mismatch")
    a=np.concatenate(aa);b=np.concatenate(bb);v=np.concatenate(mm);complete=v.all(axis=0)
    for city in m.CITIES:
        require_kept=[p for p in mapped[city] if complete[idx[p]]]
        req(kept[city]==require_kept,f"{city}: retained complete cell mismatch")
        df=daily[daily.city==city].sort_values("date").reset_index(drop=True)
        req(pd.DatetimeIndex(df.date).equals(dates),"Daily calendar mismatch")
        if kept[city]:
            ii=[idx[p] for p in kept[city]]; w=np.array([areas[p] for p in kept[city]])
            req(df.paired_valid.all(),"Supported daily series not complete")
            close(df.iped_mm,a[:,ii]@w/w.sum(),f"{city}: IPED daily aggregate")
            close(df.imd_mm,b[:,ii]@w/w.sum(),f"{city}: IMD daily aggregate")
            check_rank(df,ec[ec.city==city],ip[ip.city==city],im[im.city==city],
                       summary[summary.city==city].iloc[0],city)
        else:
            req(city=="Kochi" and not df.paired_valid.any() and df[["iped_mm","imd_mm"]].isna().all().all(),"Unavailable primary series must remain NaN")
            req(summary.loc[summary.city==city,"overlap_percent"].isna().all(),"Unavailable overlap must be NaN")
        check_stats(stats[stats.city==city],df,city,"primary")
    accepted=[(d,y,x) for d,y,x in candidates if complete[idx[(y,x)]]]
    req(len(candidates)==proxy["candidate_count"] and len(accepted)==proxy["complete_candidate_count"],"Proxy candidate count")
    req(proxy["status"]=="available" and len(accepted)>0,"Expected available proxy")
    distance,y,x=accepted[0]; j=idx[(y,x)]
    req((y,x)==(proxy["target_lat_index"],proxy["target_lon_index"]),"Proxy nearest-cell check")
    close([distance,lat[y],lon[x],areas[y,x]],[proxy["distance_km"],proxy["target_lat"],proxy["target_lon"],proxy["cell_area_km2"]],"Proxy metadata")
    p=res/"kochi_proxy"
    pdaily=daily_read(p/"daily_series.csv"); ps=read(p/"seasonal_statistics.csv")
    pe=events_read(p/"top20_event_union.csv"); pi=events_read(p/"iped_top20.csv"); pm=events_read(p/"imd_top20.csv")
    psummary=read(p/"top20_overlap_summary.csv").iloc[0]
    req(pd.DatetimeIndex(pdaily.date).equals(dates) and pdaily.paired_valid.all(),"Proxy calendar")
    close(pdaily.iped_mm,a[:,j],"Proxy IPED");close(pdaily.imd_mm,b[:,j],"Proxy IMD")
    check_stats(ps,pdaily,"Kochi","secondary proxy")
    check_rank(pdaily,pe,pi,pm,psummary,"Kochi proxy")
    jj=stats[(stats.season=="JJAS")&boolean(stats.eligible)]
    rel=100*(jj.imd_freq_25-jj.iped_freq_25)/jj.iped_freq_25.replace(0,np.nan)
    bench=json.loads((res/"tables/jjas_preliminary_comparison.json").read_text(encoding="utf-8"))
    close([jj.pearson.mean(),jj.mean_ratio.mean(),rel.mean()],
          [bench["city_equal_weight_mean_pearson"],bench["city_equal_weight_mean_ratio"],bench["city_equal_weight_mean_frequency_25_relative_change_pct"]],"Benchmark calculations")
    req(bench["primary_supported_city_count"]==15,"Benchmark support")
    figures=sorted((res/"figures").glob("*.png"))
    req(len(figures)==10,"Expected ten figures")
    for f in figures:
        with Image.open(f) as img:
            req(img.width>0 and img.height>0,"Invalid image dimensions");img.verify()
    req(m.digest(source)==provenance["source_sha256"] and m.digest(sel)==provenance["selection_sha256"],"Boundary inputs changed during verification")
    req(m.protected(root)==before,"Protected files changed during verification")
    m.check_git(root)
    lines=["# M12 Completion Report","","## Status",
           "M12 city-level analytical generation and saved-output numerical verification COMPLETE.",
           "Visual review and Git checkpoint pending.","",
           "## Scope and methodology","",
           "- 2015–2023 inclusive, 3,287 dates, no date shift; M9/M10/M11 unchanged.",
           "- 16 municipal boundary proxies: 13 unchanged SBM, Jabalpur validated make_valid repair, 74 Kochi and 60 Guwahati wards dissolved using documented exact union procedures.",
           "- Positive-area native IPED-cell municipal intersection; selected native centres mapped to unique IMD cells; fixed complete-period paired support; spherical area weights.",
           "- 12 primary cities retain all mapped target cells; Mumbai, Chennai and Surat retain reduced area. Kochi primary footprint unavailable.",
           "- 48 primary city-season rows; 45 supported, three Kochi rows NaN. 52,592 daily records include 3,287 unavailable Kochi rows; 49,305 primary paired city-days.",
           "- Secondary Kochi proxy strictly separate; not included in equal-city summaries.","",
           "## Spatial support","","| City | Mapped cells | Retained cells | Retained area (%) | Primary status |",
           "|---|---:|---:|---:|---|"]
    for r in footprints.itertuples(index=False):
        lines.append(f"| {r.city} | {r.target_cells} | {r.retained_target_cells} | {r.retained_area_pct:.4f} | {r.primary_status} |")
    lines+=["","Retention refers to spherical area of mapped full target cells, not fraction of the municipal polygon.","",
            "## Equal-city seasonal summary (15 supported cities)","","| Season | IMD/IPED mean ratio | Mean Pearson | Mean Spearman | IMD wetter cities |",
            "|---|---:|---:|---:|---:|"]
    for season in m.SEASONS:
        t=stats[(stats.season==season)&boolean(stats.eligible)]
        lines.append(f"| {season} | {t.mean_ratio.mean():.6f} | {t.pearson.mean():.6f} | {t.spearman.mean():.6f} | {(t.mean_ratio>1).sum()} / {len(t)} |")
    lines+=["","## JJAS comparison with preliminary 16-city evaluation","",
            f"- Equal-city Pearson: {jj.pearson.mean():.6f} versus preliminary 0.80.",
            f"- Equal-city mean ratio: {jj.mean_ratio.mean():.6f} versus preliminary 1.18.",
            f"- Equal-city mean relative frequency change at >=25 mm: {rel.mean():.6f}% on {rel.notna().sum()} defined cities versus preliminary ~50%.",
            "- Relative frequency change is distinct from percentage-point frequency difference. The preliminary footprints, weighting and denominator convention are undocumented; no strict replication is claimed.",
            "- M11 area-weighted grid metrics are not equal-city aggregate statistics; JJAS IMD wetter and OND IPED wetter are broad tendencies, not universal city results.","",
            "## Top-20 daily extremes, full 2015–2023","",
            f"- Primary 15-city mean overlap: {summary.overlap_percent.mean():.2f}% ({summary.overlap_count.mean():.2f}/20 dates).",
            f"- IMD matched-event mean exceeds IPED in {(summary.matched_mean_difference_mm>0).sum()} supported cities.",
            "| City | Shared dates | Overlap (%) | Matched mean IPED (mm) | Matched mean IMD (mm) | IMD minus IPED (mm) |",
            "|---|---:|---:|---:|---:|---:|"]
    for r in summary.itertuples(index=False):
        if pd.isna(r.overlap_count): lines.append(f"| {r.city} | N/A | N/A | N/A | N/A | N/A |")
        else: lines.append(f"| {r.city} | {int(r.overlap_count)} | {r.overlap_percent:.1f} | {r.matched_mean_iped_mm:.3f} | {r.matched_mean_imd_mm:.3f} | {r.matched_mean_difference_mm:.3f} |")
    lines+=["","## Separate Kochi exploratory proxy","",
            f"- Grid centre {proxy['target_lat']:.2f} N, {proxy['target_lon']:.2f} E; {proxy['distance_km']:.3f} km from municipal centroid; nearest of {proxy['complete_candidate_count']} complete candidates within {proxy['max_distance_km']:.0f} km.",
            f"- Full-record proxy overlap: {int(psummary.overlap_count)}/20 ({psummary.overlap_percent:.1f}%).",
            "| Season | IMD/IPED ratio | Pearson | Spearman |","|---|---:|---:|---:|"]
    for r in ps.itertuples(index=False):
        lines.append(f"| {r.season} | {r.mean_ratio:.6f} | {r.pearson:.6f} | {r.spearman:.6f} |")
    lines+=["","This cell is outside Kochi's mapped municipal footprint and is not a substitute for city-level evidence.","",
            "## Validation","",
            f"- Protected M9/M10/M11 file checksums reverified: {len(before)} files; original M11 protected 23/23 pass.",
            "- Recomputed source daily series, footprints, paired masks, fixed support, saved metrics, contingency identities, top-20 dates and ranks, proxy nearest-cell selection and benchmark calculations: PASS.",
            "- Ten published PNG files decoded successfully; visual inspection pending.",
            "- No missing observation was imputed as zero.","",
            "## Limitations","",
            "- Boundary editions vary; original preliminary footprints unavailable. Positive-area native cell intersection and full target-cell mapping can extend beyond municipalities.",
            "- Reduced support is not full municipality coverage. No primary Kochi metrics can be estimated from the M9 common-grid inputs.",
            "- Proxy is exploratory, not comparable to original municipality results. Physical accumulation windows are not independently established.",
            "- No independent truth, significance or causal attribution claim. Guwahati licence-label conflict should be clarified before redistribution of derived geometry.",
            "- Git closure and final visual review pending.",""]
    report="\n".join(lines)
    validation=("# Final saved-output numerical validation\n\n"
                "PASS: protected file hashes; boundary hashes; calendar; independent reaggregation from M9 common-grid files; retained cell masks; seasonal metrics and contingency identities; top-20 rankings, ties and magnitudes; Kochi separation and nearest complete-cell selection; JJAS benchmark; PNG decoding.\n\n"
                "Visual quality review and Git checkpoint pending. No prior milestone file modified.\n")
    for name,body in (("M12_COMPLETION_REPORT.md",report),("M12_FINAL_VALIDATION.md",validation)):
        path=docs/name
        req(not path.exists() or path.read_text(encoding="utf-8")==body,f"{name} already exists with different contents; refusing overwrite")
        if not path.exists(): path.write_text(body,encoding="utf-8")
    print("M12 FINAL SAVED-OUTPUT NUMERICAL VALIDATION: PASS")
    print(f"Protected files: {len(before)}; 23/23 checked against M11 manifest")
    print("48 primary rows, 45 supported, 600 ranked primary entries; separate 3-row Kochi proxy, 40 ranked proxy entries")
    print("10/10 PNG files decoded; visual review pending")
    print("\n".join(lines[lines.index("## Equal-city seasonal summary (15 supported cities)"):lines.index("## Top-20 daily extremes, full 2015–2023")]))
    print("Reports created in docs/m12; review before Git closure.")

if __name__=="__main__":
    main()
