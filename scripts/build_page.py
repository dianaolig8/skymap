"""Inline docs/data/colonias.json into the page template -> docs/index.html."""
import json
from pathlib import Path
root = Path(__file__).resolve().parent.parent
data = json.loads((root / "docs/data/colonias.json").read_text(encoding="utf-8"))
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = (root / "scripts/index.template.html").read_text(encoding="utf-8").replace("__DATA__", blob)
(root / "docs/index.html").write_text(html, encoding="utf-8")
print("wrote docs/index.html", len(html) // 1024, "KB")
