#!/bin/sh
# Run as root in the isolated guest AFTER idle.sh. No changes to settings.
set -eu
exec >/dev/ttyS0 2>&1
echo MEMORY
cat /proc/cmdline
grep -E 'Anon|Shmem|Slab|MemAvailable' /proc/meminfo
du -ah /var/log/journal | tail -6
grep -iE 'glamor|outputclass|accelmethod|glx:' /var/log/Xorg.0.log | head -12
python3 - <<'PY'
from pathlib import Path
rows = []
for file in Path('/proc').glob('[0-9]*/smaps_rollup'):
    try:
        values = {line.split(':')[0]:int(line.split()[1])
                  for line in file.read_text().splitlines()[1:] if 'kB' in line}
        name = (file.parent/'comm').read_text().strip()
        anon = values['Pss_Anon']
        shared = values['Pss_Shmem']
        rows.append((anon+shared, anon, shared, values['Pss'], values['Rss'], name))
    except (OSError, KeyError):
        continue
print('Anon+Shmem Anon Shmem PSS RSS Name (KiB)')
for row in sorted(rows, reverse=True)[:40]:
    print(*row)
PY
systemd-analyze critical-chain --no-pager
systemctl --failed --no-pager
echo ENDMEM
exit
