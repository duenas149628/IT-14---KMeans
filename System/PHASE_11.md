# CourseLens | Phase 11 verification

## Decision and scope

College students use one completed course to choose a study habit for their next course. The model describes similarities across enrollments. It does not predict grades or establish that following a suggestion will improve them.

Tested on Windows with Python 3.13, Laragon MySQL 8.4 and Edge. Run 2 is the reference OULAD model for these checks. The browser tests used a temporary local server and one database transaction. All test rows were rolled back. Existing saved runs and assessments were preserved.

## Evidence by group rubric criterion

| Criterion | Evidence and demonstration |
|---|---|
| Business question and data (8) | Open Overview and the dataset citation. Explain one row per course enrollment and the exclusion of 7,057 enrollments without scored coursework. Show the training input summary, original distributions and correlation heatmap. |
| Fitting and evaluation (16) | Demonstrate Train model on the prepared dataset with admin access. Show K = 2 through 8, compare both views in Model evaluation, and switch between group means. Explain why scaling matters, what PC1 measures, and why overlap limits interpretation. |
| Workflow (8) | Try a CSV missing resource_clicks. Show the correction and select the prepared file. Training can take several minutes. Identify the saved run number and check the same number above the KPIs. |
| Dashboard (16) | Change the group and the indicator range. Check six cards, active days histogram, PCA scatter, sizes and mean comparison. Enter minimum score 101 to show an empty selection. Clear limits and Reset. Model evaluation remains fixed. |
| Insights (12) | Compare Punctual but incomplete with Missed and late work. Connect each measured difference to a concrete next step. Avoid treating a cluster as a grade. |

### Results checked

- All 28 unittest cases passed. Coverage includes invalid CSV input, outcome exclusion, PCA, nearest group assignment, evaluation, rule metrics, sessions, password changes and owner-only history.
- All 25,536 original rows matched the model snapshot. PCA reached 97.27% with five components. The first two explain 59.30%, so the sampled plot is a partial view. PC1 correlates most with active days (about 0.884).
- Recomputed all 14 silhouette scores in the same six standardized dimensions and compared inertia within each fit space. K = 5 peaked at 0.28618 with PCA and 0.28606 without. The small difference gives little evidence of better separation with PCA. The elbow is gradual. About 4.48% of records in the PCA solution have negative silhouettes.
- Apriori and FP-Growth returned matching frequent patterns and rules. Direct counts verified support, confidence and lift for 109 rules. A rule with one or two conditions can describe co-occurrence only.
- Browser tests checked totals for all groups combined and each group separately against the CSV. The 28-day filter updated the histogram. A score minimum of 101 cleared the display. Reset restored it. The full-run scores stayed fixed. Edge at 390 pixels showed no page-level overflow.
- A guest estimated 48 days and 480 clicks, registered, saved a report, and opened history. The report showed 8/10 complete and 6/8 on time. Downloaded HTML preserved the advice and counts. Print styling hid navigation. Student training requests were refused. The admin test rejected a missing-column file and trained each miner through the upload form with a 180-row sample containing an excluded outcome column.

### Two examples for a presentation

- Punctual but incomplete averaged 26.88% completion, while 91.32% of submitted work was on time. A checklist of all required tasks addresses the missing work.
- Missed and late work averaged 17.70% on-time submission versus 68.65% overall. Try a reminder two days early and a personal deadline one day before submission.

## Repeat the checks

From System with Python 3.13 and local MySQL running, use python -m unittest. Run python verify_model.py for the full reference check. Run python verify_browser.py with Playwright 1.66.1 and installed Microsoft Edge for the isolated browser workflow. Both extra checks expect the original run 2 and the OULAD CSV. They are reference checks for this machine, separate from the portable unit suite.

## Remaining deliverables and scope

Phase 12 must reproduce the raw-to-prepared data and compare Colab output to the dashboard. The reference checks here use the prepared CSV and are not an independent reconstruction from the seven raw files. Include code, dependency list, data or access instructions, and the notebook. The implementation uses custom CSS instead of the Bootstrap listed in the proposal and adds FP-Growth alongside Apriori. Document those choices.

Phase 13 must cover the question, source, model, settings, evaluation, findings and recommendations in slides. Each member should demonstrate their own contribution (12), explain a technical choice and limitation (12), justify an action using a displayed number (8), and answer a follow-up independently (8). The application tests cannot determine those marks.

