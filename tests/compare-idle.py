#!/usr/bin/python3
"""Show every original probe reading before summarizing repeated boots."""
import re
from pathlib import Path
from statistics import median
from sys import argv

if len(argv) < 2:
    raise SystemExit('Supply serial logs from separate boots of one image.')
samples = []
images = set()
files = set()
for name in argv[1:]:
    path = Path(name)
    identity = (path.stat().st_dev, path.stat().st_ino)
    if identity in files:
        raise SystemExit('Each sample needs a separate log.')
    files.add(identity)
    log = path.read_text(errors='replace')
    version = re.search(r'^VERSION="([^"]+)"$', log, re.M)
    if not version:
        raise SystemExit(f'{name} has no Oscara version')
    images.add(version[1])
    if len(images) > 1:
        raise SystemExit('Use one Oscara version per comparison.')
    matches = re.findall(r'^CPU ([\d.]+)%, RAM (\d+)/(\d+) MiB$', log, re.M)
    if len(matches) != 1 or log.count('PROBE-END') != 1:
        raise SystemExit(f'{name} needs one complete probe')
    cpu, used, total = matches[0]
    samples.append((float(cpu), int(used), int(total)))
    print(f'{name}  {used}/{total} MiB  {cpu}% CPU')
if len({s[2] for s in samples}) != 1:
    raise SystemExit('Different usable RAM. Compare like configurations separately.')
if len(samples) < 3:
    raise SystemExit('At least three independent cold boots are required for a median.')
for label, series in zip(('CPU (%)', 'RAM (MiB)'), zip(*samples)):
    print(f'{label}  range {min(series)} to {max(series)}  median {median(series)}')
