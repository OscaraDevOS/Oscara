"""Read-only collectors shared by Oscara devices, power and recovery."""
from pathlib import Path
import os
import re
import shutil
import subprocess
import json

def read(path):
    try:
        return Path(path).read_text(errors='replace').strip()
    except OSError:
        return ''

def run(*command,timeout=20):
    result=subprocess.run(command,env=dict(os.environ,LC_ALL='C',LANGUAGE='C'),
                          capture_output=True,text=True,errors='replace',timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or 'Command failed').strip()[-2400:])
    return result.stdout.strip()

def report(sections):
    out=[]
    for title,cmd in sections:
        try:
            output=run(*cmd,timeout=120)
        except (RuntimeError,OSError,subprocess.SubprocessError) as ex:
            output='Unavailable or failed • '+str(ex)
        out.append(title+'\n'+(output[-32000:] or 'No entries returned'))
    return '\n\n'.join(out)

def driver(node,ancestor=False):
    # PCI bridges and USB hosts often have a driver even if their child
    # adapter is unbound. Only follow parents for class-device aliases.
    for parent in ([node,*node.resolve().parents] if ancestor else [node]):
        if parent!=node and (parent/'vendor').exists() and read(parent/'class').startswith('0x06'):
            break
        link=parent/'driver'
        if link.is_symlink():
            return link.resolve().name
    return 'No binding reported'

VENDORS={'8086':'Intel','1002':'AMD','1022':'AMD','10de':'NVIDIA','10ec':'Realtek',
         '14e4':'Broadcom','168c':'Qualcomm','14c3':'MediaTek'}
CLASSES={'01':'Storage controller','02':'Network','03':'Graphics','04':'Audio / media',
         '06':'Bridge','0c':'Serial bus','0d':'Wireless'}

def devices(root=Path('/sys')):
    for node in sorted((root/'bus/pci/devices').glob('*')):
        vendor=read(node/'vendor')[2:].lower()
        device=read(node/'device')[2:]
        if vendor and device:
            category=CLASSES.get(read(node/'class')[2:4],'PCI')
            yield category, f'{VENDORS.get(vendor,"PCI")} {vendor}:{device}  {node.name}',driver(node)
    for node in sorted((root/'bus/usb/devices').glob('*')):
        vendor=read(node/'idVendor')
        if vendor:
            names={driver(i) for i in node.glob('*:*')}
            yield 'USB',f'{read(node/"product") or node.name}  {vendor}:{read(node/"idProduct")}',', '.join(sorted(names)) or 'No interface driver'
    for kind,pattern,title in [('net','*','Ethernet'),('bluetooth','hci*','Bluetooth'),
            ('sound','card[0-9]*','Audio'),('input','event*','Input'),('power_supply','*','Power')]:
        for n in sorted((root/'class'/kind).glob(pattern)):
            if kind=='net' and not (n/'device').exists():continue
            name=read(n/'device/name') or read(n/'id') or read(n/'type')
            label=title
            if kind=='net':
                label='Wi-Fi' if (n/'wireless').exists() or (n/'phy80211').exists() else 'Wired / network'
            if kind=='input' and 'touchpad' in name.lower():label='Touchpad'
            yield label,(n.name+'  '+name).strip(),driver(n/'device',True)

def battery(root=Path('/sys/class/power_supply')):
    output=[]
    for n in sorted(root.glob('*')):
        if read(n/'type')!='Battery':continue
        health='unavailable'
        for unit in ['energy','charge']:
            current,design=[read(n/(unit+field)) for field in ['_full','_full_design']]
            if current.isdigit() and design.isdigit() and int(design)>0:
                health=f'{100*int(current)/int(design):.1f}% of design capacity'
                break
        pct=read(n/'capacity')
        output.append(f'{n.name}   {pct+"%" if pct else "Unknown"}   {read(n/"status")}    Health {health}')
    return '\n'.join(output) or 'No battery detected.'

