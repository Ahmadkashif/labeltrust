"""Turn the parquet file into small arrays, one group per task set. Usage: python -I extract.py data"""
import pathlib, sys

import numpy as np
import pyarrow.parquet as pq

data = pathlib.Path(sys.argv[1])
SEEN = 1_048_576      # labels at the head of the file that were looked at while scouting
t = pq.read_table(data / "annotation.parquet")
d = {c: t[c].to_numpy() for c in t.column_names}
first = {}
sets, at = np.unique(d["tasksetId"], return_index=True)
design = at < SEEN                                   # a task set that starts in the seen part is design
_, task = np.unique(d["taskId"], return_inverse=True)
order = np.argsort(d["tasksetId"], kind="stable")
np.savez(data / "labels.npz", set=d["tasksetId"][order].astype("int32"), task=task[order].astype("int32"), worker=d["workerId"][order].astype("int32"),
         answer=d["answer"][order].astype("int8"), truth=d["truth"][order].astype("int8"), kind=d["capability"][order].astype("int16"),
         design_sets=sets[design], test_sets=sets[~design])
print(len(sets), "task sets,", int(design.sum()), "design,", int((~design).sum()), "test")
