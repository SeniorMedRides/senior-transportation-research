#!/usr/bin/env python3
"""v1.0.1 (Boise county-coverage erratum, December 2026). Compares a regenerated joint_estimates.csv with the bundled
Version 1.0.1 file. PASS only if the two files are byte-identical after the single corrected Boise label is replaced by
the Version 1.0 label, and every other cell of every row is identical. Prints IDENTICAL-EXCEPT-BOISE-LABEL on success.
Usage: python3 check_label_only.py REGENERATED.csv BUNDLED.csv"""
import csv, io, sys
OLD = 'Boise PUMA region (Ada, Canyon PUMAs; also covers parts of Gem, Owyhee, Payette, Washington counties)'
NEW = 'Boise PUMA region (six whole counties: Ada, Canyon, Gem, Owyhee, Payette, Washington)'
regen, bundled = (open(p, 'rb').read() for p in sys.argv[1:3])
ok = regen.count(NEW.encode()) == 1 and bundled.count(OLD.encode()) == 1 and regen.count(OLD.encode()) == 0
ok = ok and regen.replace(NEW.encode(), OLD.encode()) == bundled
ra, rb = (list(csv.DictReader(io.StringIO(b.decode()))) for b in (regen, bundled))
diffs = [(x['area_id'], k) for x, y in zip(ra, rb) for k in x if x[k] != y.get(k)]
ok = ok and len(ra) == len(rb) and diffs == [('boise', 'area')]
print(('IDENTICAL-EXCEPT-BOISE-LABEL ' if ok else 'DIFFERENT ') + sys.argv[1].rsplit('/', 1)[-1] + ' cells differing: ' + repr(diffs))
sys.exit(0 if ok else 1)