def firmware():
    try:
        log=run('journalctl','-b','-k','--no-pager','-n','6000','-o','cat')
        lines=[row for row in log.splitlines() if 'firmware' in row.lower() and
               re.search(r'missing|fail|error|not found|could not',row,re.I)]
        status='\n'.join(lines[-40:]) or ('No matching errors in readable entries.' if log and 'No entries' not in log else 'Kernel log unavailable. Check journal permissions.')
    except (OSError,RuntimeError,subprocess.SubprocessError) as exc:
        status=str(exc)
    return ('Firmware warnings from this boot • optional files may also appear\n'+status+
        '\n\n'+report([('Installed firmware packages',['dpkg-query','-W','firmware-*','*microcode']),
                         ('Loaded modules',['lsmod'])])+
        '\n\nOscara also supplies extracted Intel and AMD graphics firmware. Check the GPU and kernel version before adding another driver.')

def system():
    root=run('findmnt','-no','FSTYPE,SOURCE','/')
    cmdline=read('/proc/cmdline')
    unsafe=(not root or not cmdline or 'boot=live' in cmdline.split() or
            root.split()[0] in {'overlay','tmpfs','squashfs'} or os.path.ismount('/run/live/medium'))
    return root,('UEFI' if Path('/sys/firmware/efi').exists() else 'BIOS / legacy'),unsafe

def disk_info():
    lines=[report([('Storage and mounted filesystems',['lsblk','-o','NAME,TYPE,SIZE,FSTYPE,RO,MOUNTPOINTS']),
                   ('Free space',['df','-h','/','/home'])])]
    for n in Path('/sys/block').glob('*'):
        if not (n/'device').exists():continue
        summary=f'{n.name}  {read(n/"device/model")}  {read(n/"device/state")}'
        if shutil.which('smartctl'):
            summary+='\n'+report([('SMART',['smartctl','-H','/dev/'+n.name])])
        else:
            summary+='  • SMART status unavailable'
        lines.append(summary)
    return '\n'.join(lines)

def ventoy_targets():
    # A writable, already-mounted Ventoy data volume only. Never repartition or format.
    disks=json.loads(run('lsblk','--json','-o','NAME,TYPE,TRAN,LABEL,RO,MOUNTPOINTS,MAJ:MIN'))
    targets={}
    for disk in disks['blockdevices']:
        if disk.get('tran')!='usb' or disk.get('ro'): continue
        parts=disk.get('children',[])
        if not any(p.get('label')=='VTOYEFI' for p in parts):continue
        for p in parts:
            if p.get('label')!='Ventoy' or p.get('ro'):continue
            for mount in p.get('mountpoints',[]):
                if not mount:continue
                path=Path(mount)
                if path.is_mount() and path!=Path('/') and os.access(path,os.W_OK):
                    targets[path]=p['maj:min']
    return targets

def copy_media(source,folder,device,digest):
    import hashlib
    if not re.fullmatch('[0-9a-f]{64}',digest) or source.suffix.lower()!='.iso' or not source.is_file():
        raise ValueError('Choose a regular ISO and its expected SHA-256.')
    if ventoy_targets().get(folder)!=device:
        raise RuntimeError('The USB volume has changed.')
    fd=os.open(folder,os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY)
    try:
        dev=os.fstat(fd).st_dev
        if f'{os.major(dev)}:{os.minor(dev)}'!=device:
            raise RuntimeError('The USB volume has changed.')
        name=source.name
        from secrets import token_hex
        temp='.oscara-'+token_hex(8)+'.partial'
        with source.open('rb') as inp:
            out=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
            try:
                with os.fdopen(out,'wb') as dst:
                    shutil.copyfileobj(inp,dst,1024*1024)
                    dst.flush()
                    os.fsync(dst.fileno())
                with os.fdopen(os.open(temp,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd),'rb') as check:
                    if hashlib.file_digest(check,'sha256').hexdigest()!=digest:
                        raise ValueError('ISO hash mismatch. The temporary copy was discarded.')
                # Atomic no-replace rename also works on exFAT, which lacks hard links.
                import ctypes
                libc=ctypes.CDLL(None,use_errno=True)
                if libc.renameat2(fd,os.fsencode(temp),fd,os.fsencode(name),1):
                    raise OSError(os.strerror(ctypes.get_errno()))
                os.fsync(fd)
            finally:
                try:os.unlink(temp,dir_fd=fd)
                except FileNotFoundError:pass
    finally:
        os.close(fd)
    return 'Verified ISO copied. Eject the USB safely before unplugging.'

