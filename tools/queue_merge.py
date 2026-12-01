"""Save a workflow's queue.json changes on top of the newest queue.json, item by item, so two workflows that change
the queue at the same time never lose each other's work (a text rebase of queue.json can conflict, and a lost
"published" mark could post a Story twice).
Usage: python tools/queue_merge.py <base.json> <ours.json> <queue.json>
  base  = queue.json as this run found it, ours = queue.json after this run, queue = the newest queue.json (rewritten).
Every item this run changed or added is written into the newest queue (only the fields it changed); items this run
removed are removed. Everything else in the newest queue stays as it is."""
import json, sys
from pathlib import Path


def merge(base: dict, ours: dict, theirs: dict) -> dict:
    b = {i["id"]: i for i in base["items"]}
    o = {i["id"]: i for i in ours["items"]}
    out = theirs["items"]; pos = {i["id"]: k for k, i in enumerate(out)}
    added = False
    for iid, item in o.items():
        old = b.get(iid)
        if old == item: continue
        if iid not in pos:   # new in this run (or not in the newest queue any more): add it
            out.append(item); pos[iid] = len(out) - 1; added = True; continue
        cur = out[pos[iid]]
        if old is None: cur.update(item); continue
        for k, v in item.items():
            if old.get(k) != v: cur[k] = v
        for k in old:
            if k not in item: cur.pop(k, None)
    gone = {iid for iid in b if iid not in o}
    if gone: out[:] = [i for i in out if i["id"] not in gone]
    if added: out.sort(key=lambda i: (i["date"], i["time"], i["id"]))
    return theirs


def main():
    base, ours, theirs = (json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:4])
    Path(sys.argv[3]).write_text(json.dumps(merge(base, ours, theirs), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
