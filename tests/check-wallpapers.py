"""Check a staged or extracted Beta 10 desktop against the source artwork."""
import sys
from pathlib import Path
from zipfile import ZipFile

import gi
gi.require_version('GdkPixbuf','2.0')
from gi.repository import GdkPixbuf

root = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'usr/lib/oscara'))
from palettes import THEMES

backgrounds = root/'usr/share/backgrounds/oscara'
art = root/'usr/share/oscara'
pack = Path(__file__).resolve().parents[1]/'config/beta10/wallpapers.zip'
pix = GdkPixbuf.Pixbuf
expected = dict(classic='crystal-lagoon.png', dorfic='orbit.png', aquatic='sunreef.png',
                eco='emerald-valley.png', midnight='noctilucent.png')
assert {key: theme[-1] for key, theme in THEMES.items()} == expected
with ZipFile(pack) as originals:
    assert sorted(originals.namelist()) == sorted(expected.values())
    for key,name in expected.items():
        path = backgrounds/name
        assert path.read_bytes() == originals.read(name), name
        src = pix.new_from_file(str(path))
        assert (src.get_width(),src.get_height()) == (1672,941)
        thumb = pix.new_from_file(str(art/'wallpapers'/(key+'.png')))
        assert (thumb.get_width(),thumb.get_height()) == (112,64)
        ref = pix.new_from_file_at_scale(str(path),112,64,False)
        assert thumb.get_pixels() == ref.get_pixels(), key
        print('PASS image and preview',key,name)

for config in ('etc/X11/Xsession.d/56oscara-live-backdrop',
               'etc/lightdm/lightdm-gtk-greeter.conf.d/90-oscara.conf',
               'etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml'):
    data = (root/config).read_text()
    assert '/usr/share/backgrounds/oscara/'+expected['classic'] in data, config
    assert '/usr/share/backgrounds/oscara/lagoon.jpg' not in data, config
assert pix.new_from_file(str(art/'welcome-banner.jpg')).get_width() == 704
for name in ('lagoon.jpg','estuary.jpg','tide.svg','dawn.svg','depths.svg'):
    assert (backgrounds/name).is_file() and (art/'wallpapers'/(name+'.png')).is_file()
print('PASS desktop, X11 handoff, greeter, banner dimensions and previous options')
