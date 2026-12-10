# SkyMap: What Maps Don't Show About Neighborhood Investment

**Can aerial photos show where a city invests?** SkyMap trains a land-cover segmentation model and applies it to neighborhoods (*colonias*) of Hermosillo, Mexico, in 2019 and 2025, then compares what it sees with CONAPO's official marginalization index.

**▶ [Try the interactive demo](https://dianaolig8.github.io/skymap/)**: pick a colonia, drag between 2019 and 2025 and overlay the model's land cover.

![Proyecto Colonia Altares: 2019 photo, 2025 photo, and 2025 with the model's land-cover mask](docs/assets/hero.jpg)
<sub>Proyecto Colonia Altares, a peripheral colonia with "very high" marginalization: new streets and houses between 2019 and 2025. Red = buildings, grey = developed, white = roads, dark green = trees, bright green = rangeland. Imagery: Esri, Maxar, Earthstar Geographics.</sub>

## Why

Investment in paving, housing and green space is uneven across colonias, but neighborhood-level data is expensive and infrequent (censuses, surveys). Aerial imagery is updated often and covers every colonia. SkyMap is a first step toward measuring **visible** investment from above and, later, checking it against **reported** public investment.

## What I did

| Step | What | Key result |
|---|---|---|
| 1. Data | OpenEarthMap (Xia et al., 2023), 8 land-cover classes; built my own test set of **10 held-out cities** | 2,687 usable images, 75 regions |
| 2. Model | U-Net + ImageNet-pretrained ResNet-34 (PyTorch, `segmentation-models-pytorch`) | best val mIoU 0.599 |
| 3. Evaluation | per-class IoU, confusion matrix, per-city results, best/worst cases | **test mIoU 0.562**; buildings 0.72, roads 0.55 |
| 4. Experiments | pretrained vs. from scratch; class-weighted loss | pretraining +0.16 mIoU; weighting lifts bare land 0.22 → 0.33 |
| 5. Application | 15 random colonias (3 per CONAPO grade), Esri imagery at ~0.3 m, 2019 vs. 2025 | see findings |

## Findings (exploratory, n = 15)

- **The model transfers to an unseen desert city** for buildings, roads and trees, but reads Hermosillo's bare ground as rangeland, so bare land is not interpreted.
- **Built cover is higher in less marginalized colonias** (Spearman ρ = 0.32, not significant), with growth concentrated at the urban edge rather than along the marginalization gradient.
- **Tree and scrub cover grew more in more marginalized colonias** (ρ = −0.58, p = 0.02): mostly native mesquite at the desert edge, not parks.
- The 2019 and 2025 images differ in season and sharpness, so built change is measured **relative to the typical colonia** (median shift −4.9 points).

## Repository

```
notebooks/skymap.ipynb    full pipeline: data → training → evaluation → experiments → Hermosillo
scripts/export_demo.py    notebook cell that exports images + stats for the demo
scripts/build_page.py     inlines the data into the demo page
docs/                     the demo (GitHub Pages): index.html, data/, img/
```

## Run it

The easiest way is **[the notebook on Kaggle](https://www.kaggle.com/code/dianaolivn/skymap)** (GPU T4, about 10 minutes, no training needed). Attach these datasets:
- [`skymap-models`](https://www.kaggle.com/datasets/dianaolivn/skymap-models): trained weights
- [`hermosillo-conapo`](https://www.kaggle.com/datasets/dianaolivn/hermosillo-conapo): colonia boundaries + CONAPO 2020 index
- OpenEarthMap downloads automatically from [Zenodo](https://zenodo.org/records/7223446) if not attached

Set `TRAIN = True` to retrain (about 42 min per model on a T4). To run locally, put the datasets in `./data`; see the "How to run" cell at the top of the notebook.

To update the demo: run `scripts/export_demo.py` as the last notebook cell, unzip `skymap_demo.zip` into `docs/`, then run `python scripts/build_page.py`.

## Limitations and ethics

- 15 colonias and one city: the results are a proof of concept, not evidence.
- Land cover is a proxy: more buildings is not the same as better services, and trees in Hermosillo are often natural scrub.
- Esri World Imagery is shown for non-commercial, educational purposes with attribution.
- Colonia-level results could be misread as judgments about the people who live there. The goal is to hold **investment** to account, not neighborhoods.

## Next

Cross-check visible change with **reported public investment by colonia** (ASF audits of FAIS municipal funds, Hermosillo's participatory budget, co-financed paving), using yearly imagery around each reported project. That needs new classes: paved vs. unpaved roads and parks vs. natural vegetation.

## Credits

- Training data: OpenEarthMap, Xia et al., WACV 2023
- Marginalization: CONAPO, *Índice de marginación por colonia 2020*
- Imagery: Esri World Imagery and World Imagery Wayback (Esri, Maxar, Earthstar Geographics, and the GIS User Community)
- Built by Diana Oliván Gutiérrez for MGSC 673 (Intro to AI & Deep Learning), McGill MMA, Fall 2026

## License

[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): free to use and adapt for non-commercial purposes with attribution.
