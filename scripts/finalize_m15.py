"""M15.6: verify, document, commit, tag and synchronize the approved project.

Run from the Windows rainfall-comparison root with the existing .venv.
The supplied reports are next to this script under reports/. No analysis
outputs are regenerated. No raw data, secrets, or arbitrary files are staged.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

BASE = "a30d3f3e05b19025a7ca03e5c15d4d861bad8498"
TAG = "m15-complete"
ROOT = Path.cwd().resolve()
HERE = Path(__file__).resolve().parent
DOC = "docs/m15/"
RES = "results/m15/"
REPORTS = {
    "Final_Rainfall_Regridding_Research_Report.docx": "d945466309193627afab7ba66076621d3634a767146e853d50f79e16d5963e63",
    "Final_Rainfall_Regridding_Research_Report.pdf": "d84b5dd73331f04e66ae3069d220cca45998ddf51164086b2fed5fc59993b57f",
}
ANCHORS = {
    DOC+"protected_input_sha256.json": "6fe9f722a87101fd00f067e233f47de6b81f9ad310f41507cb6508246cad6589",
    DOC+"independent_city_findings.csv": "2cfd048150cc3a912ad45f0e6f629f4e968179ad09d784326d858e85cf8acb83",
    DOC+"data_provenance.json": "f1daa17f0895df04bea4eab547b538882bc496ec243bdb45946923677306e58b",
    DOC+"independent_audit.json": "44afb7c87d84d61791a452c891a199630b0d11372fb6cf2109aac9bbdd8b00d0",
    DOC+"generated_output_sha256.json": "a0635be6a9c14370054c1401eae4e5f1a4b4b5b2ab36b7ecf36f35a6b1658e14",
    DOC+"methodology.md": "38a2dd82e847d45ae6c841ee7a025d3625248a82a038c9b3e95a68bca127c552",
    "docs/m14/protected_input_sha256.json": "74be0dad40f3b0746e0427adffcf2a4ec76b52bfea863fe83e178fbb06980fde",
}
APPROVAL = (
    'On 2026-12-26, project owner Pranidhi Bhatt explicitly stated: '
    '"I accept documentation limitation and approve this report. So let\'s complete in single implementation batch". '
    'This is approval of the integrated report and administrative closure with the documented limitations; '
    'it does not authenticate the first-issued real-time vintage or establish physical accumulation-window equivalence.'
)

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def path(key):
    # Audit manifests contain both Windows and portable relative paths.
    q = ROOT / key.replace("\\", "/")
    require(q.resolve().is_relative_to(ROOT), f"Path escapes project: {key}")
    return q

def sha(p):
    require(p.is_file(), f"Missing file: {p}")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def check_hash(p, expected):
    require(sha(p) == expected, f"SHA-256 mismatch: {p}")

def js(key):
    return json.loads(path(key).read_text(encoding="utf-8-sig"))

def csvrows(key):
    with path(key).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def git(*args, check=True):
    cp = subprocess.run(["git", *args], cwd=ROOT, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, check=False)
    if check and cp.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{cp.stderr.decode('utf-8', 'replace')}\n{cp.stdout.decode('utf-8', 'replace')}")
    return cp

def gout(*args):
    return git(*args).stdout.decode("utf-8", "replace").strip()

def names(*args):
    return set(filter(None, git(*args).stdout.decode("utf-8", "strict").split("\0")))

def remote():
    data = gout("ls-remote", "origin", "refs/heads/main",
                "refs/tags/m14-complete", "refs/tags/m14-complete^{}",
                f"refs/tags/{TAG}", f"refs/tags/{TAG}^{{}}")
    return {ref: oid for oid, ref in (line.split() for line in data.splitlines() if line.strip())}

def local_tag(tag):
    cp = git("rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}", check=False)
    return cp.stdout.decode().strip() if cp.returncode == 0 else None

def write(key, content):
    q = path(key)
    q.parent.mkdir(parents=True, exist_ok=True)
    if q.exists() and q.read_text(encoding="utf-8-sig").replace("\r\n", "\n") == content.replace("\r\n", "\n"):
        return
    q.write_text(content, encoding="utf-8", newline="\n")

def verify_inputs():
    for k,v in ANCHORS.items():
        check_hash(path(k),v)
    audit = js(DOC+"independent_audit.json")
    require(audit["status"]=="PASS" and audit["protected_files"]==383 and audit["generated_files"]==23
            and audit["png_decoded"]==8 and audit["paired_cell_days"]==153884 and audit["fixed_cells"]==4964,
            "Independent audit record inconsistent")
    old=js("docs/m14/protected_input_sha256.json")
    new=js(DOC+"protected_input_sha256.json")
    protected={**{k:v for k,v in old.items() if k not in ("README.md","PROGRESS.md")}, **new}
    require(len(protected)==383, "Protected inventory count mismatch")
    for k,v in protected.items(): check_hash(path(k),v)
    generated=js(DOC+"generated_output_sha256.json")
    actual={q.relative_to(path(RES)).as_posix() for q in path(RES).rglob("*") if q.is_file()}
    require(set(generated)==actual and len(generated)==23, "M15 result inventory differs from audit")
    for k,v in generated.items(): check_hash(path(RES+k),v)
    for script,key in [("analyze_realtime_vs_final.py","analysis_script_sha256"),("validate_m15.py","validator_sha256")]:
        check_hash(path("scripts/"+script),audit[key])
    # M14 model and earlier analytical hashes above are byte-checked, not recomputed.
    print("PASS: original audit anchors, 383 protected inputs, 23 result hashes, both audited scripts.", flush=True)
    return audit, generated

def get_reports():
    sources={}
    for name,digest in REPORTS.items():
        candidates=[HERE/"reports"/name, ROOT/"reports"/name, HERE.parent/"reports"/name]
        source=next((q for q in candidates if q.is_file() and sha(q)==digest),None)
        require(source is not None, f"Exact approved report missing: {name}. Use the supplied bundle.")
        sources[name]=source
    with zipfile.ZipFile(sources[next(n for n in REPORTS if n.endswith(".docx"))]) as z:
        require(z.testzip() is None and "word/document.xml" in z.namelist(), "DOCX integrity failure")
    with sources[next(n for n in REPORTS if n.endswith(".pdf"))].open("rb") as f:
        require(f.read(5)==b"%PDF-", "PDF header invalid")
    return sources

def report_text(audit):
    n=csvrows(RES+"national_statistics.csv")[0]
    rows=csvrows(DOC+"independent_city_findings.csv")
    primary=[r for r in rows if r["scope"]=="primary"]
    require(len(primary)==15,"Primary summary coverage")
    raw=sum(float(r["raw_mae_mm"]) for r in primary)/15
    mapped=sum(float(r["mapped_mae_mm"]) for r in primary)/15
    larger=sum(float(r["mapped_mae_mm"])>float(r["raw_mae_mm"])+1e-12 for r in primary)
    smaller=sum(float(r["mapped_mae_mm"])<float(r["raw_mae_mm"])-1e-12 for r in primary)
    overlap=sum(float(r["top20_overlap_pct"]) for r in primary)/15
    lines = [
        "# M15 completion report", "", "## Scope and status",
        "", "M15.1–M15.5 completed; M15.6 closure authorized. All 15 milestones are complete on successful Git synchronization. The research limitation remains operative.",
        "", APPROVAL, "", "## July 2025 results",
        "", "- 31 official real-time portal retrievals and the corresponding July subset of the final 2025 IMD archive.",
        "- 153,884 paired cell-days; 4,964 fixed complete cells. All 15 supported primary cities retain approved M12 footprints; primary Kochi unavailable and proxy separate.",
        f"- National area-weighted daily mean: real-time {float(n['mean_rt_mm']):.6f}, final {float(n['mean_final_mm']):.6f} mm/day; final minus real-time {float(n['mean_revision_mm']):.6f} mm/day.",
        f"- National MAE {float(n['mae_mm']):.6f} mm; RMSE {float(n['rmse_mm']):.6f} mm; Pearson {float(n['pearson']):.6f}; Spearman {float(n['spearman']):.6f}.",
        f"- National July aggregate relative change {100*(float(n['ratio_final_rt'])-1):.4f}%; daily area-mean F1 at 10 mm = {float(n['f1_10']):.6f}; no events at 25 mm, so F1 undefined.",
        f"- Maximum absolute cell-day revision {audit['max_abs_cell_day_revision_mm']:.6f} mm; {audit['absolute_revision_counts_strictly_greater_mm']['10']} paired cell-days exceed 10 mm (strictly).",
        f"- Mean primary top-20 overlap {overlap:.2f}%. Equal-city mean raw revision MAE {raw:.6f} mm, mapped {mapped:.6f} mm; amplified {larger}, reduced {smaller}, equal {15-larger-smaller}. Mappings frozen, not refitted.",
        "", "## Validation and limitations",
        "", "Original local independent audit PASS: 383 protected files, 23 generated files, eight PNG decodes, raw-data reconstruction, city/proxy metrics, mapping and extreme ranks. Closure rechecks these bytes and both scientific script hashes; no independent numerical rerun or recomputation is claimed.",
        "", "The first-issued July 2025 provisional vintage and physical accumulation-window equivalence remain undocumented. There are no independent IPED observations for July 2025; sensitivity is not accuracy or operational forecast validation. No causality or statistical significance is claimed. Raw data and historical results remain unchanged.",
        "", "## Deliverables",
        "", "- scripts/analyze_realtime_vs_final.py, scripts/validate_m15.py, scripts/finalize_m15.py.",
        "- results/m15: 23 audited files (including eight figures and paired-support NPZ).",
        "- docs/m15: methodology, provenance, independent audit, closure validation, assignment traceability and report hashes.",
        "- reports: approved integrated Word and PDF reports (34 pages in exported PDF; 12 chapters, 14 figures and 20 tables).",
        "- M14 baseline commit: " + BASE,
        "- Final intended checkpoint: " + TAG + " (annotated; final commit and remote verified by closure batch).",
        "", "No further project milestone is scheduled.", ""
    ]
    return "\n".join(lines)

MATRIX = """# Final assignment traceability matrix

