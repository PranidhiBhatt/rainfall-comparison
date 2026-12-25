"""M12 presentation-only correction: preserve scientific tables and regenerate nine charts."""
from pathlib import Path
import hashlib
import importlib.util
import tempfile
import os
import pandas as pd
from PIL import Image

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    root=Path.cwd()
    p=root/"scripts/analyze_city_rainfall_final.py"
    source=p.read_text(encoding="utf-8")
    marker="# M12 visual review: explicit common city row limits"
    if marker not in source:
        def edit(old,new):
            nonlocal source
            if source.count(old)!=1:
                raise RuntimeError("Unexpected analyzer version; no files changed: "+old[:100])
            source=source.replace(old,new,1)
        edit("def write_figures(cities, points, cells, retained, lat,lon, stats,summary,out):",
             "def write_figures(cities, points, cells, retained, lat,lon, stats,summary,out, *, plot_footprints=True):")
        start=source.index("    fig,axes=plt.subplots(4,4,figsize=(14,14),constrained_layout=True)")
        end=source.index('    save(fig,"city_spatial_footprints")',start)+len('    save(fig,"city_spatial_footprints")')
        source=source[:start]+"    if plot_footprints:\n"+''.join("    "+line+"\n" for line in source[start:end].splitlines()).rstrip("\n")+source[end:]
        edit('ax.invert_yaxis(); ax.set_title(f"{season} · {title}"); ax.set_xlabel(unit)',
             'ax.set_ylim(len(CITIES)-.5,-.5); ax.set_title(f"{season} · {title}"); ax.set_xlabel("IMD minus IPED (percentage points)" if unit=="percentage points" else unit)  # M12 visual review: explicit common city row limits')
        edit('ax.set_yticks(y,list(CITIES)); ax.invert_yaxis(); ax.set_xlabel(unit); ax.set_title(f"{season} · {title}")',
             'ax.set_yticks(y,list(CITIES)); ax.set_ylim(len(CITIES)-.5,-.5); ax.set_xlabel(unit); ax.set_title(f"{season} · {title}")')
        edit('''                    if not np.isfinite(va): ax.text(.98,n-.17,"N/A",transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=7,color="#64748b")
                    if not np.isfinite(vb): ax.text(.98,n+.17,"N/A",transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=7,color="#64748b")''',
             '''                    if not np.isfinite(va) or not np.isfinite(vb):
                        label="Both N/A" if not np.isfinite(va) and not np.isfinite(vb) else "IPED N/A" if not np.isfinite(va) else "IMD N/A"
                        offset=0 if label=="Both N/A" else -.17 if label=="IPED N/A" else .17
                        ax.text(.98,n+offset,label,transform=ax.get_yaxis_transform(),ha="right",va="center",fontsize=7,color="#64748b",bbox=dict(facecolor="white",edgecolor="none",pad=.5))''')
        edit('["Hit rate","False-alarm ratio","F1"],["fraction"]*3,f"event_agreement_{t}")',
             '[f"Hit rate (≥{t} mm)",f"FAR (≥{t} mm)",f"F1 (≥{t} mm)"],["fraction"]*3,f"event_agreement_{t}")')
        edit('ax.set_xlim(0,100); ax.invert_yaxis();','ax.set_xlim(0,100); ax.set_ylim(len(CITIES)-.5,-.5);')
        edit('ax.set_yticks(y,list(CITIES)); ax.invert_yaxis(); ax.legend();','ax.set_yticks(y,list(CITIES)); ax.set_ylim(len(CITIES)-.5,-.5); ax.legend();')
    compile(source,str(p),"exec")
    res=root/"results/m12"
    stats=pd.read_csv(res/"tables/city_seasonal_statistics.csv")
    summary=pd.read_csv(res/"extremes/top20_overlap_summary.csv")
    assert len(stats)==48 and len(summary)==16
    figures=res/"figures"
    expected={"seasonal_rainfall_ratio","seasonal_correlations","event_frequency_differences","seasonal_mean_rainfall","wet_day_percentiles","event_agreement_10","event_agreement_25","top20_date_overlap","top20_matched_event_magnitudes"}
    expected={n+".png" for n in expected}
    assert expected|{"city_spatial_footprints.png"}=={f.name for f in figures.glob("*.png")}
    before={f:sha(f) for f in res.rglob("*") if f.is_file() and f.parent!=figures}
    footprint=sha(figures/"city_spatial_footprints.png")
    with tempfile.TemporaryDirectory(prefix="m12-figure-review-",dir=root) as temp:
        temp=Path(temp); modpath=temp/"analyzer.py"
        modpath.write_text(source,encoding="utf-8")
        spec=importlib.util.spec_from_file_location("m12_figures",modpath)
        m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        m.write_figures(None,None,None,None,None,None,stats,summary,temp,plot_footprints=False)
        assert {f.name for f in temp.glob("*.png")}==expected
        for f in temp.glob("*.png"):
            with Image.open(f) as im: im.verify()
        assert before=={f:sha(f) for f in before}
        # Only after the complete staged set renders successfully.
        updated=temp/"analyzer_updated.py"; updated.write_text(source,encoding="utf-8")
        os.replace(updated,p)
        for f in temp.glob("*.png"): os.replace(f,figures/f.name)
    assert before=={f:sha(f) for f in before}
    assert footprint==sha(figures/"city_spatial_footprints.png")
    print("PASS: 9 charts regenerated, 10 total figures retained.")
    print("PASS: all saved numerical tables and spatial footprint figure unchanged.")
    print("PASS: all 9 regenerated PNG files decoded.")
    print("Review wet_day_percentiles.png before Git closure.")

if __name__=="__main__": main()
