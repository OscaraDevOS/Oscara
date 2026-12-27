#!/bin/sh
exec >/dev/ttyS0 2>&1
echo QUIET
sleep 30
python3 -u - <<'PY'
import time

def cpu():
    with open('/proc/stat') as f:
        states = list(map(int, f.readline().split()[1:9]))
    return sum(states), sum(states[3:5])

def ram():
    with open('/proc/meminfo') as f:
        mem = {s.split(':')[0]:int(s.split()[1]) for s in f if 'kB' in s}
    return (mem['MemTotal']-mem['MemAvailable'])//1024

start, idle_start = total, idle = cpu()
for n in range(1,11):
    time.sleep(30)
    current, free = cpu()
    busy = current-total-free+idle
    print(f'Quiet {n} CPU {100*busy/(current-total):.3f}% RAM {ram()} MiB busy ticks {busy}')
    total,idle = current, free
print(f'Quiet mean CPU {100*(1-(idle-idle_start)/(total-start)):.3f}%')
PY
echo QUIET-END
exit
