"""Rebuild the study transcripts from the journal companion (Online Resource 2)."""

import argparse
from collections import Counter
import gzip
import io
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
COUNTS = {"access": 384, "inversion": 1152, "opening": 32, "reporting_bias": 192,
          "price_threshold": 768, "posterior_disclosure": 1344}


def transcripts(archive):
    studies = {"source_access", "inversion", "claude_advice", "reporting_bias",
               "price_threshold", "posterior_disclosure"}
    for name in sorted(archive.namelist()):
        path = PurePosixPath(name)
        if (len(path.parts) not in (4, 5) or path.parts[0] not in studies
                or path.parts[1:3] != ("collection", "runs") or path.suffix != ".json"):
            continue
        study = path.parts[0]
        if study == "claude_advice":
            study = path.stem.split("_")[1]
        elif study == "source_access":
            study = "access"
        rec = json.loads(archive.read(name))
        request, response = rec["request"], rec["response"]
        if "message" in response:
            assert response["done"] and response["done_reason"] != "length"
            answer = response["message"]["content"]
        else:
            assert response["stop_reason"] == "end_turn"
            answer, = [b["text"] for b in response["content"] if b["type"] == "text"]
        assert set(json.loads(answer)) == {"decision"}
        yield dict(study=study, model=request["model"], system=request.get("system"),
                   messages=[{"role": m["role"], "content": m["content"]} for m in request["messages"]],
                   reply=answer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("companion", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "transcripts.jsonl.gz")
    args = parser.parse_args()
    with ZipFile(args.companion) as archive:
        rows = list(transcripts(archive))
    assert Counter(row["study"] for row in rows) == COUNTS
    with args.out.open("wb") as file, gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as zipped:
        with io.TextIOWrapper(zipped, encoding="utf-8", newline="\n") as out:
            for row in rows:
                out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"Exported {len(rows)} transcripts.")


if __name__ == "__main__":
    main()
