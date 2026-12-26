# M15 completion report

## Scope and status

M15.1–M15.5 completed; M15.6 closure authorized. All 15 milestones are complete on successful Git synchronization. The research limitation remains operative.

On 2026-12-26, project owner Pranidhi Bhatt explicitly stated: "I accept documentation limitation and approve this report. So let's complete in single implementation batch". This is approval of the integrated report and administrative closure with the documented limitations; it does not authenticate the first-issued real-time vintage or establish physical accumulation-window equivalence.

## July 2025 results

- 31 official real-time portal retrievals and the corresponding July subset of the final 2025 IMD archive.
- 153,884 paired cell-days; 4,964 fixed complete cells. All 15 supported primary cities retain approved M12 footprints; primary Kochi unavailable and proxy separate.
- National area-weighted daily mean: real-time 9.458284, final 9.393058 mm/day; final minus real-time -0.065226 mm/day.
- National MAE 0.066825 mm; RMSE 0.080267 mm; Pearson 0.999770; Spearman 0.997984.
- National July aggregate relative change -0.6896%; daily area-mean F1 at 10 mm = 0.952381; no events at 25 mm, so F1 undefined.
- Maximum absolute cell-day revision 73.572992 mm; 541 paired cell-days exceed 10 mm (strictly).
- Mean primary top-20 overlap 99.33%. Equal-city mean raw revision MAE 0.011585 mm, mapped 0.019548 mm; amplified 10, reduced 4, equal 1. Mappings frozen, not refitted.

## Validation and limitations

Original local independent audit PASS: 383 protected files, 23 generated files, eight PNG decodes, raw-data reconstruction, city/proxy metrics, mapping and extreme ranks. Closure rechecks these bytes and both scientific script hashes; no independent numerical rerun or recomputation is claimed.

The first-issued July 2025 provisional vintage and physical accumulation-window equivalence remain undocumented. There are no independent IPED observations for July 2025; sensitivity is not accuracy or operational forecast validation. No causality or statistical significance is claimed. Raw data and historical results remain unchanged.

## Deliverables

- scripts/analyze_realtime_vs_final.py, scripts/validate_m15.py, scripts/finalize_m15.py.
- results/m15: 23 audited files (including eight figures and paired-support NPZ).
- docs/m15: methodology, provenance, independent audit, closure validation, assignment traceability and report hashes.
- reports: approved integrated Word and PDF reports (34 pages in exported PDF; 12 chapters, 14 figures and 20 tables).
- M14 baseline commit: a30d3f3e05b19025a7ca03e5c15d4d861bad8498
- Final intended checkpoint: m15-complete (annotated; final commit and remote verified by closure batch).

No further project milestone is scheduled.