FIRMWARE={
    'firmware-iwlwifi':('iwlwifi-', 'intel/iwlwifi-'),
    'firmware-atheros':('ath10k/', 'ath11k/', 'ath12k/', 'ath9k_', 'qca/'),
    'firmware-brcm80211':('brcm/brcmfmac','brcm/bcm43'),
    'firmware-realtek':('rtlwifi/','rtl_nic/','rtl_bt/','rtw88/','rtw89/'),
    'firmware-mediatek':('mediatek/', 'mt76'),
    'firmware-amd-graphics':('amdgpu/','radeon/'),
    'firmware-intel-graphics':('i915/','xe/')
}

def missing_files(log,base=Path('/usr/lib/firmware')):
    candidates={}
    for line in log.splitlines():
        match=re.search(r'(?:firmware: failed to load |direct firmware load for |firmware file )([a-zA-Z0-9_./+-]+)',line,re.I)
        if not match or not re.search(r'\bfailed\b|not found|missing',line,re.I):continue
        name=match[1]
        if '..' in Path(name).parts or name.startswith('/'):continue
        if any((base/(name+suffix)).is_file() for suffix in ('','.xz','.zst','.gz')):continue
        package=next((pkg for pkg,prefixes in FIRMWARE.items() if name.lower().startswith(prefixes)),None)
        candidates[name]=package
    return candidates

def firmware_plan():
    log=run('journalctl','-b','-k','--no-pager','-o','cat')
    if not log or 'No entries' in log:raise RuntimeError('Kernel log unavailable. Check journal permissions.')
    missing=missing_files(log)
    lines=['Kernel requests for files still absent • optional versions may be listed.',
           'A newer or older revision may already work. Review the hardware ID before installing.']
    offers=[]
    for name,pkg in sorted(missing.items()):
        lines.append(name+'   →   '+(pkg or 'No verified package family'))
    for pkg in sorted(set(missing.values())-{None}):
        try:policy=run('apt-cache','policy',pkg)
        except RuntimeError:policy=''
        found=re.search(r'Candidate:\s+(\S+)',policy)
        version=found[1] if found else '(none)'
        lines.append(f'{pkg}    APT candidate {version}')
        if version!='(none)' and not re.search(r'Installed:\s+(?!\(none\))\S+',policy):
            offers.append(pkg)
    if not missing:lines.append('No missing files identified in readable kernel requests.')
    return '\n'.join(lines),offers

def restore_archive(source,destination):
    """Extract only into a new, private folder. Never replace existing files."""
    import tarfile
    import tempfile
    if not source.is_file() or not destination.is_dir():
        raise ValueError('Choose a backup file and a destination folder.')
    folder=Path(tempfile.mkdtemp(prefix='Oscara-restored-',dir=destination))
    try:
        with tarfile.open(source,'r:*') as archive:
            free=shutil.disk_usage(folder).free
            for item in archive:
                if item.name.startswith('/') or '..' in Path(item.name).parts:
                    raise ValueError('Unsafe path in backup.')
                if not (item.isfile() or item.isdir() or item.issym() or item.islnk()):
                    raise ValueError('Unsupported special file in backup.')
                free-=item.size
                if free<0:raise OSError('Not enough free space to restore this archive.')
                archive.extract(item,folder,filter='data')
    except BaseException:
        shutil.rmtree(folder)
        raise
    return 'Restored into a new folder. Review the contents before moving your files.\n'+str(folder)
