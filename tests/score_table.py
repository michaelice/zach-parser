"""Score the 80 source positions from the two-page scan against a reviewed reference."""
import argparse
import csv
import json
import re
from pathlib import Path
from bs4 import BeautifulSoup

parser = argparse.ArgumentParser()
parser.add_argument("result", type=Path)
parser.add_argument("reference", type=Path)
parser.add_argument("report", type=Path)
args = parser.parse_args()
chunks = json.loads(args.result.read_text())
table, = [c for c in chunks if c.get("page_idx") == [1, 2] and c["content_type"] == "TABLE"]
assert table["extra_data"]["row_pages"] == [1]*28 + [2]*12
tr = BeautifulSoup(table["content"], "html.parser").find_all("tr")
rows = [[c.get_text(strip=True) for c in r.find_all("td")] for r in tr[1:]]
assert len(rows) == 40 and all(len(r) == 6 for r in rows)
counts = [0, 0, 0]
with args.reference.open(encoding="utf-8-sig") as src, args.report.open("w", newline="", encoding="utf-8") as dst:
    out = csv.writer(dst, lineterminator="\n")
    out.writerow("source_page visual_row side expected_id expected_item expected_value parsed_id parsed_item parsed_value id_ok item_ok value_ok".split())
    refs = list(csv.DictReader(src))
    assert len(refs) == 80
    for r in refs:
        i = int(r["visual_row"])-1 + (28 if r["source_page"] == "7" else 0)
        j = 0 if r["side"] == "left" else 3
        expected = [r["expected_"+k] for k in ("id","item","value")]
        actual = rows[i][j:j+3]
        ok = [re.sub(r"\s+", "", a) == re.sub(r"\s+", "", b) for a, b in zip(expected, actual)]
        out.writerow([r["source_page"],r["visual_row"],r["side"],*expected,*actual,*ok])
        counts = [a+b for a,b in zip(counts,ok)]
print("Exact matches for ID, item and value:", *counts)
