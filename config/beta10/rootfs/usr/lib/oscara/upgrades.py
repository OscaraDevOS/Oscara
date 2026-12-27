"""Discover APT candidates and estimate storage without changing package state."""
from pathlib import Path
import os
import re
import shutil
from health import run,read

def locked():
    # Advisory check. APT/dpkg remain the sole owners of the actual locks.
    files=set()
    for name in ('/var/lib/dpkg/lock','/var/lib/dpkg/lock-frontend',
                 '/var/lib/apt/lists/lock','/var/cache/apt/archives/lock'):
        try:st=os.stat(name)
        except OSError:continue
        files.add((os.major(st.st_dev),os.minor(st.st_dev),st.st_ino))
    for row in read('/proc/locks').splitlines():
        for major,minor,inode in re.findall(r'([0-9a-f]+):([0-9a-f]+):(\d+)',row):
            if (int(major,16),int(minor,16),int(inode)) in files:return True
    return False

def candidates(text):
    for line in text.splitlines():
        match=re.match(r'^Inst (\S+)(?: \[([^]]+)\])? \((\S+) (.*)\)$',line)
        if match:
            name,old,new,origin=match.groups()
            yield name,old or 'New',new,'Security' if 'security' in origin.lower() else 'General'

def preview():
    if locked():raise RuntimeError('Another package operation is running. Wait for it to finish.')
    issues=run('dpkg','--audit')
    if issues:return 'Interrupted or incomplete packages\n'+issues+'\nOpen Recovery Center to review.'
    plan=run('apt-get','-s','--no-remove','upgrade',timeout=100)
    rows=list(candidates(plan))
    info={}
    names=[r[0] for r in rows]
    for i in range(0,len(names),80):
        block=names[i:i+80]
        desc=run('apt-cache','--no-all-versions','show',*block,timeout=60)
        for part in desc.split('\n\n'):
            fields=dict(s.split(': ',1) for s in part.splitlines() if ': ' in s and not s.startswith(' '))
            if 'Package' not in fields:continue
            key=fields['Package']
            info[key]=info[key+':'+fields.get('Architecture','')]=fields
    installed={}
    if names:
        for line in run('dpkg-query','-W','-f=${Package} ${Installed-Size}\\n').splitlines():
            pair=line.split()
            if len(pair)==2 and pair[1].isdigit():installed[pair[0]]=int(pair[1])
    details=[]
    download=space=0
    known=True
    for name,old,new,kind in rows:
        fields=info.get(name,{})
        if fields.get('Version')!=new or 'Size' not in fields or 'Installed-Size' not in fields:
            known=False
        else:
            download+=int(fields['Size'])
            space+=int(fields['Installed-Size'])-installed.get(name.split(':')[0],0)
        details.append(f'{kind}   {name}   {old} → {new}\n{fields.get("Description-en",fields.get("Description","See APT details"))}')
    index=any(Path('/var/lib/apt/lists').glob('*Packages*'))
    message=f'{len(rows)} proposed changes from local indexes. Refresh before installing.' if index else 'No package indexes found. Refresh first.'
    estimate=f'{download/1048576:.1f} MiB archives • {space/1024:+.1f} MiB installed change' if known and index else 'Size estimate unavailable'
    free=shutil.disk_usage('/').free/1073741824
    reboot='Restart required' if Path('/run/reboot-required').exists() else 'No restart flag reported'
    summary=next((s for s in plan.splitlines() if ' upgraded,' in s),'')
    return f'{message}\n{summary}\n{estimate} • {free:.1f} GiB free on /\n{reboot}\n\n'+'\n\n'.join(details)

# This helper stays unprivileged. Only fixed APT/dpkg invocations use sudo.
# Leave stdin/stdout on a real terminal so APT and dpkg can ask questions.
import json
import subprocess
import sys
import tempfile
import time

def steps(kind):
    apt=['sudo','/usr/bin/apt-get','-o','APT::Status-Fd=2']
    refresh=apt+['update','--error-on=any']
    return {
        'refresh':[refresh],
        'upgrade':[refresh,apt+['--no-remove','upgrade']],
        'repair':[['sudo','/usr/bin/dpkg','--configure','-a'],
                  apt+['--no-remove','--fix-broken','install']]
    }[kind]

def progress(line):
    fields=line.rstrip().split(':',3)
    if len(fields)!=4 or fields[0] not in ('dlstatus','pmstatus'):
        return None
    try:value=float(fields[2])
    except ValueError:return None
    if not 0<=value<=100:return None
    return ('Download' if fields[0]=='dlstatus' else 'Install',value,fields[3][:180])

def terminal_job(kind,folder):
    def send(event):
        tmp=folder/'next'
        tmp.write_text(json.dumps(event))
        tmp.replace(folder/'event')
    if os.geteuid()==0:raise RuntimeError('Run the window as your regular user.')
    if kind!='refresh' and 'boot=live' in read('/proc/cmdline').split():
        raise RuntimeError('Persistent changes require an installed system.')
    for command in steps(kind):
        if locked():
            send(['failed',None,'Another package operation is active.'])
            return 1
        send(['review',None,'Review the terminal for prompts and package changes.'])
        if 'dpkg' in Path(command[1]).name:
            result=subprocess.call(command)
        else:
            with subprocess.Popen(command,stderr=subprocess.PIPE) as child:
                # Forward prompts even when there is no trailing newline.
                pending=b''
                while chunk:=child.stderr.read1(4096):
                    sys.stderr.buffer.write(chunk)
                    sys.stderr.flush()
                    lines=(pending+chunk).split(b'\n')
                    pending=lines.pop()[-4096:]
                    for line in lines:
                        event=progress(line.decode(errors='replace'))
                        if event:send(event)
                result=child.wait()
        if result:
            send(['failed',None,f'Operation stopped (exit {result}). Review the terminal and package audit.'])
            return result
    send(['done',None,'Completed'])
    return 0

def transaction(kind,terminal,notify):
    steps(kind)  # validate before creating any files
    with tempfile.TemporaryDirectory(prefix='oscara-apt-') as folder:
        child=terminal('Oscara • '+kind,'/usr/bin/python3',str(Path(__file__).resolve()),kind,folder)
        last=None
        while True:
            raw=read(Path(folder)/'event')
            if raw and raw!=last:
                last=raw
                phase,value,detail=json.loads(raw)
                if phase=='failed':raise RuntimeError(detail)
                if phase=='done':return
                notify(phase,value,detail)
            if child.poll() is not None:
                if read(Path(folder)/'event')!=last and read(Path(folder)/'event'):continue
                raise RuntimeError('Terminal closed without confirming success. Review package integrity in Recovery Center.')
            time.sleep(.25)

if __name__=='__main__':
    sys.exit(terminal_job(sys.argv[1],Path(sys.argv[2])))
