# Freckle measurement tests

Code and summary results behind Section 5 of the full technical freckle report
(`reports/freckle-distributions-full.html`, PDF beside it). The full report is
kept here and is not published on the site. The published paper
(`site/freckle-distributions.html`) is a short summary of it for people who
build image generators. The figures made by these scripts for the full report
are in `figs/`. It is an independent re-implementation of
the report's method, written from the report's description alone. It is not the
PixlStash freckle code.

The photographs are not included. The four preset photographs are on
Wikimedia Commons (see the report's photograph credits).

## Layout

The scripts expect to sit in a folder of their own, with these folders beside
it in the same parent:

```
<parent>/
  <scripts>/                    these scripts; run them from here
  models/face_landmarker.task   MediaPipe face landmarker model
  up/<name>.jpg                 test photographs
  res/                          output JSON
  figs/                         output figures
```

Use Python 3.11 or newer. It needs
`mediapipe`, `opencv-python`, `numpy`, `scipy`, `scikit-image`,
`scikit-learn` and `matplotlib`.

## Scripts

| Script | What it does |
|---|---|
| `freckles.py` | The detector: landmarks, iris scale, skin mask and regions, top-hat detection, per-spot size, darkness and colour. `FRECKLE_REF=close` (default) is the re-implementation; `FRECKLE_REF=median` is the modified detector. `MIN_PX=0` turns off the pixel-size cut, as in the report. |
| `degr.py` | Measures one photograph at full size and reduced to faces 700, 500 and 350 px wide (Section 5.2). |
| `inject.py` | Plants 400 synthetic freckles per trial and measures what is recovered (Section 5.4). |
| `injan.py` | Prints recovery, size and darkness bias and the size–darkness correlation from `inject.py` output. |
| `clusterdat.py`, `cluster.py` | Detections without the pixel cut, and the size, colour and darkness comparison with the Gaussian mixture (Section 5.3). |
| `bunch.py` | Counts pairs of spots closer than 1.5 to 8 mm and compares them with random placements from the same density: per face part, and smoothed at 10 and 25 mm. Run with `FRECKLE_REF=median`; spots of 4 px and over only. |
| `sheet2.py` | Draws 30 random detections per size class as contrast-stretched crops for judging by eye. |
| `fig_*.py`, `figstyle.py` | The figures of Section 5 of the full report. `fig_harm.py` draws Figure 3 of the short paper: a freckle outline built from harmonics with the formula PixlStash uses. |
| `viz.py` | An overlay of regions and detections, for checking a face by eye. |

## Results

| File | Contents |
|---|---|
| `results/resolution_summary.json` | Density, median diameter and size–darkness correlation per face and face width, for both detectors. |
| `results/injection_summary.json` | Pooled recovery and bias of the planted freckles per resolution. |
| `results/regions_summary.json` | Density per face region relative to the whole face: median, minimum and maximum over the six faces. |
| `results/bunch_median_4.json` | Observed and simulated pair counts (mean and 95% range of 200 placements) per face, for `bunch.py`. |
| `results/audit_rows.json` | The 180 inspected detections: face, size class, judgement, melanin index, darkness, diameter in mm and in pixels. |
| `results/sheet_*_labels.json` | The judgements by crop number. Crops not listed were judged to be skin texture or pores. F = freckle, H = hair, O = unclear. |
