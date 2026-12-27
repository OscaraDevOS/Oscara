"""Offline changes to the pinned 9I filesystem. Fail closed on base drift."""
from pathlib import Path
from zipfile import ZipFile
import sys
root = Path(sys.argv[1])
share = root/'usr/share'
lib = root/'usr/lib/oscara'

def replace(path, old, new):
    data = path.read_text()
    if old not in data:
        raise RuntimeError(f'Unexpected content in {path}: missing {old!r}')
    path.write_text(data.replace(old,new))

for file in ('etc/oscara-release','etc/issue','etc/xdg/fastfetch/config.jsonc',
             'usr/share/oscara/recovery_report.py'):
    path=root/file
    path.write_text(path.read_text().replace('beta.9I','beta.10').replace('Beta 9I','Beta 10').replace('Beta 9 ·','Beta 10 ·'))
replace(share/'oscara/installer/launch','exec /usr/bin/pkexec',
        '/usr/lib/oscara/install-warning || exit 1\nexec /usr/bin/pkexec')
replace(share/'applications/calamares.desktop','Exec=sh -c "pkexec calamares"',
        'NoDisplay=true\nExec=/bin/sh /usr/share/oscara/installer/launch')
replace(lib/'core.py','sudo apt-get upgrade', 'sudo apt-get --no-remove upgrade')
replace(lib/'core.py','sudo apt-get install --no-install-recommends','sudo apt-get install --no-remove --no-install-recommends')

import shutil
import gi
gi.require_version('GdkPixbuf','2.0')
from gi.repository import GdkPixbuf,GLib
sys.path.insert(0,str(lib))
from palettes import THEMES
backgrounds=share/'backgrounds/oscara'
# Keep the approved originals in one downloadable pack. Only the five
# individual PNGs and small GTK previews go into the guest.
with ZipFile(Path(__file__).with_name('wallpapers.zip')) as pack:
    expected=sorted(theme[-1] for theme in THEMES.values())
    if sorted(pack.namelist())!=expected:
        raise RuntimeError('Wallpaper pack does not match the theme catalog')
    for key,theme in THEMES.items():
        wall=theme[-1]
        path=backgrounds/wall
        path.write_bytes(pack.read(wall))
        preview=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path),112,64,False)
        preview.savev(str(share/'oscara/wallpapers'/(key+'.png')),'png',[],[])

# Change only image defaults in the staged filesystem, never a user's profile.
classic=THEMES['classic'][-1]
for file in ('etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml',
             'etc/lightdm/lightdm-gtk-greeter.conf.d/90-oscara.conf',
             'etc/X11/Xsession.d/56oscara-live-backdrop'):
    replace(root/file,'/usr/share/backgrounds/oscara/lagoon.jpg',
            '/usr/share/backgrounds/oscara/'+classic)

# Welcome keeps its small, separately decoded banner.
banner=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(backgrounds/classic),704,-1,True)
banner.savev(str(share/'oscara/welcome-banner.jpg'),'jpeg',['quality'],['94'])
replace(share/'themes/Oscara/gtk-3.0/desktop.css',
        'file:///usr/share/backgrounds/oscara/lagoon.jpg',
        'file:///usr/share/oscara/welcome-banner.jpg')

# These three GTK 3 panel modules are pinned in 9I. Share one GTK runtime.
# Preserve isolation for all third-party or subsequently installed modules.
for name in ('systray','pulseaudio','notification-plugin'):
    plugin=share/'xfce4/panel/plugins'/(name+'.desktop')
    if 'X-XFCE-API=2.0' not in plugin.read_text().splitlines():
        raise RuntimeError(f'Unexpected panel ABI for {plugin}')
    replace(plugin,'X-XFCE-Internal='+('false' if name=='notification-plugin' else 'FALSE'),
            'X-XFCE-Internal=TRUE')

# Retain both notification activation paths. A request from the panel or
# any application should start the same daemon through the user bus.
for suffix in ('Notifications','Notifyd'):
    service=share/f'dbus-1/services/org.xfce.xfce4-notifyd.{suffix}.service'
    if 'SystemdService=xfce4-notifyd.service' not in service.read_text().splitlines():
        raise RuntimeError(f'Missing notification activation in {service}')
if not (root/'usr/lib/systemd/user/xfce4-notifyd.service').is_file():
    raise RuntimeError('Missing notification daemon unit')
replace(root/'etc/xdg/autostart/xfce4-notifyd.desktop','OnlyShowIn=XFCE;',
        'OnlyShowIn=XFCE;\nHidden=true')

