"""Local checks without touching the user's real Xfce configuration."""
import hashlib
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]/'config/beta10/rootfs/usr'
sys.path.insert(0,str(ROOT/'lib/oscara'))
themes=runpy.run_path(str(ROOT/'bin/oscara-themes'))
apply=themes['apply']

class Checks(unittest.TestCase):
    def setUp(self):
        self.values={('xsettings','/Net/ThemeName'):'Existing',
                     ('xfce4-desktop','/backdrop/screen0/monitor0/workspace0/last-image'):'old.jpg',
                     ('xfce4-desktop','/backdrop/screen0/monitor1/workspace1/last-image'):'old.jpg',
                     ('xsettings','/Gtk/EnableAnimations'):'false'}
        self.initial=self.values.copy()
    def snapshot(self,channel):
        return {p:v for (c,p),v in self.values.items() if c==channel}
    def write(self,c,p,v):
        if v is None:self.values.pop((c,p),None)
        else:self.values[c,p]=v
    def test_apply_all(self):
        with patch.object(Path,'is_file',return_value=True):
            for key,values in themes['THEMES'].items():
                self.assertEqual(apply(key,self),values[0])
                self.assertEqual(self.values['xfwm4','/general/theme'],'Oscara-'+key)
                self.assertTrue(all(v.endswith(values[-1]) for (c,p),v in self.values.items() if c=='xfce4-desktop'))
                self.assertEqual(self.values['xsettings','/Gtk/EnableAnimations'],'false')
    def test_partial_failure(self):
        def fail(c,p,v):
            if 'monitor1' in p and v!='old.jpg':raise OSError('monitor removed')
            type(self).write(self,c,p,v)
        with patch.object(self,'write',fail),patch.object(Path,'is_file',return_value=True):
            with self.assertRaises(OSError):apply('eco',self)
        self.assertEqual(self.values,self.initial)
    def test_missing_wallpaper(self):
        with patch.object(Path,'is_file',return_value=False):
            with self.assertRaises(FileNotFoundError):apply('eco',self)
        self.assertEqual(self.values,self.initial)
    def test_offline_tamper(self):
        from unittest.mock import Mock
        core=Mock()
        with patch.dict(sys.modules,core=core):
            fn=runpy.run_path(str(ROOT/'bin/oscara-quick'))['offline']
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'offline').mkdir()
            names=['libdw1t64_a.deb','bluez_a.deb']
            (folder/'beta10-packages.sha256').write_text(''.join(hashlib.sha256(b'good').hexdigest()+'  '+n+'\n' for n in names))
            for name in names:(folder/'offline'/name).write_bytes(b'good')
            with patch.dict(fn.__globals__,Path=lambda _:folder):
                fn('Bluetooth')
                self.assertIn('--no-download',core.terminal.call_args.args)
                core.terminal.reset_mock()
                (folder/'offline'/names[-1]).write_bytes(b'bad')
                with self.assertRaises(ValueError):fn('Bluetooth')
                core.terminal.assert_not_called()
    def test_preview_keeps_concurrent_edits(self):
        changes=[]
        with patch.object(Path,'is_file',return_value=True):
            apply('dorfic',self,changes)
        self.assertIn('Droid Sans',self.values['xsettings','/Gtk/FontName'])
        self.values['xsettings','/Gtk/FontName']='Personal 11'
        themes['revert'](changes,self)
        self.initial['xsettings','/Gtk/FontName']='Personal 11'
        self.assertEqual(self.values,self.initial)
