# M14 final validation

## Evidence
Project owner supplied the successful local independent audit output, reproduced
in independent_audit_transcript.txt. The audit independently reconstructed
calibration knots, daily corrected values, all seasonal metrics, quantiles,
occurrence and tail diagnostics, and matched-support summaries. A nonnumeric
sentinel substituted for evaluation IPED in temporary copies reproduced all
model and correction-only hashes. Original sources were not altered.

- Historical M13 checkpoint: eb8d98a62c7712008bfeccbc455b2799c79b4ded.
- Historical baseline: 286/286 SHA256 inputs passed before authorized documentation updates.
- 66/66 generated result files and source/script provenance passed before visual revision.
- Primary 15 models plus one separate Kochi proxy model; unsupported primary Kochi remained NaN.
- Primary tail extrapolation days: 2; separate proxy: 0.
- All 12 original PNGs decoded; all 12 supplied images visually reviewed.
- Reviewed replacement for Kochi proxy mapping panel matches mapping axes and limits
  and explicitly labels unit-slope tail extension. Candidate decoded successfully.
- Original PNG and original result checksum manifest preserved. Only one of 66 result
  hashes changes; all 65 other result files retain original audited hashes.
- README.md and PROGRESS.md are the two authorized historical documentation updates.
  All other 284 historical input hashes are checked again after finalization.
- Independent audit was run on the real Windows data by the project owner;
  the final visual correction changes no scientific values, fitted parameters, or dates.

See visual_revision.json and pre_visual_generated_output_sha256.json for provenance.
The final generated_output_sha256.json records the final 66-file result inventory.
Git closure remains a separate user-executed commit, annotated tag and push.
