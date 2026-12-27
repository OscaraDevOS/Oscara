#!/bin/sh
# Separate instrumented QEMU test, not the short benchmark. The repeated
# process reads contribute to the CPU time reported here.
set -eu
exec >/dev/ttyS0 2>&1
cat /etc/oscara-release
sleep 30
python3 -u - <<'PY'
import time
from pathlib import Path

def cpu():
    states = [int(x) for x in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
    return sum(states), sum(states[3:5])

def tasks():
    sample = {}
    for path in Path('/proc').glob('[0-9]*/stat'):
        try:
            raw = path.read_text()
            comm, fields = raw.rsplit(')',1)
            fields = fields.split()
            # After PID and comm, utime and stime are offsets 11 and 12.
            key = (path.parent.name,fields[19],comm.split('(',1)[1])
            sample[key] = int(fields[11])+int(fields[12])
        except (OSError, UnicodeError, ValueError, IndexError):
            continue
    return sample

def used():
    mem = {s.split(':')[0]:int(s.split()[1]) for s in Path('/proc/meminfo').read_text().splitlines() if 'kB' in s}
    return (mem['MemTotal']-mem['MemAvailable'])//1024

prev = tasks()
total0, idle0 = total, idle = cpu()
for number in range(1,11):
    time.sleep(30)
    next_total, next_idle = cpu()
    busy = next_total-total-next_idle+idle
    print(f'Window {number} CPU {100*busy/(next_total-total):.3f}% RAM {used()} MiB busy ticks {busy}')
    current = tasks()
    deltas = sorted(((v-prev[k],k[2]) for k,v in current.items() if k in prev and v>prev[k]),reverse=True)
    print('Surviving processes, ticks', deltas[:6])
    total,idle,prev = next_total,next_idle,current
print(f'Overall CPU {100*(1-(idle-idle0)/(total-total0)):.3f}%')
PY
echo PROBE-END
