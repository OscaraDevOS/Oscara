#!/bin/sh
# Runs after Aquamarine and Tide.
set -eu
/usr/bin/python3 - "${1:-/}" <<'PY'
from pathlib import Path
import sys
import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

root = Path(sys.argv[1])
share = root / 'usr/share'
assets = share / 'oscara'

def replace(path, old, new):
    data = path.read_text()
    if old not in data:
        raise ValueError(f'Missing Beta 8E marker in {path}: {old}')
    path.write_text(data.replace(old, new))

replace(root/'etc/xdg/fastfetch/config.jsonc', 'Beta 8.1 • Aquamarine', 'Beta 9 • Private preview')
replace(assets/'welcome.py', 'Aquamarine  ·  Private Beta 8.1', 'Private Beta 9  ·  Horizonware')
replace(assets/'welcome.py', 'Choose Lite or Complete in Personalize before installing. Live changes reset on reboot.',
        'Try Personalize or explore Recovery. Live changes reset on reboot. Use a disposable VM for installation tests.')
replace(assets/'welcome.py', 'Install Oscara OS', 'Test installer in VM')
rc = share / 'themes/Oscara/xfwm4/themerc'
replace(rc, 'active_text_color=#103750', 'active_text_color=#071f36')
replace(rc, 'inactive_text_color=#354f59', 'inactive_text_color=#173451')

lib = root / 'usr/lib/oscara'
# Apply a theme and its motion level in a single compositor transition.
replace(lib/'appearance', '    args = parser.parse_args()',
        '    parser.add_argument("--motion", choices=("full", "balanced", "potato"))\n'
        '    args = parser.parse_args()')
replace(lib/'appearance', 'apply_preset(args.preset)', 'apply_preset(args.preset, args.motion)')
replace(lib/'core.py',
        """subprocess.run([LIB/'appearance','--preset','reduced' if small else 'light'],check=True)
    subprocess.run([LIB/'motion','--apply','potato' if small else 'full'],check=True)""",
        """subprocess.run([LIB/'appearance', '--preset', 'reduced' if small else 'light',
                    '--motion', 'potato' if small else 'full'], check=True)""")
replace(lib/'motion', '    if not get(channel, prop):',
        '    current = get(channel, prop)\n    if current == value:\n        return\n    if not current:')

# A delayed 30 Hz throbber callback can trip Plymouth 24's timeout assertion
# under emulation. Drive startup from boot progress instead. Shutdown and
# reboot have no progress estimate and keep the short Aquamarine wave.
theme = share/'plymouth/themes/oscara/oscara.plymouth'
replace(theme, 'ProgressBarBackgroundColor=0x2c637f',
        'ProgressBarWidth=228\nProgressBarHeight=7\n'
        'ProgressBarHorizontalAlignment=.5\nProgressBarVerticalAlignment=.71\n'
        'ProgressBarBackgroundColor=0x144976')
replace(theme, '[boot-up]\nTitle=Starting Oscara…',
        '[boot-up]\nTitle=Starting Oscara…\nUseProgressBar=true\nUseAnimation=false')

# Leave splash ownership to the display manager during a slow boot. Esc
# still switches to the console, including during the transition to X.
service = root/'usr/lib/systemd/system/oscara-splash-details.service'
replace(service, 'Show boot diagnostics when Plymouth is still waiting',
        'Explain how to view diagnostics during a slow startup')
replace(service, 'plymouth hide-splash',
        'plymouth display-message "--text=Still starting Oscara. Press Esc for details."')
replace(root/'usr/lib/systemd/system/oscara-splash-details.timer',
        'Reveal details if graphical startup stalls', 'Offer boot details if graphical startup stalls')

# Give a slow audio server time to drain the final chord. The timeout is
# an upper bound only; a successful playback returns immediately.
replace(root/'etc/systemd/user/oscara-chime.service', 'TimeoutStopSec=3', 'TimeoutStopSec=7')
replace(root/'etc/systemd/system/oscara-farewell@.service', 'TimeoutStopSec=3s', 'TimeoutStopSec=8s')
replace(lib/'power-options', 'timeout=3)', 'timeout=8)')

# Keep previews tiny so opening Personalize never decodes a full wallpaper.
folder = share / 'backgrounds/oscara'
tide = (folder/'tide.svg').read_text()
for name, palette in {
    'dawn':  ('#474496','#e78683','#ffedad','#ffbf7c','#db7691','#614592','#122d64'),
    'depths':('#02162f','#06446b','#55ccb7','#3aead6','#086796','#092955','#030e29'),
}.items():
    svg = tide
    for old, new in zip(('#034886','#199DDD','#B4F3FF','#69ffff','#08bbd9','#0069a7','#023c80'), palette):
        svg = svg.replace(old, new)
    (folder / (name+'.svg')).write_text(svg)
previews = assets/'wallpapers'
previews.mkdir(exist_ok=True)
for name in ['lagoon.jpg','estuary.jpg','tide.svg','dawn.svg','depths.svg']:
    picture = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(folder/name), 86, 54, False)
    picture.savev(str(previews/(name+'.png')), 'png', [], [])
PY