All requirements are addressed within the approved scope. A limitation does not become verified evidence merely because the owner authorized closure.

| Requirement | Milestone | Evidence | Status / qualification |
|---|---|---|---|
| 2020 pilot and algorithm selection | M1–M8 | Historical 2020 outputs, pilot report | Complete; preserved |
| Common-grid area-mean aggregation 2015–2023 | M9 | docs/m9; 3,287 daily dates; 14,509,312 paired cell-days | Complete |
| D-1, D, D+1 date alignment | M10 | docs/m10; same-day Pearson 0.97636959 | Complete; physical window equivalence unverified |
| Grid-level seasonal/annual rainfall, occurrence, extremes and event metrics | M11 | docs/m11; 4,413 eligible cells per period | Complete |
| Statistical tables for 16 cities | M12 | docs/m12; 15 primary supported cities | Complete with approved municipal footprint substitution; primary Kochi unavailable, nearby-cell proxy separate; reduced footprints retained |
| Top-20 wettest dates, overlap and intensity | M12 | docs/m12; equal-city mean overlap 60% | Complete for supported primary cities; separate proxy |
| Yearly rainfall ratios, event counts and drift | M13 | docs/m13; fixed 4,374 cells; descriptive slopes | Complete; OND 2018 denominator anomaly documented |
| City-specific quantile mapping | M14 | docs/m14; 2015–2020 fit, 2021–2023 evaluation | Complete; 15 primary mappings and one separate proxy; no leakage |
| July 2025 real-time versus final IMD comparison and sensitivity | M15 | docs/m15; results/m15; independent audit | Complete with accepted vintage/window limitation; no independent 2025 IPED accuracy test |
| Integrated research report, reproducibility and closure | M15 | reports; docs/m15/M15_COMPLETION_REPORT.md | Report approved; closure conditional on successful commit/tag/push |

