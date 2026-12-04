# Step 1: read every PDF page by page and save the text with its page number.
import json
from pathlib import Path

import pymupdf

records = []
for pdf in sorted(Path("data").glob("*.pdf")):
    with pymupdf.open(pdf) as doc:
        for number, page in enumerate(doc, start=1):
            records.append({"doc": pdf.name, "page": number, "text": page.get_text()})
    print(pdf.name)

with open("pages.jsonl", "w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(records), "pages saved")
