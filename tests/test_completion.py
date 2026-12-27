"""Exercise safety boundaries without package, desktop or device changes."""
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/beta10/rootfs/usr/lib/oscara'))
import gaming
import health
import power_profiles
import upgrades

class Features(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)

    def test_restore(self):
        source=self.root/'user.tar.gz'
        old=self.root/'doc'
        old.write_text('old')
        with tarfile.open(source,'w:gz') as tar:
            tar.add(old,arcname='doc')
        old.write_text('new')
        dest=Path(health.restore_archive(source,self.root).splitlines()[-1])
        self.assertEqual(dest.parent,self.root)
        self.assertEqual(dest.stat().st_mode & 0o777,0o700)
        self.assertEqual((dest/'doc').read_text(),'old')
        self.assertEqual(old.read_text(),'new')

    def test_restore_refuses_unsafe_entries(self):
        source=self.root/'bad.tar'
        for name,kind in [('../outside',tarfile.REGTYPE),('link',tarfile.SYMTYPE),
                          ('pipe',tarfile.FIFOTYPE),('/absolute',tarfile.DIRTYPE)]:
            with self.subTest(name=name):
                item=tarfile.TarInfo(name)
                item.type=kind
                item.linkname='../outside'
                with tarfile.open(source,'w') as tar:tar.addfile(item)
                with self.assertRaises((ValueError,tarfile.TarError)):
                    health.restore_archive(source,self.root)
                self.assertEqual(list(self.root.iterdir()),[source])

    def test_firmware(self):
        (self.root/'iwlwifi-ok.ucode.zst').touch()
        names=['iwlwifi-ok.ucode','../escape','/absolute','iwlwifi-foo.ucode','mystery.bin']
        log='\n'.join('Direct firmware load for '+n+' failed with error -2' for n in names)
        files=health.missing_files(log,self.root)
        self.assertEqual(files,{'iwlwifi-foo.ucode':'firmware-iwlwifi','mystery.bin':None})
        for installed,candidate,expected in [('1','2',[]),('(none)','(none)',[]),
                                            ('(none)','2',['firmware-iwlwifi'])]:
            policy=f'Installed: {installed}\nCandidate: {candidate}'
            with patch.object(health,'run',side_effect=[log,policy]),patch.object(health,'missing_files',return_value=files):
                self.assertEqual(health.firmware_plan()[1],expected)

    def test_progress(self):
        self.assertEqual(upgrades.progress('dlstatus:1:18.5:Fetch: one'),('Download',18.5,'Fetch: one'))
        self.assertEqual(upgrades.progress('pmstatus:abc:100:Configured'),('Install',100,'Configured'))
        for line in ['pmstatus:x:nan:bad','dlstatus:x:101:bad','pmerror:x:0:bad','ordinary output']:
            self.assertIsNone(upgrades.progress(line))

    def test_refresh_failure_stops_upgrade(self):
        # Only an unprivileged fixture can be found on the child PATH.
        mock=self.root/'sudo'
        mock.write_text('#!/bin/sh\necho "$@" >> "$TRACE"\necho dlstatus:0:10:sample >&2\nexit 100\n')
        mock.chmod(0o700)
        trace=self.root/'trace'
        with patch.dict(os.environ,PATH=str(self.root),TRACE=str(trace)),patch.object(upgrades,'locked',return_value=False),patch.object(upgrades,'read',return_value=''),patch.object(os,'geteuid',return_value=1000),patch.object(sys,'stderr',Mock(buffer=io.BytesIO())):
            self.assertEqual(upgrades.terminal_job('upgrade',self.root),100)
        self.assertEqual(trace.read_text().splitlines(),['/usr/bin/apt-get -o APT::Status-Fd=2 update --error-on=any'])
        self.assertEqual(json.loads((self.root/'event').read_text())[0],'failed')
        self.assertIn('--no-remove',upgrades.steps('upgrade')[1])
        self.assertIn('--no-remove',upgrades.steps('repair')[1])

    def test_no_false_success(self):
        def closed(*args):return Mock(poll=lambda:0)
        with self.assertRaisesRegex(RuntimeError,'without confirming'):
            upgrades.transaction('refresh',closed,Mock())
        with patch.object(os,'geteuid',return_value=1000),patch.object(upgrades,'read',return_value='boot=live'):
            with self.assertRaisesRegex(RuntimeError,'installed'):upgrades.terminal_job('repair',self.root)

    def test_game_options(self):
        game='org.example.Title'
        cmd=['flatpak','run','--nosocket=pulseaudio','--nodevice=all',game]
        self.assertEqual(gaming.prepare(self.root,game,cmd)[0],cmd)
        prefs=gaming.path(self.root,game)
        prefs.parent.mkdir()
        prefs.write_text(json.dumps(dict(focus=True,buffer=True,software=True,profile='performance')))
        with patch.object(gaming,'choices',return_value={'performance':'Performance'}):
            args,_=gaming.prepare(self.root,game,cmd)
            self.assertEqual(args[:4],['powerprofilesctl','launch','--profile','performance'])
            self.assertEqual(args[args.index('--')+1:-4],cmd[:-1])
            self.assertIn('--env=PULSE_LATENCY_MSEC=60',args)
            self.assertEqual(args[-1],game)
        with patch.object(gaming,'choices',return_value={}):
            args,env=gaming.prepare(self.root,game,['example'])
            self.assertEqual(args,['example'])
            self.assertEqual(env['LIBGL_ALWAYS_SOFTWARE'],'1')
            self.assertEqual(env['SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS'],'0')
        prefs.write_text('{')
        self.assertEqual(gaming.prepare(self.root,game,cmd)[0],cmd)

    def test_controller(self):
        packets=b''.join(struct.pack('=IhBB',0,v,k,4) for v,k in [(1,129),(1,1),(-781,2),(0,1)])
        self.assertEqual(list(gaming.events(packets)),['Button 4   pressed','Axis 4   -781','Button 4   released'])

    def test_automatic_profile(self):
        with patch.object(power_profiles,'provider',return_value='tlp'):
            self.assertIsNone(power_profiles.automatic())
        with patch.object(power_profiles,'automatic',side_effect=[False,False]),patch.object(subprocess,'run') as run:
            with self.assertRaisesRegex(RuntimeError,'did not confirm'):power_profiles.set_automatic(True)
            self.assertEqual(run.call_args.args[0],['powerprofilesctl','configure-battery-aware','--enable'])

    def test_transaction_completes_after_both_steps(self):
        # The fixture runs the actual terminal helper with an isolated fake
        # command. No sudo binary or package service is accessible by PATH.
        sudo=self.root/'sudo'
        sudo.write_text("""#!/bin/sh
echo "$@" >> "$TRACE"
case "$*" in
    *update*) phase=Download; echo dlstatus:0:12.5:Fetch >&2 ;;
    *upgrade*) phase=Install; echo pmstatus:pkg:67:Configure >&2 ;;
    *) exit 23 ;;
esac
i=0
while ! test -f "$TRACE.$phase"; do
    i=$((i+1))
    if test "$i" -gt 120; then exit 24; fi
    /bin/sleep 0.05
done
""")
        sudo.chmod(0o700)
        trace=self.root/'trace'
        events=[]
        children=[]
        def terminal(title,python,script,kind,folder):
            self.assertEqual(kind,'upgrade')
            self.assertEqual(Path(script).name,'upgrades.py')
            code="""import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).parent))
import upgrades
os.geteuid=lambda:1000
upgrades.read=lambda p:''
upgrades.locked=lambda:False
sys.exit(upgrades.terminal_job(sys.argv[2],Path(sys.argv[3])))
"""
            env=dict(os.environ,TRACE=str(trace),PATH=str(self.root))
            child=subprocess.Popen([sys.executable,'-IB','-c',code,script,kind,folder],
                                   env=env,stderr=subprocess.DEVNULL)
            children.append(child)
            return child
        def notify(*event):
            events.append(event)
            if event[1] is not None:
                (self.root/('trace.'+event[0])).touch()
        try:
            upgrades.transaction('upgrade',terminal,notify)
        finally:
            for child in children:child.wait(timeout=5)
        self.assertEqual(children[0].returncode,0)
        self.assertEqual([e for e in events if e[1] is not None],
                         [('Download',12.5,'Fetch'),('Install',67.0,'Configure')])
        self.assertEqual(len(trace.read_text().splitlines()),2)

    def test_unbound_pci_child(self):
        bus=self.root/'devices/bridge'
        bus.mkdir(parents=True)
        (bus/'driver').symlink_to(self.root/'drivers/pcieport')
        (bus/'class').write_text('0x060400')
        (bus/'vendor').write_text('0x8086')
        child=bus/'endpoint'
        child.mkdir()
        self.assertEqual(health.driver(child),'No binding reported')
        self.assertEqual(health.driver(child,True),'No binding reported')

    def test_automatic_state(self):
        with patch.object(power_profiles,'provider',return_value='power-profiles-daemon'), \
             patch.object(power_profiles.shutil,'which',return_value='/usr/bin/powerprofilesctl'), \
             patch.object(subprocess,'run') as run:
            for val,expected in [('True',True),('False',False),('Unknown',None)]:
                run.return_value=Mock(returncode=0,stdout='Dynamic changes from charger and battery events: '+val)
                self.assertIs(power_profiles.automatic(),expected)