Scientific open questions remain explicitly documented; administrative completion is 15/15 milestones after verifiable Git closure.
"""

def update_docs(audit):
    old_readme = path("README.md").read_text(encoding="utf-8-sig")
    old_progress = path("PROGRESS.md").read_text(encoding="utf-8-sig")
    marker="## Milestone 15 — Final project completion"
    require("## Project Status" in old_readme and "## Current Status" in old_progress,
            "README/PROGRESS structure differs from expected baseline")
    status = (
        "\n- M1–M8: Completed historical 2020 pilot.\n"
        "- M9–M14: Completed and committed multi-year study.\n"
        "- M15: Numerical audit and final report approved; final closure authorized.\n"
        "- Final milestone count: 15/15 (100%) upon successful commit, annotated tag and remote verification.\n"
        "- No next development milestone. Scientific limitations remain documented.\n\n"
    )
    def block(text, start, end, replacement):
        a,b=text.index(start)+len(start),text.index(end,text.index(start)+len(start))
        return text[:a]+"\n"+replacement+text[b:]
    old_readme=block(old_readme,"## Project Status","## Technology Stack",status)
    old_progress=block(old_progress,"## Current Status","## Completed Pilot Work",
        "\nCompleted M1–M15 scientific deliverables; owner approved final report and documented limitation.\n"
        "Final milestone progress: 15/15 (100%) upon verified local and remote Git closure.\n"
        "No next development milestone.\n\n")
    for m in (13,14,15):
        old_progress=old_progress.replace(f"| M{m} | Pending |",f"| M{m} | Complete (see final closure record) |")
    summary=(
        f"\n\n{marker}\n\n"
        "Historical progress entries above describe their original checkpoint dates. M14 checkpoint verified at "+BASE+".\n\n"
        "- M15.1–M15.5: approved methodology, acquisition, analysis, independent validation and integrated report complete.\n"
        "- M15.6: project owner accepts documented limitation and authorizes formal closure.\n"
        "- 31 July 2025 paired days, 153,884 paired cell-days, 4,964 fixed complete cells.\n"
        "- Independent audit: 383 protected input and 23 result hashes; eight figures decoded.\n"
        "- Same frozen M14 models; revision sensitivity is not independent IPED accuracy.\n"
        "- Complete report: [Word](reports/Final_Rainfall_Regridding_Research_Report.docx) and [PDF](reports/Final_Rainfall_Regridding_Research_Report.pdf).\n"
        "- [M15 completion](docs/m15/M15_COMPLETION_REPORT.md), [validation](docs/m15/M15_FINAL_VALIDATION.md), [assignment matrix](docs/m15/ASSIGNMENT_COMPLETION_MATRIX.md).\n"
        "- Target annotated checkpoint: m15-complete. Completion is conditional on confirmed local and remote commit/tag identity.\n\n"
        + APPROVAL+"\n\n"
        "First-issued July 2025 provisional vintage and physical accumulation-window equivalence remain unverified. No independent July 2025 IPED observations were available.\n"
    )
    for k,txt in [("README.md",old_readme),("PROGRESS.md",old_progress)]:
        if marker in txt: txt=txt.split(marker,1)[0].rstrip()+"\n"
        write(k,txt.rstrip()+summary)
    write(DOC+"M15_COMPLETION_REPORT.md",report_text(audit))
    write(DOC+"ASSIGNMENT_COMPLETION_MATRIX.md",MATRIX)
    write(DOC+"M15_FINAL_VALIDATION.md", """# M15 final validation and closure

