"""Offline tests of the actual remastered application files.

Run on the build host with an extracted image root. No guest root privileges.
"""
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root/'usr/lib/oscara'))
import core
import portal

# Run the actual Update Manager shell command with an isolated fake sudo.
# No network, no package changes. Refresh must gate all modifying operations.
with tempfile.TemporaryDirectory() as temp:
    stub = Path(temp)/'sudo'
    stub.write_text('#!/bin/sh\necho "$@" >> "$LOG"\nexit "$RESULT"\n')
    stub.chmod(0o700)
    log = Path(temp)/'log'
    for action, pkg in [('upgrade',None), ('install','wine64')]:
        with patch.object(core, 'terminal', lambda title,*args:args):
            args = core.package(action,pkg)
        assert args[:2] == ('sh','-c')
        for result in ['100','0']:
            log.write_text('')
            run = subprocess.run(['/bin/sh',*args[1:]],env=dict(PATH=temp,LOG=str(log),RESULT=result))
            calls = log.read_text().splitlines()
            assert run.returncode == int(result)
            assert calls[0] == 'apt-get update --error-on=any'
            if result == '100':
                assert len(calls) == 1
            else:
                assert len(calls) == 2 and '--no-remove' in calls[1]
print('PASS failed refresh prevented upgrade/install and normal paths retained --no-remove')

assert set(portal.GAMES) <= portal.CATALOG.keys()
assert {'wine64','gamemode','mesa-vulkan-drivers'} <= core.CATALOG.keys()
with patch.object(core,'Path') as path:
    path.return_value.glob.return_value = []
    assert not core.render_access()
print('PASS game catalog and no-render-device fallback')

if '--online' in sys.argv:
    import hashlib
    from urllib.request import urlopen
    for app, (_,_,pin) in portal.CATALOG.items():
        with urlopen('https://dl.flathub.org/repo/appstream/'+app+'.flatpakref', timeout=20) as f:
            assert hashlib.sha256(f.read(65537)).hexdigest() == pin, app
        print('PASS reference hash',app)
