"""Catch regressions in the low-memory live configuration."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/'config/beta10/rootfs'


class LiveTest(unittest.TestCase):
    def test_display_driver(self):
        # On Xorg 21.1 a matched OutputClass without Driver can fail early
        # with 'loading driver: (null)' and 'no screens found'.
        cfg = (ROOT/'usr/share/X11/xorg.conf.d/30-oscara-bochs.conf').read_text()
        settings = dict(re.findall(r'^\s*(MatchDriver|Driver)\s+"(.*?)"', cfg, re.M))
        self.assertEqual(settings, {'MatchDriver':'bochs-drm', 'Driver':'modesetting'})
        self.assertEqual(cfg.count('Section "OutputClass"'), 1)
        self.assertIn('Option "AccelMethod" "none"', cfg)

    def test_only_live_boot_allocates_smaller_journals(self):
        source = (ROOT/'usr/lib/systemd/system-generators/oscara-live-journal').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            # Keep every file in the test directory, even on a live host.
            self.assertIn('dir=/run/systemd/journald.conf.d', source)
            source = source.replace('/run/systemd/journald.conf.d','journal')
            source = source.replace('/proc/cmdline','cmdline')
            conf = path/'journal/40-oscara-live.conf'
            for cmdline in ('quiet', 'boot=live-other', 'reboot=live', 'boot=live quiet'):
                (path/'cmdline').write_text(cmdline+'\n')
                subprocess.run(['/bin/sh','-ec',source], cwd=tmp, check=True, env={'PATH':'/usr/bin:/bin'})
                self.assertEqual(conf.exists(), cmdline.startswith('boot=live '))
            self.assertEqual(conf.read_text().splitlines(),
                             ['[Journal]','SystemMaxFileSize=1M','RuntimeMaxFileSize=1M'])
