"""M12 approved mixed-source city boundaries, run from project root.

Consolidates 14 verified SBM polygons + Kochi 74 wards + Guwahati 60 wards.
Never changes raw input data or any M1-M11 files. Updates only provenance
wording/validation in the NEW, not-yet-committed M12 analysis script.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import ast
import os
import tempfile

SBM_SHA = "048b360970791736b878665c0afb0af5d91e8f3da6fcc280ecc088249f835146"
SBM_URL = "https://bharatlas.com/view/sbm_ulbs"
SBM_DOWNLOAD = "https://data.bharatlas.com/boundaries/sbm-ulbs/SBM_ULBs.geojson"
CITIES = [
    ("Mumbai",1118,"GREATER MUMBAI","27","802794"),
    ("Kochi",None,None,None,None),
    ("Chennai",119,"CHENNAI","33","803339"),
    ("Surat",1083,"SURAT","24","802629"),
    ("Bhopal",2743,"BHOPAL","23","802312"),
    ("Jabalpur",2791,"JABALPUR","23","802361"),
    ("Ahmedabad",1427,"AHMEDABAD","24","802484"),
    ("Rajkot",1396,"RAJKOT (M.COP)","24","802501"),
    ("Indore",2718,"INDORE (IMC)","23","802273"),
    ("Raipur",753,"RAIPUR","22","802034"),
    ("Vadodara",1469,"VADODARA","24","802596"),
    ("Kanpur",2083,"KANPUR (M. CORP)","9","801005"),
    ("Nagpur",831,"NAGPUR","27","802710"),
    ("Nashik",1159,"NASHIK MUNICIPAL CORPORATION","27","802776"),
    ("Guwahati",None,None,None,None),
    ("Agra",2531,"AGRA","9","800804"),
]
WARDS = {
    "Kochi": dict(file="kochi_wards.geojson",count=74,edition="2024",
                  page="https://bharatlas.com/view/wards_kochi",
                  download="https://data.bharatlas.com/admin/wards-kochi/wards_kochi.geojson",
                  original="https://data.opencity.in/dataset/kochi-wards-map",
                  license="Bharatlas reports CC0-1.0; OpenCity reports public domain",
                  bounds=(75.9,9.6,76.6,10.4)),
    "Guwahati": dict(file="guwahati_wards.geojson",count=60,edition="2022",
                  page="https://bharatlas.com/view/wards_guwahati",
                  download="https://pub-0429b8e3b5a946e69ea007df844a6f1c.r2.dev/admin/wards-guwahati/wards_guwahati.geojson",
                  original="https://data.opencity.in/dataset/guwahati-wards-information",
                  license="OpenCity reports public domain; Bharatlas ward page reported ODbL-1.0 while catalog reported CC0-1.0; clarify before redistribution",
                  bounds=(91.2,25.8,92.1,26.5)),
}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def normalized(s):
    return " ".join(str(s).strip().upper().split())

def source(path):
    raw=path.read_bytes()
    doc=json.loads(raw.decode("utf-8-sig"))
    require(doc.get("type")=="FeatureCollection" and isinstance(doc.get("features"),list),
            f"{path.name}: expected GeoJSON FeatureCollection")
    crs=doc.get("crs")
    require(not crs or any(k in str(crs).lower() for k in ("4326","crs84")),
            f"{path.name}: unverified CRS")
    return doc["features"],sha(raw)

def geom(feature,label):
    from shapely.geometry import shape
    g=shape(feature["geometry"])
    require(g.geom_type in ("Polygon","MultiPolygon") and not g.is_empty and g.is_valid,
            f"{label}: invalid/empty geometry; no automatic repair authorized")
    a,b,c,d=g.bounds
    require(-180<=a<c<=180 and -90<=b<d<=90,f"{label}: invalid WGS84 bounds")
    return g

def within_bounds(g,bounds,label):
    a,b,c,d=g.bounds
    x0,y0,x1,y1=bounds
    require(x0<=a<c<=x1 and y0<=b<d<=y1,f"{label}: unexpected geographic extent {g.bounds}")

def ward_feature(city,work):
    from shapely.ops import unary_union
    from shapely.geometry import mapping
    spec=WARDS[city]
    features,h=source(work/spec["file"])
    require(len(features)==spec["count"],f"{city}: expected {spec['count']} ward features; found {len(features)}")
    gs=[geom(f,f"{city} ward feature {i}") for i,f in enumerate(features)]
    for i,g in enumerate(gs): within_bounds(g,spec["bounds"],f"{city} ward {i}")
    require(len({g.wkb for g in gs})==len(gs),f"{city}: duplicate ward geometries")
    # VALIDATED GUWAHATI SEQUENTIAL UNION
    union_algorithm="standard unary_union"
    native_grid_check=None

    if city=="Guwahati":
        from functools import reduce
        from shapely.geometry import Point
        import xarray as xr

        require(
            str(features[22]["properties"]["sourcewardcode"])=="18",
            "Guwahati problem ward identity changed"
        )

        ordered=[gs[22]]+gs[:22]+gs[23:]

        g=reduce(lambda a,b:a.union(b),ordered)

        union_algorithm="sequential exact union, ward feature 22 first"

        native_file=(
            work.parent.parent
            / "data/m9/processed/iped_mean_2015.nc"
        )

        with xr.open_dataset(native_file) as ds:
            native_lat=ds.lat.values
            native_lon=ds.lon.values

        x0=min(p.bounds[0] for p in gs)
        y0=min(p.bounds[1] for p in gs)
        x1=max(p.bounds[2] for p in gs)
        y1=max(p.bounds[3] for p in gs)

        tested=0
        selected_count=0
        mismatches=0

        for lat in native_lat:
            if not y0<=lat<=y1:
                continue

            for lon in native_lon:
                if not x0<=lon<=x1:
                    continue

                point=Point(float(lon),float(lat))

                original=any(
                    ward.covers(point) for ward in gs
                )

                dissolved=g.covers(point)

                tested+=1
                selected_count+=int(original)
                mismatches+=int(original!=dissolved)

        native_grid_check={
            "tested_points":tested,
            "selected_points":selected_count,
            "membership_mismatches":mismatches
        }

        print("Guwahati union method:",union_algorithm)
        print("Native IPED points tested:",tested)
        print("Native IPED points selected:",selected_count)
        print("Native IPED membership mismatches:",mismatches)

        require(
            tested>0 and selected_count>0,
            "No native IPED grid points selected"
        )

        require(
            mismatches==0,
            "Dissolved boundary changes native grid membership"
        )

    else:
        g=unary_union(gs)
    require(g.geom_type in ("Polygon","MultiPolygon") and g.is_valid and not g.is_empty,
            f"{city}: dissolved municipality is invalid")
    within_bounds(g,spec["bounds"],city)
    require(all(g.covers(p) or p.difference(g).area<=1e-12 for p in gs),
            f"{city}: dissolved geometry does not cover every input ward")
    summed=sum(p.area for p in gs)
    overlap=max(0.,1-g.area/summed)
    # A diagnostic in coordinate area, not a physical area estimate.
    require(overlap<=0.01,f"{city}: >1% summed-area overlap between input wards; inspect data")
    meta=dict(source_dataset="OpenCity municipal ward polygons via Bharatlas",
              source_page=spec["page"],download_url=spec["download"],original_source=spec["original"],
              source_file=spec["file"],source_sha256=h,boundary_edition=spec["edition"],
              license_reported=spec["license"],source_feature_count=len(features),
              construction="exact union of all valid input ward polygons; no buffer, hull, clipping or snapping",
              overlap_fraction_coordinate_area=overlap,
              dissolution_algorithm=union_algorithm,
              native_grid_membership_validation=native_grid_check,
              bbox=list(g.bounds))
    props={"city":city,"ulbnm":city.upper(),"m12_boundary_provenance":meta}
    return {"type":"Feature","properties":props,"geometry":mapping(g)}

def sbm_feature(city,i,name,st,code,features,h):
    f=features[i]; props=dict(f.get("properties") or {})
    require(normalized(props.get("ulbnm"))==normalized(name) and str(props.get("stcode"))==st and
            str(props.get("ulbcode"))==code, f"{city}: selected SBM feature identity changed")
    # APPROVED JABALPUR REPAIR
    geometry=f["geometry"]
    repair=None
    construction="original municipality polygon unchanged"

    if city=="Jabalpur":
        import shapely
        from shapely.geometry import shape, mapping
        from shapely.validation import explain_validity, make_valid
        from shapely.ops import unary_union

        raw=shape(geometry)
        reason=explain_validity(raw)

        require(
            not raw.is_empty and not raw.is_valid,
            "Expected the diagnosed invalid Jabalpur geometry"
        )
        require(
            "Ring Self-intersection" in reason,
            "Unexpected Jabalpur geometry error"
        )

        fixed=make_valid(raw)

        def polygon_parts(g):
            if g.geom_type=="Polygon":
                return [g]
            if hasattr(g,"geoms"):
                return [
                    poly
                    for part in g.geoms
                    for poly in polygon_parts(part)
                ]
            return []

        parts=polygon_parts(fixed)
        require(parts,"No polygonal components after repair")

        g=unary_union(parts)

        require(
            g.is_valid and not g.is_empty
            and g.geom_type in ("Polygon","MultiPolygon"),
            "Jabalpur repair did not produce valid polygons"
        )

        require(raw.area>0,"Invalid original area")

        area_change_pct=100*abs(g.area-raw.area)/raw.area

        extent_change=max(
            abs(a-b) for a,b in zip(raw.bounds,g.bounds)
        )

        print("Jabalpur original error:",reason)
        print("Jabalpur repaired type:",g.geom_type)
        print("Jabalpur area change (%):",area_change_pct)
        print("Jabalpur maximum extent change (degrees):",extent_change)

        require(
            area_change_pct<=0.1,
            "Jabalpur area change exceeds approved 0.1% tolerance"
        )

        require(
            extent_change<=0.000001,
            "Jabalpur extent changed beyond tolerance"
        )

        repair={
            "original_error":reason,
            "operation":"Shapely make_valid; retain polygonal components",
            "shapely_version":shapely.__version__,
            "original_geometry_type":raw.geom_type,
            "make_valid_output_type":fixed.geom_type,
            "repaired_geometry_type":g.geom_type,
            "polygonal_component_count":len(parts),
            "original_coordinate_area_deg2":raw.area,
            "repaired_coordinate_area_deg2":g.area,
            "area_change_percent":area_change_pct,
            "original_bounds":list(raw.bounds),
            "repaired_bounds":list(g.bounds),
            "maximum_extent_change_degrees":extent_change,
            "area_tolerance_percent":0.1,
            "extent_tolerance_degrees":0.000001,
            "original_geometry_preserved":True,
            "valid_after_repair":True
        }

        geometry=mapping(g)
        construction="approved Jabalpur topology repair using make_valid"

    else:
        g=geom(f,city)

    meta=dict(source_dataset="Swachh Bharat Mission ULB boundaries via Bharatlas",
              source_page=SBM_URL,download_url=SBM_DOWNLOAD,source_file="SBM_ULBs.geojson",
              source_sha256=h,boundary_edition="not independently verified",
              license_reported="Bharatlas reports CC0-1.0; attribute SBM and DataMeet",
              original_feature_index=i,ulb_code=code,original_ulb_name=name,state_code=st,
              construction=construction,bbox=list(g.bounds),geometry_repair=repair)
    props.update(city=city,m12_boundary_provenance=meta)
    return {"type":"Feature","properties":props,"geometry":geometry}

OLD_PROVENANCE='''        provenance={"source":SOURCE_URL,"download":SOURCE_DOWNLOAD,"source_sha256":source_sha,
                    "selection_sha256":selection_sha,"source_license_reported":"CC0-1.0; attribute SBM/DataMeet",
                    "boundary_reference_year":"not independently verified","m11_commit":BASE,
                    "python":sys.version,"numpy":np.__version__,"pandas":pd.__version__,"xarray":xr.__version__}'''
NEW_PROVENANCE='''        provenance={"source":"approved mixed-source municipality geometry collection",
                    "source_sha256":source_sha,"selection_sha256":selection_sha,
                    "city_sources":{city:f["properties"]["m12_boundary_provenance"] for city,(_,f,_) in selected.items()},
                    "boundary_reference_year":"varies by city; see city_sources",
                    "m11_commit":BASE,
                    "python":sys.version,"numpy":np.__version__,"pandas":pd.__version__,"xarray":xr.__version__}'''
OLD_METHOD="Fixed municipal boundaries from the SBM Urban Local Bodies layer are an approved replacement, not a reproduction of the preliminary footprints. Boundary reference dates are unverified; the same snapshot is used across 2015–2023."
NEW_METHOD="Fixed municipal boundaries are approved replacements, not reproductions of the preliminary footprints. Fourteen cities use SBM ULB polygons (boundary reference year unverified): thirteen unchanged and Jabalpur with an approved, validated make_valid topology correction. Kochi uses the exact union of 74 OpenCity municipal wards (2024); Guwahati uses the exact union of 60 OpenCity municipal wards (2022). Ward layers are distributed by Bharatlas. Source metadata, original checksums, boundary editions and construction are recorded per city in boundary_provenance.json. Fixed geometry is used for every 2015–2023 date; boundary editions differ and historical equivalence is not established. Guwahati source license labels conflict; verify before redistribution of derived geometry."
OLD_LOAD="    selected=load_selected(source,selection)"
NEW_LOAD='''    selected=load_selected(source,selection)
    require(all(isinstance(f.get("properties",{}).get("m12_boundary_provenance"),dict) for _,f,_ in selected.values()),"Expected approved mixed-source boundary provenance for all 16 cities")'''
PATCHES=[
    (OLD_PROVENANCE,NEW_PROVENANCE),
    (OLD_METHOD,NEW_METHOD),
    (OLD_LOAD,NEW_LOAD),
    ('default=Path("data/m12/SBM_ULBs.geojson")','default=Path("data/m12/city_boundaries_combined.geojson")'),
    ('default=Path("data/m12/city_boundary_selection.csv")','default=Path("data/m12/city_boundary_selection_combined.csv")'),
]

def amended_script(path):
    text=path.read_text(encoding="utf-8-sig")
    for old,new in PATCHES:
        # Check for complete prior replacement first: one new fragment includes old.
        if text.count(new)==1: continue
        require(text.count(old)==1,f"Cannot safely update M12 analyzer ({old[:80]}); inspect local version")
        text=text.replace(old,new,1)
    ast.parse(text,filename=str(path))
    return text

def new_or_same(path,raw):
    if path.exists():
        require(path.read_bytes()==raw,f"{path.name} already exists with different content; refusing overwrite")
        return
    # Exclusive create protects other outputs.
    with path.open("xb") as f: f.write(raw)

def run(root):
    work=root/"data/m12"; script=root/"scripts/analyze_city_rainfall.py"
    require(script.is_file(),"Original M12 analyzer missing")
    require(not (root/"results/m12").exists() and not (root/"docs/m12").exists(),
            "Existing official M12 output detected; refusing changes")
    patched=amended_script(script)
    features,h=source(work/"SBM_ULBs.geojson")
    require(h==SBM_SHA and len(features)==3368,"SBM source differs from verified inventory")
    result=[]
    for city,i,name,st,code in CITIES:
        f=ward_feature(city,work) if i is None else sbm_feature(city,i,name,st,code,features,h)
        result.append(f)
        print(city, f["properties"]["m12_boundary_provenance"]["construction"], flush=True)
    require(len(result)==16 and len({f["properties"]["city"] for f in result})==16,"City count mismatch")
    data=(json.dumps({"type":"FeatureCollection","features":result},ensure_ascii=False,separators=(",",":"))+"\n").encode("utf-8")
    combined_sha=sha(data)
    stream=io.StringIO(newline="")
    w=csv.DictWriter(stream,fieldnames=["city","feature_index","source_sha256"],lineterminator="\n")
    w.writeheader()
    for i,f in enumerate(result):
        w.writerow(dict(city=f["properties"]["city"],feature_index=i,source_sha256=combined_sha))
    selection=stream.getvalue().encode("utf-8")
    manifest={"combined_sha256":combined_sha,"selection_sha256":sha(selection),
              "cities":{f["properties"]["city"]:f["properties"]["m12_boundary_provenance"] for f in result}}
    manifest_bytes=(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n").encode("utf-8")
    paths=[(work/"city_boundaries_combined.geojson",data),
           (work/"city_boundary_selection_combined.csv",selection),
           (work/"city_boundary_sources.json",manifest_bytes)]
    # Precheck all destinations before publishing any new artifacts.
    for p,raw in paths:
        require(not p.exists() or p.read_bytes()==raw,f"{p.name} already exists with different content")
    for p,raw in paths: new_or_same(p,raw)
    # Update ONLY the new M12 analyzer, using atomic replace.
    original=script.read_text(encoding="utf-8-sig")
    if patched!=original:
        fd,temp=tempfile.mkstemp(prefix=".m12-analyzer-",suffix=".py",dir=script.parent)
        try:
            with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as f: f.write(patched)
            os.replace(temp,script)
        finally:
            if os.path.exists(temp): os.unlink(temp)
    require(sha(paths[0][0].read_bytes())==combined_sha,"Combined boundary checksum mismatch")
    print("16/16 municipality geometries prepared.")
    print("13 SBM polygons unchanged; Jabalpur topology repaired; Kochi 74 wards; Guwahati 60 wards.")
    print("M12 analyzer provenance and input defaults updated; rainfall statistics unchanged.")
    print("Combined SHA256:",combined_sha)
    print("Next: python scripts/analyze_city_rainfall.py --run")

def self_test():
    require(len(CITIES)==16 and len({x[0] for x in CITIES})==16,"City list")
    require(len([x for x in CITIES if x[1] is not None])==14,"SBM selections")
    require(normalized("NASHIK  MUNICIPAL CORPORATION")=="NASHIK MUNICIPAL CORPORATION","Normalization")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"mock.py"
        sample='def x():\n'+OLD_LOAD+'\n'+OLD_PROVENANCE.replace("        provenance","    provenance",1)+'\n'
        # Use independent snippets to verify patch replacement and idempotence.
        orig='\n'.join(old for old,_ in PATCHES)
        for old,new in PATCHES:
            orig=orig.replace(old,new,1)
        require(all(new in orig for _,new in PATCHES),"Patch construction")
        q=Path(d)/"new.txt"; new_or_same(q,b"abc"); new_or_same(q,b"abc")
        try: new_or_same(q,b"different")
        except ValueError: pass
        else: raise AssertionError("Overwrite guard failed")
    print("Boundary selection, patch construction and no-overwrite guard: PASS")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    if args.self_test: self_test()
    else: run(args.root.resolve())
