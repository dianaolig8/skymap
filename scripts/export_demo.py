# === Demo export: images + stats for the SkyMap web demo ===
# Run after the whole notebook (needs hmo, sample, store, store_old, ind, chg, OLD,
# model_weighted, download_colonia, download_colonia_from, predict_large, COLORS).
# Output: /kaggle/working/skymap_demo.zip  -> download it from the Output panel.
import json, re, shutil, unicodedata
from PIL import Image
from scipy.stats import spearmanr

DEMO = WORK_DIR / "skymap_demo"
IMG = DEMO / "img"
if DEMO.exists():
    shutil.rmtree(DEMO)
IMG.mkdir(parents=True)

MAX_SIDE = 1400                    # px; keeps the repo small (~15 MB total)
PERSONAL = ["Pitic", "Prados del Sol"]
GROUPS = {"built": [3, 4, 8], "tree": [5], "rangeland": [2], "bare": [1], "other": [6, 7]}
RGBA = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] + [255] for c in COLORS], dtype=np.uint8)
RGBA[0, 3] = 0                     # 'unknown' and outside the boundary -> transparent
MED = float(chg["Δ built"].median())   # typical (imagery) shift, as in 5.5

def norm(s):
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", norm(s)).strip("-")

def shares(photo, pred, inside):
    valid = inside & (photo.max(axis=2) > 10)
    c = np.bincount(pred[valid], minlength=9).astype(float); c[0] = 0
    return {k: round(float(c[v].sum() / c.sum() * 100), 1) for k, v in GROUPS.items()}

def save_pair(photo, pred, inside, stem):
    h, w = pred.shape
    s = min(1.0, MAX_SIDE / max(h, w))
    size = (max(1, round(w * s)), max(1, round(h * s)))
    Image.fromarray(photo).resize(size, Image.LANCZOS).save(IMG / f"{stem}_photo.jpg", quality=82)
    Image.fromarray(RGBA[np.where(inside, pred, 0)], "RGBA").resize(size, Image.NEAREST) \
         .save(IMG / f"{stem}_mask.png")

entries, rows, used = [], [], set()

def add(row, years, group):
    slug = slugify(row.COLONIA)
    while slug in used:
        slug += "-2"
    used.add(slug)
    e = {"slug": slug, "name": row.COLONIA, "group": group, "grade": row.GM_2020,
         "imn": round(float(row.IMN_2020), 3), "pop": int(row.POBTOT),
         "area_km2": round(float(row.area_km2), 3),
         "less_marginalized_than_pct": round(float((hmo.IMN_2020 < row.IMN_2020).mean() * 100)),
         "years": {}}
    for y, t in years.items():
        if t is None:
            continue
        photo, pred, inside = t
        save_pair(photo, pred, inside, f"{slug}_{y}")
        e["years"][y] = shares(photo, pred, inside)
    if {"2019", "2025"} <= e["years"].keys():
        e["delta_built_rel"] = round(e["years"]["2025"]["built"] - e["years"]["2019"]["built"] - MED, 1)
        e["delta_tree"] = round(e["years"]["2025"]["tree"] - e["years"]["2019"]["tree"], 1)
    entries.append(e); rows.append({"slug": slug, "geometry": row.geometry})
    print(f"{len(entries):2d} {row.COLONIA} ({group}): years {list(e['years'])}")

# 1) The 15 sampled colonias: reuse what Step 5 already computed
for i, row in sample.iterrows():
    add(row, {"2019": store_old.get(i), "2025": store[i]}, "sample")

# 2) Colonias I know (same row choice as try_colonia)
for name in PERSONAL:
    m = hmo[hmo.COLONIA.map(norm).str.contains(norm(name), regex=False)]
    exact = m[m.COLONIA.map(norm) == norm(name)]
    row = exact.iloc[0] if len(exact) else m.iloc[0]
    geom = gpd.GeoSeries([row.geometry], crs=4326).to_crs(3857).iloc[0]
    years = {}
    for y, fetch in [("2019", lambda g: download_colonia_from(g, OLD.url)), ("2025", download_colonia)]:
        try:
            photo, inside = fetch(geom)
            years[y] = (photo, predict_large(model_weighted, photo), inside)
        except Exception as ex:
            print(f"   {row.COLONIA} {y}: skipped ({ex.__class__.__name__})"); years[y] = None
    add(row, years, "personal")

# 3) Boundaries (for a map) + summary stats
gpd.GeoDataFrame(rows, crs=4326).assign(geometry=lambda d: d.geometry.simplify(2e-5)) \
   .to_file(DEMO / "boundaries.geojson", driver="GeoJSON")

rho = lambda x, y: [round(float(v), 3) for v in spearmanr(x, y)]
meta = {
    "title": "SkyMap: What Maps Don't Show About Neighborhood Investment",
    "city": "Hermosillo, Sonora", "n_colonias_city": int(len(hmo)),
    "model": "U-Net + ResNet-34 (ImageNet), class-weighted loss, trained on OpenEarthMap",
    "test_miou": round(float(globals().get("w_test_miou", 0.557)), 3),
    "baseline_test_miou": round(float(globals().get("test_miou", 0.562)), 3),
    "dates": {"2019": f"Esri Wayback release {int(OLD.release)} ({OLD.date:%Y-%m-%d})",
              "2025": "Esri World Imagery (current)"},
    "typical_built_shift_2019_2025": round(MED, 1),
    "spearman_vs_imn": {"built_2025": rho(ind.IMN_2020, ind["built %"]),
                        "tree_2025": rho(ind.IMN_2020, ind["tree %"]),
                        "delta_built_rel": rho(chg.IMN_2020, chg["Δ built"]),
                        "delta_tree": rho(chg.IMN_2020, chg["Δ tree"])},
    "legend": [{"id": i, "class": n, "color": c} for i, (n, c) in enumerate(zip(CLASSES, COLORS)) if i],
    "imagery_credit": "Imagery: Esri, Maxar, Earthstar Geographics, and the GIS User Community",
    "marginalization_source": "CONAPO, Índice de marginación por colonia 2020",
}
json.dump({"meta": meta, "colonias": entries}, open(DEMO / "colonias.json", "w"), ensure_ascii=False, indent=1)
pd.json_normalize(entries).to_csv(DEMO / "colonias.csv", index=False)

zip_path = shutil.make_archive(str(WORK_DIR / "skymap_demo"), "zip", DEMO)
mb = sum(f.stat().st_size for f in DEMO.rglob("*") if f.is_file()) / 1e6
print(f"\nSaved {len(entries)} colonias, {mb:.1f} MB -> {zip_path}")
