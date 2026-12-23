"""On-demand per-user Flatpak downloads for Oscara Game Center and Bridge."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request

import core

STEAM = 'com.valvesoftware.Steam'
PRISM = 'org.prismlauncher.PrismLauncher'
GAMES = (core.SOBER, STEAM, PRISM)
# Name, disclosure, exact SHA-256 of the HTTPS Flathub reference.
CATALOG = {
    core.SOBER: ('Sober', 'Experimental Roblox compatibility. No official Linux support.',
                 'd16c4f1ae3e87a9278bd87d5e531579fb5f81c668256cc755d9c98694b145395'),
    STEAM: ('Steam', 'Community Flatpak of the Valve client. Steam account required.',
            '766728a8134acfbb56fe5e26187818e6f39937c137cf9e19ffbea75077ad0bfb'),
    PRISM: ('Minecraft Java · Prism Launcher', 'Third-party launcher. Sign in with a Microsoft account that owns Java Edition.',
            '7d509c6b37249dd1cb49052a0678993158810e9975fc3a243e50c9ec49c7e903'),
    'org.libreoffice.LibreOffice': ('LibreOffice', 'Documents, spreadsheets and presentations.',
                                    '00754ceef4659750a64c41e88eac040d739608d0ae6587f02d0b8025736349f4'),
    'org.gimp.GIMP': ('GIMP', 'Edit photos and create artwork.',
                      '720d7661f36777d1e91bb439ed6f201d297e9dc32f8000612f4efafa2edf88f7'),
    'org.videolan.VLC': ('VLC', 'Play local video and audio.',
                         'ce6cc1de687db10145977240e987e3fbc6d5551deb6eab0c53dbc3b1ea96cc40'),
}


def valid(key):
    if len(key)>255 or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*(?:[.][A-Za-z_][A-Za-z0-9_-]*){2,}',key):
        raise ValueError('Invalid Flatpak application ID')
    return key


def installed():
    if not shutil.which('flatpak'):
        return {}
    result = subprocess.run(['flatpak','list','--user','--app','--columns=application,name'],
                            text=True,capture_output=True,timeout=10,env=dict(os.environ,LC_ALL='C.UTF-8'))
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Unable to list Flatpak apps.')
    apps = {}
    for line in result.stdout.splitlines():
        key, _, name = line.partition('\t')
        try:
            apps[valid(key.strip())] = name.strip() or key
        except ValueError:
            continue
    return apps


def install(key):
    title, notice, digest = CATALOG[key]
    if os.geteuid() == 0:
        raise RuntimeError('Run this from your regular desktop account.')
    print(title, notice, sep='\n')
    if not shutil.which('flatpak'):
        if input('Install Flatpak from Debian first? This requires administrator access. [y/N] ').lower() != 'y':
            return 1
        subprocess.run(['sudo','apt-get','update','--error-on=any'],check=True)
        subprocess.run(['sudo','apt-get','install','flatpak'],check=True)
    url = 'https://dl.flathub.org/repo/appstream/'+key+'.flatpakref'
    with urllib.request.urlopen(url,timeout=30) as response:
        data = response.read(65537)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Flathub reference changed. Installation stopped. Check for an Oscara update.')
    with tempfile.NamedTemporaryFile(suffix='.flatpakref') as ref:
        ref.write(data)
        ref.flush()
        return subprocess.call(['flatpak','install','--user','--from',ref.name])


def settings(key):
    return core.CONFIG/('bridge.json' if key==core.SOBER else 'bridge/'+valid(key)+'.json')


def permissions(key):
    path = settings(key)
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError:
        data = {}
    except (ValueError,OSError) as exc:
        raise ValueError('Cannot read permission settings. Review Bridge preferences.') from exc
    if not isinstance(data,dict) or any(type(value) is not bool for value in data.values()):
        raise ValueError('Invalid Bridge settings. Review permission preferences.')
    return {name:data.get(name,True) for name in ('network','audio','gpu')}


def arguments(key):
    options = permissions(key)
    if key == core.SOBER:
        return core.bridge_args(options)
    args = ['flatpak','run','--user']
    if not options['network']: args.append('--unshare=network')
    if not options['audio']: args.append('--nosocket=pulseaudio')
    if not options['gpu']: args.extend(['--nodevice=all','--env=LIBGL_ALWAYS_SOFTWARE=1'])
    return args+[valid(key)]