- Original independent numerical audit recorded in independent_audit.json; all 383 protected files, 23 generated files and 8 PNGs passed in the local audit.
- Closure reverified the approved archived audit metadata, original protected and generated manifests, every protected and generated byte hash and both audited scientific script hashes.
- The original audit is not overwritten or rerun. README.md and PROGRESS.md are the only historical file edits authorized for this closure.
- Exact approved Word/PDF report hashes are recorded in report_sha256.json. Word ZIP structure and PDF header checked; the earlier report-side render review checked 34 pages and matching table-of-contents references.
- Raw data, protected historical inputs and frozen models are unchanged; only explicitly allowlisted files staged.
- Source vintages and physical accumulation windows remain unverified. Revision sensitivity is not accuracy against IPED.
- Reproduction: retain raw files at data/m15/raw/realtime and data/m15/raw/final and the original control file at data/m15/metadata/ddmmyyyy.ctl; use the original .venv and requirements. The analysis and independent validator have --self-test modes. For a new real-data run, use a separate working copy and fresh M15 output/audit destinations because the originals must not be overwritten. See methodology.md and data_provenance.json.
- Run scripts/finalize_m15.py --verify-only from the project root with the existing Python environment to recheck byte-level evidence and report hashes. Original raw data and all working-tree files represented in historical manifests must be available; hashes expect the audited original bytes, including line endings.
- Git synchronization must be confirmed by matching local HEAD, remote main and dereferenced annotated m15-complete tag; the batch prints the verified commit.
""")
    write(DOC+"report_sha256.json",json.dumps({f"reports/{k}":v for k,v in REPORTS.items()},indent=2)+"\n")

def check_git_allowlist(allow):
    # Refuse staged changes and unrelated tracked or unignored working files.
    staged=names("diff","--cached","--name-only","-z")
    require(not staged, "Git index already contains staged changes: "+repr(sorted(staged)))
    tracked=names("diff","--name-only","-z")
    untracked=names("ls-files","--others","--exclude-standard","-z")
    bad=(tracked|untracked)-allow
    require(not bad,"Unexpected tracked or unignored files (not touched): "+repr(sorted(bad)))
    require(not names("diff","--name-only","--diff-filter=U","-z"),"Unmerged files")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--verify-only",action="store_true")
    args=ap.parse_args()
    require(Path(gout("rev-parse","--show-toplevel")).resolve()==ROOT,"Run from repository root")
    require(gout("branch","--show-current")=="main","Expected main branch")
    require(local_tag("m14-complete")==BASE,"Local M14 checkpoint mismatch")
    audit,generated=verify_inputs()
    sources=get_reports()
    if args.verify_only:
        for name,digest in REPORTS.items():check_hash(path("reports/"+name),digest)
        print("PASS: exact repository reports and validation hashes; verification only.")
        return
    allow={DOC+k for k in ("methodology.md","data_provenance.json","protected_input_sha256.json","generated_output_sha256.json","independent_audit.json","independent_city_findings.csv","M15_COMPLETION_REPORT.md","M15_FINAL_VALIDATION.md","ASSIGNMENT_COMPLETION_MATRIX.md","report_sha256.json")}
    allow|={RES+k for k in generated}
    allow|={"README.md","PROGRESS.md","scripts/analyze_realtime_vs_final.py","scripts/validate_m15.py","scripts/finalize_m15.py"}
    allow|={"reports/"+k for k in REPORTS}
    # Final step is resumable after successful commit/tag if remote update failed.
    head=gout("rev-parse","HEAD")
    refs=remote()
    require(refs.get("refs/tags/m14-complete^{}",refs.get("refs/tags/m14-complete"))==BASE,"Remote M14 tag mismatch")
    if head==BASE:
        require(refs.get("refs/heads/main")==BASE,"Remote main has moved from baseline; stop")
        require(local_tag(TAG) is None and not any(k.startswith("refs/tags/"+TAG) for k in refs),"M15 tag already exists; stop")
        check_git_allowlist(allow)
        # Ensure existing documentation edits are only ones already produced by this batch.
        for k in ("README.md","PROGRESS.md"):
            if k in names("diff","--name-only","-z"):
                require("## Milestone 15 — Final project completion" in path(k).read_text(encoding="utf-8-sig"), f"Unexpected existing edit to {k}; review first.")
        for name,source in sources.items():
            dest=path("reports/"+name)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if source.resolve()!=dest.resolve():
                # Never overwrite a different report silently.
                if dest.exists() and sha(dest)!=REPORTS[name]:
                    backup=Path(tempfile.mkdtemp(prefix="m15-prior-report-"))/name
                    shutil.copyfile(dest,backup)
                    print(f"Preserved nonidentical local report at {backup}; installing approved bundle copy.",flush=True)
                shutil.copyfile(source,dest)
            check_hash(dest,REPORTS[name])
        script=path("scripts/finalize_m15.py")
        if script.resolve()!=Path(__file__).resolve():
            require(not script.exists() or sha(script)==sha(Path(__file__)), "Different finalization script exists; stop")
            shutil.copyfile(Path(__file__).resolve(),script)
        update_docs(audit)
        verify_inputs()
        check_git_allowlist(allow)
        for k in sorted(allow):
            require(path(k).is_file(),f"Deliverable missing: {k}")
            require(path(k).stat().st_size<=25*1024*1024,f"File exceeds safe commit size: {k}")
            require(not path(k).is_symlink(),f"Symlink not permitted: {k}")
        # Force only explicit audited outputs and approved docs/reports if ignored by an existing broad rule.
        git("add","-f","--",*sorted(allow))
        staged=names("diff","--cached","--name-only","-z")
        require(bool(staged) and staged<=allow,"Staged set differs from approved paths")
        require(all(not k.startswith("data/") and Path(k).suffix.lower() not in {".nc",".grd",".bin",".zip",".env"} for k in staged),"Raw/archive staging forbidden")
        print("Staged only allowlisted deliverables:",len(staged),flush=True)
        print(gout("diff","--cached","--stat"),flush=True)
        git("commit","-m","Complete M15 IMD revision analysis and approved integrated research report")
        head=gout("rev-parse","HEAD")
        require(gout("rev-parse","HEAD^")==BASE,"Unexpected final commit parent")
        git("tag","-a",TAG,"-m","M15 complete: 15/15 milestones; owner-approved report and documented limitations")
    else:
        require(gout("rev-parse","HEAD^")==BASE and local_tag(TAG)==head,"HEAD is not a resumable M15 closure; stop")
        require(gout("cat-file","-t",f"refs/tags/{TAG}")=="tag","Expected annotated M15 tag")
        require(refs.get("refs/heads/main") in (BASE,head),"Remote main diverged; stop")
        require(refs.get("refs/tags/"+TAG+"^{}") in (None,head),"Remote M15 tag points elsewhere")
        require(names("diff-tree","--no-commit-id","--name-only","-r","-z",head)<=allow,"Unexpected files in closure commit")
        for name,digest in REPORTS.items():check_hash(path("reports/"+name),digest)
        print("Resuming previously created M15 commit/tag.",flush=True)
    require(not gout("status","--porcelain"),"Working tree is not clean after closure commit; not pushing")
    verify_inputs()
    # Atomic push: do not leave a partially updated remote branch/tag on failure.
    git("push","--atomic","origin","refs/heads/main:refs/heads/main",f"refs/tags/{TAG}:refs/tags/{TAG}")
    refs=remote()
    require(gout("rev-parse","HEAD")==head==local_tag(TAG)==refs.get("refs/heads/main")==refs.get(f"refs/tags/{TAG}^{{}}"),"Remote verification failed")
    require(gout("cat-file","-t",f"refs/tags/{TAG}")=="tag","M15 tag is not annotated")
    require(local_tag("m14-complete")==BASE and refs.get("refs/tags/m14-complete^{}",refs.get("refs/tags/m14-complete"))==BASE,"M14 checkpoint changed")
    require(not gout("status","--porcelain"),"Working tree not clean")
    print("\nM15 FINAL CLOSURE PASS",flush=True)
    print("Completed milestones: 15/15 (100%) — documented scientific limitations retained.")
    print("M14 preserved: ",BASE)
    print("Local HEAD:    ",head)
    print("Remote main:   ",refs["refs/heads/main"])
    print("Remote M15 tag:",refs[f"refs/tags/{TAG}^{{}}"])
    print("Working tree: clean")

if __name__=="__main__":
    try: main()
    except (RuntimeError, OSError, KeyError, ValueError, subprocess.SubprocessError) as e:
        print(f"\nM15 CLOSURE STOPPED: {e}",file=sys.stderr)
        print("No reset, force push, deletion or raw-data regeneration performed. Review the error and Git status before retrying.",file=sys.stderr)
        sys.exit(1)
