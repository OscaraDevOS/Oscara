#!/bin/sh
exec >/dev/ttyS0 2>&1
cat /etc/oscara-release
sleep 30
python3 - <<'PY'
import time
from pathlib import Path
def cpu():
 v=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
 return sum(v),sum(v[3:5])
a,b=cpu()
time.sleep(30)
c,d=cpu()
mem={i.split(':')[0]:int(i.split()[1]) for i in Path('/proc/meminfo').read_text().splitlines() if 'kB' in i}
print('CPU %.2f%%, RAM %d/%d MiB' % (100*(1-(d-b)/(c-a)),(mem['MemTotal']-mem['MemAvailable'])//1024,mem['MemTotal']//1024))
PY
systemd-analyze time
systemctl --failed --no-pager
systemctl is-active NetworkManager
nmcli -t dev status
dpkg --audit
apt-get -s check
export XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus DISPLAY=:0 XAUTHORITY=/home/oscara/.Xauthority
user(){ runuser -u oscara -- "$@"; }
user wpctl get-volume @DEFAULT_AUDIO_SINK@
user gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications --method org.freedesktop.Notifications.Notify Oscara 0 '' 'Oscara test' 'Review' '[]' '{}' 2000
if test -x /usr/bin/oscara-themes; then
 for t in classic dorfic aquatic eco midnight classic; do
  user /usr/bin/oscara-themes "$t" && user xfconf-query -c xsettings -p /Net/ThemeName
 done
 user /usr/bin/oscarafetch | head -20
 user /usr/bin/oscara-themes &
 sleep 6
fi
echo PROBE-END