for key,(title,light,deep,accent,font,wall) in THEMES.items():
    name='Oscara-'+key
    theme=share/'themes'/name
    source=share/'themes'/('Oscara-Dark' if key=='midnight' else 'Oscara')
    shutil.copytree(source,theme)
    replace(theme/'gtk-3.0/gtk.css','@import url("beta9-panel.css");',
            '@import url("beta9-panel.css");\n@define-color theme_selected_bg_color '+deep+';\n')
    if key=='dorfic':
        with (theme/'gtk-3.0/gtk.css').open('a') as css:
            css.write('\n#horizon label, .oscara-welcome-hero label, .rise label.title { font-family: "Droid Sans", sans-serif; font-weight: bold; }\n')
    panel=theme/'gtk-3.0/beta9-panel.css'
    panel.write_text(panel.read_text().replace('#286481',light).replace('#083957',deep)
                     .replace('#95eb72',accent).replace('#144764',deep))
    # Tint active frame artwork while retaining the gloss and alpha channel.
    for png in (theme/'xfwm4').glob('*-active.png'):
        if png.name.startswith(('close','hide','maximize','menu','stick','shade')): continue
        image=GdkPixbuf.Pixbuf.new_from_file(str(png))
        pixels=bytearray(image.get_pixels())
        tint=bytes.fromhex(light[1:])
        for y in range(image.get_height()):
            for x in range(image.get_width()):
                pos=y*image.get_rowstride()+x*image.get_n_channels()
                for c in range(3):
                    pixels[pos+c]=(pixels[pos+c]*4+tint[c])//5
        result=GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(pixels)),image.get_colorspace(),
            image.get_has_alpha(),8,image.get_width(),image.get_height(),image.get_rowstride())
        result.savev(str(png),'png',[],[])
    icons=share/'icons'/name
    (icons/'scalable/apps').mkdir(parents=True)
    (icons/'index.theme').write_text(f"""[Icon Theme]
Name={title}
Inherits=Oscara-Aero,Adwaita,hicolor
Directories=scalable/apps

[scalable/apps]
Size=48
MinSize=16
MaxSize=256
Type=Scalable
Context=Applications
""")
    (icons/'scalable/apps/oscara-personalize.svg').write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
    <defs><linearGradient id="s" x2="0" y2="1"><stop stop-color="{light}"/><stop offset="1" stop-color="{deep}"/></linearGradient></defs>
    <rect x="3" y="7" width="58" height="50" rx="10" fill="url(#s)" stroke="#eaffff" stroke-width="2"/>
    <circle cx="44" cy="23" r="8" fill="#fff8c4"/><path fill="{accent}" d="M6 41Q25 20 58 44V49Q57 54 50 54H13Q6 54 6 48Z"/>
    <ellipse cx="32" cy="18" rx="25" ry="9" fill="white" opacity=".35"/></svg>""")

# Personalize can change just the wallpaper, including the previous choices.
replace(lib/'renaissance',"""        for name in ('lagoon.jpg', 'estuary.jpg', 'tide.svg', 'dawn.svg', 'depths.svg'):
            button = Gtk.Button(label=Path(name).stem.title())
            image = Gtk.Image.new_from_file('/usr/share/oscara/wallpapers/'+name+'.png')""",
"""        from palettes import THEMES
        originals = ('lagoon.jpg', 'estuary.jpg', 'tide.svg', 'dawn.svg', 'depths.svg')
        pictures = [(theme[-1],key) for key,theme in THEMES.items()]
        pictures.extend((name,name) for name in originals)
        for name,preview in pictures:
            button = Gtk.Button(label=Path(name).stem.replace('-', ' ').title())
            image = Gtk.Image.new_from_file('/usr/share/oscara/wallpapers/'+preview+'.png')""")

def desktop(key,title,icon,command,category='Settings'):
    (share/'applications'/('oscara-'+key+'.desktop')).write_text(
        f'[Desktop Entry]\nType=Application\nName={title}\nIcon={icon}\nExec={command}\nCategories={category};\n')
desktop('themes','Oscara Theme Manager','oscara-personalize','/usr/bin/oscara-themes')
replace(lib/'renaissance',"    def personalize(self):","    def personalize(self):\n        self.row('Desktop themes',('Theme Manager',lambda:call('/usr/bin/oscara-themes')))")
# Preserve the historical entry point for older shortcuts.
(share/'oscara/welcome.py').write_text("""#!/usr/bin/python3
import os, sys
os.execv('/usr/lib/oscara/welcome', ['welcome', *sys.argv[1:]])
""")
for directory in (share/'applications',root/'etc/xdg/autostart'):
    replace(directory/'oscara-welcome.desktop','/usr/bin/python3 /usr/share/oscara/welcome.py',
            '/usr/lib/oscara/welcome')
for item in ('usr/share/icons/hicolor/128x128/apps/oscara.png', 'usr/lib/oscara/network',
             'usr/lib/oscara/settings','usr/lib/oscara/center','usr/lib/oscara/renaissance',
             'usr/share/oscara/installer/launch', 'usr/share/oscara/recovery.py',
             'usr/bin/oscara-themes', 'usr/lib/oscara/aquamarine'):
    if not (root/item).is_file():
        raise RuntimeError(f'Welcome requires {item}')
replace(root/'etc/lightdm/lightdm-gtk-greeter.conf.d/90-oscara.conf','theme-name = Oscara\n',
        'theme-name = Oscara-classic\nfont-name = Cantarell 11\nclock-format = %a %d %b   %H:%M\n')

desktop('quick','Oscara Quick Settings','oscara-settings','/usr/bin/oscara-quick')
desktop('fetch','OscaraFetch','oscara-computer','xfce4-terminal --hold --execute /usr/bin/oscarafetch','System')
panel=root/'etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml'
# Large background decode buffers should not stay in the desktop heap
# when the backdrop is repainted. Keep glibc's initial threshold fixed.
session=panel.with_name('xfce4-session.xml')
replace(session, '<value type="string" value="xfdesktop"/>',
        '<value type="string" value="/usr/bin/env"/>'
        '<value type="string" value="MALLOC_MMAP_THRESHOLD_=131072"/>'
        '<value type="string" value="xfdesktop"/>')
replace(panel,'<value type="int" value="14" />','<value type="int" value="15" /><value type="int" value="14" />')
replace(panel,'<property name="plugin-14"', '''<property name="plugin-15" type="string" value="launcher">
<property name="items" type="array"><value type="string" value="/usr/share/applications/oscara-quick.desktop" /></property></property>
<property name="plugin-14"''')
replace(lib/'aqua.py',"('Personalize','personalize')","('Quick Settings',('/usr/bin/oscara-quick',)),('Personalize','personalize')")
replace(lib/'aqua.py','SETTINGS=[',"""SETTINGS=[
 ('Quick Settings','Wireless, Bluetooth, notifications and power','gear',('/usr/bin/oscara-quick',)),
 ('Theme Manager','Colors, type and window frames','pictures',('/usr/bin/oscara-themes',)),""")
replace(lib/'core.py','def graphics():',"""def render_access():
    return any(os.access(p,os.R_OK | os.W_OK) for p in Path('/dev/dri').glob('renderD*'))

def graphics():""")
replace(lib/'core.py','CATALOG = {',"""CATALOG = {
    'wine64': ('Wine 64-bit', 'Optional x86-64 Windows compatibility tools'),
    'gamemode': ('GameMode', 'Optional Linux gaming tools for Wine and Steam Proton'),
    'mesa-vulkan-drivers': ('Mesa Vulkan', 'Vulkan drivers for supported Intel and AMD GPUs'),""")
replace(lib/'renaissance','    def games(self):',"""    def games(self):
        import core
        self.note('Graphics • '+graphics())
        if not core.render_access():
            self.note('No accessible render node. Games may use software graphics or fail to start.')
        if 'sse4_2' not in read('/proc/cpuinfo').split():
            self.note('SSE4.2 was not detected. Check Sober CPU requirements before installing.')
        self.row('Optional tools • Proton is managed inside Steam',
                 ('Wine and GameMode',lambda:launch('store')),
                 ('Details',lambda:terminal('Graphics','oscarafetch')))""")
replace(lib/'portal.py',"    with urllib.request.urlopen", """    print('Checking the Flathub reference…',flush=True)
    with urllib.request.urlopen""")
replace(lib/'portal.py',"        return subprocess.call(['flatpak','install','--user','--from',ref.name])",
        """        print('Verified. Review the requested permissions and download size.',flush=True)
        result=subprocess.call(['flatpak','install','--user','--from',ref.name])
        if result:
            print('Installation stopped. Review the message above, check free space and connectivity, then refresh the library.')
        return result""")

# The notice timer can fire before Plymouth is ready on slow USB boots.
# This optional unit is never required by the graphical target.
hint=root/'usr/lib/systemd/system/oscara-splash-details.service'
replace(hint,'Before=shutdown.target','Before=shutdown.target\nAfter=plymouth-start.service')
replace(hint,'TimeoutStartSec=3s','TimeoutStartSec=15s')

# Keep the Xfce manager accessible separately. Only migrate the existing
# default Ctrl+Shift+Esc binding, never a user's configured shortcuts.
shortcuts=panel.with_name('xfce4-keyboard-shortcuts.xml')
replace(shortcuts,'name="&lt;Primary&gt;&lt;Shift&gt;Escape" type="string" value="xfce4-taskmanager"',
        'name="&lt;Primary&gt;&lt;Shift&gt;Escape" type="string" value="/usr/bin/oscara-tasks"')
desktop('tasks','Oscara Task Manager','oscara-tasks','/usr/bin/oscara-tasks','System')
for key,title,icon in [('drivers','Driver Manager','oscara-connect'),
                       ('power','Power and Battery','battery'),
                       ('recovery','Recovery Center','oscara-recovery'),
                       ('play','Gaming Settings','oscara-games')]:
    desktop('center-'+key,'Oscara '+title,icon,'/usr/lib/oscara/center '+key,'System')
replace(lib/'aqua.py',"if key=='recovery': return subprocess.Popen(['/usr/bin/python3',SHARE/'recovery.py'])",
        "if key=='recovery': return subprocess.Popen([LIB/'center','recovery'])")
replace(lib/'aqua.py',"'power','xfce4-power-manager-settings')","'power',('/usr/lib/oscara/center','power'))")
replace(lib/'aqua.py','SETTINGS=[',"""SETTINGS=[
 ('Task Manager','Processes, resources and startup','tasks',('/usr/bin/oscara-tasks',)),
 ('Driver Manager','Hardware and missing firmware','connect',('/usr/lib/oscara/center','drivers')),""")
replace(lib/'renaissance',"if mode == 'profile':","""if mode == 'updates':
    os.execv('/usr/lib/oscara/center',['center','updates'])
if mode == 'history':
    APPS['history']='Update History'
if mode == 'profile':""")
# Reuse the signed-package history reader, with all mutations in the new view.
suite=lib/'renaissance'
s=suite.read_text()
start=s.index('    def updates(self):')
end=s.index("        self.note('Recent APT transactions')",start)
suite.write_text(s[:start]+"""    def history(self):
        self.row('Recovery',('Update guide',lambda:call('/usr/bin/python3','/usr/share/oscara/recovery.py','--updates')))
"""+s[end:])
replace(suite,"('Wine and GameMode',lambda:launch('store')),",
    "('Game settings',lambda:call('/usr/lib/oscara/center','play')), ('Store',lambda:launch('store')),")
replace(lib/'core.py',"    'wine64':", """    'power-profiles-daemon': ('Power Profiles', 'Optional on supported laptops. Avoid installing alongside TLP or tuned.'),
    'smartmontools': ('SMART tools', 'Optional disk health tools. Some drives require administrator access.'),
    'timeshift': ('Timeshift', 'Optional system snapshots. Use an installed system and a separate backup volume.'),
    'pavucontrol': ('Audio routing', 'Optional per-application playback and microphone routing'),
    'wine64':""")
replace(lib/'core.py','    path = game_time(game)',"""    import gaming
    command,environment=gaming.prepare(CONFIG,game,command)
    path = game_time(game)""")
# Keep the launcher's original behavior when no overrides are selected.
replace(lib/'core.py','        elapsed = int(time.monotonic()-started)',"""        elapsed = int(time.monotonic()-started) if code==0 else 0""")
replace(lib/'core.py','save(path, str(int(read(path,\'0\')) + elapsed))',"""prior=read(path,'0')
            if prior.isascii() and prior.isdigit() and len(prior)<20:
                save(path,str(int(prior)+elapsed))""")
replace(suite,'def launch(name):',"""def seconds_played(key):
    value=read(game_time(key),'0')
    return int(value) if value.isascii() and value.isdigit() and len(value)<20 else 0

def launch(name):""")
replace(suite,"seconds=int(read(game_time(key),'0'))","seconds=seconds_played(key)")
replace(lib/'core.py',"        code = subprocess.call(command, stderr=errors, stdout=subprocess.DEVNULL)", """        try:
            code = subprocess.call(command, stderr=errors, stdout=subprocess.DEVNULL,env=environment)
        except OSError as exc:
            save(STATE/'last-crash.log', f'{time.ctime()}  {game}  launch failed  {exc}')
            return 127""")
replace(suite,'    def track(self,game,args):',"""    def launch_options(self,game):
        import gaming
        gaming.preferences(self,game)

    def track(self,game,args):""")
replace(suite,"            entries.append((card,title+' '+notice,present))","""            if present:
                prefs=Gtk.Button(label='Launch options')
                prefs.connect('clicked',self.perform,lambda k=key:self.launch_options(k))
                card.pack_start(prefs,False,False,0)
            entries.append((card,title+' '+notice,present))""")
replace(suite,'portal.arguments(key) if args is None else args)))',
        "portal.arguments(key) if args is None else args)), ('Launch options',lambda:self.launch_options(key)))")
# Validate the generated scripts, including branches which are not executed on the host.
for node in [*lib.iterdir(),*(root/'usr/bin').glob('oscara*'),share/'oscara/welcome.py']:
    if node.is_file() and (node.suffix=='.py' or node.read_bytes().startswith(b'#!/usr/bin/python3')):
        compile(node.read_bytes(),str(node),'exec')
