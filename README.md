# Short-Form Drama Consumer Preferences and Platform Popularity

Data analysis portfolio project led by **Yufei Sun (孙宇飞)**. This repository compares publicly reported genre preferences with displayed popularity scores for short-form dramas. It includes the report, selected figures, structured inputs, and a self-contained numerical reproduction workflow.

**项目概览：** 结合CSM公开调查与红果六个完整上新日的作品记录，在统一题材分类下比较喜欢、自报常看、累计展示热度与单剧中位数，评估排序关联与稳定性。

## At a glance

| Item | Scope |
|---|---|
| Platform sample | 3,170 title records from six release dates: 20 and 22–26 November 2026 |
| Classification | Eight non-exclusive genres; 2,120 records identified in at least one genre; 1,050 retained as unidentified |
| Statistical methods | Spearman and Kendall correlations, 40,320 exact permutations, Holm correction, 20,000 release-date-stratified bootstrap resamples, and leave-one-date/genre-out checks |
| Tools | Python, NumPy, SciPy; optional pandas and matplotlib for figures |
| My role | Team lead; data preparation, statistical analysis, and reproducible workflow development |

## Key findings

- Survey liking and self-reported frequent-viewing rankings were closely aligned: Spearman rho = **0.976**.
- Frequent viewing versus aggregate platform popularity had rho = **0.357**; versus per-title median popularity, rho = **0.548**. Neither platform comparison received sufficient statistical support after Holm correction (adjusted p = 0.389 and 0.342).
- Aggregate popularity and typical-title performance answer different questions. Category size, classification evidence, and rank uncertainty matter when interpreting a genre's apparent performance.

The rank tests use eight genres as the comparison units, not 3,170 independent survey respondents. Platform popularity is a displayed score, not viewer counts or a forecast of commercial success. Resampling evaluates composition sensitivity within this observed sample.

## Selected figures

![Survey liking and self-reported viewing](figures/liking-and-viewing.png)

![Viewing rankings versus aggregate and median popularity](figures/viewing-and-popularity-ranks.png)

![Title distributions and bootstrap uncertainty](figures/distributions-and-bootstrap-intervals.png)

Chinese labels are retained from the report. Aggregate scores and per-title medians use different units and should be read separately.

## Report and reproduction

- [Research report, including method and classified-title appendices](reports/consumer-behavior-report.pdf)
- [Reproduction instructions in Chinese](reproduction/README.md)
- [Numerical analysis](reproduction/reproduce.py)
- [Fixed classification rules](reproduction/classification_rules.json)
- [Sources and attribution](DATA_SOURCES.md)

Use Python 3.12 and install the recorded dependencies, then run:

```bash
python -m pip install -r reproduction/requirements.txt
python reproduction/reproduce.py --verify
```

The workflow reclassifies the structured inputs, recomputes the statistics and bootstrap results, and compares nine output tables with the supplied references. Results are written under `reproduction/outputs/`. See the optional figure instructions in the reproduction README; their font configuration is Windows-specific. The numerical workflow does not require Stata, OCR, a database, screenshots, or private directories.

## Repository structure

```text
figures/           Selected report figures for quick review
reports/           Complete research report
reproduction/      Standalone code, structured inputs, rules, and reference tables
DATA_SOURCES.md    Sources, collection scope, and contributor attribution
```

## Contributors

Course research team: 孙宇飞 (team lead), 洪骏祺, 华一凡, 李张晟, 谢昊波. The report retains the original team credits. This portfolio repository is maintained by Yufei Sun; it does not imply that all team work was performed by one person. AI-assisted development and the project's validation process are documented in the project materials.

## Portfolio verification

The standalone project was rerun on **11 December 2026**. [Verification record](verification/portfolio-reproduction-2026-12-11.json) contains the matched table checks and runtime details. Original inputs were not modified.
