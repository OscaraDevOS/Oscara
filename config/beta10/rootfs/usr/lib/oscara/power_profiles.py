"""No daemon. Honor the active profile service or a kernel platform selector."""
import os
from pathlib import Path
import shutil
import subprocess

BASE=Path('/sys/firmware/acpi')
LABELS={'power-saver':'Power Saver','balanced':'Balanced','performance':'Performance'}
PROVIDERS=['power-profiles-daemon','tlp','tuned','auto-cpufreq','system76-power']

def provider():
    for name in PROVIDERS:
        r=subprocess.run(['/usr/bin/systemctl','is-active',name+'.service'],
                         capture_output=True,text=True,timeout=5)
        if r.stdout.strip()=='active':return name
        if r.returncode not in (0,3,4):raise RuntimeError('Unable to check active power services.')
    return None

def choices():
    offered=(BASE/'platform_profile_choices').read_text().split()
    aliases={'power-saver':['low-power','quiet','cool'],'balanced':['balanced'],
             'performance':['performance']}
    return {key:next(v for v in values if v in offered)
            for key,values in aliases.items() if any(v in offered for v in values)}

def state():
    service=provider()
    if service=='power-profiles-daemon' and shutil.which('powerprofilesctl'):
        profiles=subprocess.check_output(['powerprofilesctl','list'],text=True,timeout=5)
        current=subprocess.check_output(['powerprofilesctl','get'],text=True,timeout=5).strip()
        return current,{k:['powerprofilesctl','set',k] for k in LABELS if k+':' in profiles}
    if service:return 'Managed by '+service,{}
    if (BASE/'platform_profile_choices').is_file():
        return (BASE/'platform_profile').read_text().strip(),{
            k:['pkexec','/usr/bin/python3','-I','/usr/lib/oscara/power_profiles.py',k] for k in choices()}
    return 'No profile backend. Xfce sleep and power settings remain available.',{}

if __name__=='__main__':
    import sys
    if os.geteuid()!=0 or len(sys.argv)!=2 or provider() is not None:
        sys.exit('Profile unavailable or managed elsewhere.')
    selected=choices().get(sys.argv[1])
    if not selected:sys.exit('Unsupported profile.')
    (BASE/'platform_profile').write_text(selected+'\n')

def automatic():
    if provider()!='power-profiles-daemon' or not shutil.which('powerprofilesctl'):return None
    result=subprocess.run(['powerprofilesctl','query-battery-aware'],capture_output=True,text=True,timeout=5)
    val=result.stdout.strip().rsplit(':',1)[-1].strip().lower()
    if result.returncode or val not in ('true','false'):return None
    return val=='true'

def set_automatic(enabled):
    if automatic() is None:raise RuntimeError('Battery-aware mode is unavailable.')
    subprocess.run(['powerprofilesctl','configure-battery-aware','--enable' if enabled else '--disable'],
                   capture_output=True,text=True,timeout=60,check=True)
    if automatic()!=enabled:raise RuntimeError('Power service did not confirm the change.')
