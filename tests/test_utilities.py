import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

LIB=Path(__file__).resolve().parents[1]/'config/beta10/rootfs/usr/lib/oscara'
sys.path.insert(0,str(LIB))
import health, upgrades, power_profiles

class Utilities(unittest.TestCase):
    def test_hardware(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            pci=root/'bus/pci/devices/0000:02:00.0'
            pci.mkdir(parents=True)
            for key,value in [('class','0x030000'),('vendor','0x1002'),('device','0x1234')]:
                (pci/key).write_text(value)
            (pci/'driver').symlink_to(root/'drivers/amdgpu')
            pad=root/'class/input/event2/device'
            pad.mkdir(parents=True)
            (pad/'name').write_text('ELAN Touchpad')
            found=list(health.devices(root))
            self.assertIn(('Graphics','AMD 1002:1234  0000:02:00.0','amdgpu'),found)
            self.assertTrue(any(kind=='Touchpad' for kind,*_ in found))
    def test_battery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            b=root/'BAT0'
            b.mkdir()
            for k,v in dict(type='Battery',capacity='67',status='Charging',energy_full='39',energy_full_design='50').items():
                (b/k).write_text(v)
            self.assertIn('78.0%',health.battery(root))
            (b/'energy_full_design').write_text('0')
            self.assertIn('unavailable',health.battery(root))
    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'platform_profile_choices').write_text('low-power balanced performance')
            (root/'platform_profile').write_text('balanced')
            with patch.object(power_profiles,'BASE',root),patch.object(power_profiles,'provider',return_value=None):
                name,options=power_profiles.state()
                self.assertEqual(name,'balanced')
                self.assertEqual(set(options),set(power_profiles.LABELS))
            with patch.object(power_profiles,'BASE',root),patch.object(power_profiles,'provider',return_value='tlp'):
                self.assertFalse(power_profiles.state()[1])
    def test_update_metadata(self):
        output='Inst libc6 [1.0] (1.1 Debian-Security:13/stable-security [amd64])\nInst xyz (2.0 Debian:13/stable [amd64])'
        self.assertEqual(list(upgrades.candidates(output)),[('libc6','1.0','1.1','Security'),('xyz','New','2.0','General')])
        with patch.object(upgrades,'locked',return_value=True),patch.object(upgrades,'run') as command:
            with self.assertRaises(RuntimeError):upgrades.preview()
            command.assert_not_called()
        with patch.object(upgrades,'locked',return_value=False),patch.object(upgrades,'run',return_value='unconfigured') as command:
            self.assertIn('Interrupted',upgrades.preview())
            command.assert_called_once_with('dpkg','--audit')
    def test_recovery_copy(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            volume=root/'usb'
            volume.mkdir()
            src=root/'test.iso'
            src.write_bytes(b'test data')
            st=volume.stat().st_dev
            dev=f'{os.major(st)}:{os.minor(st)}'
            dest=volume/src.name
            digest=hashlib.sha256(src.read_bytes()).hexdigest()
            with patch.object(health,'ventoy_targets',return_value={volume:dev}):
                with self.assertRaises(ValueError):health.copy_media(src,volume,dev,'0'*64)
                self.assertFalse(dest.exists())
                health.copy_media(src,volume,dev,digest)
                self.assertEqual(src.read_bytes(),dest.read_bytes())
                dest.write_bytes(b'keep')
                with self.assertRaises(OSError):health.copy_media(src,volume,dev,digest)
                self.assertEqual(dest.read_bytes(),b'keep')
                self.assertEqual(list(volume.iterdir()),[dest])
            with patch.object(health,'ventoy_targets',return_value={}):
                with self.assertRaises(RuntimeError):health.copy_media(src,volume,dev,digest)

if __name__=='__main__':unittest.main()
