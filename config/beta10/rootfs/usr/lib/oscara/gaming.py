"""Opt-in launcher adjustments. Keep the Flatpak ID and permission flags intact."""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess

import power_profiles

PROFILES={'default':'Use system power settings','power-saver':'Power Saver while playing',
          'performance':'Performance while playing'}
OPTIONS={'focus':'Keep SDL fullscreen on focus loss','buffer':'Extra PulseAudio buffering (60 ms)',
         'software':'Use Mesa software rendering'}

def choices():
    try:
        if power_profiles.provider()!='power-profiles-daemon':return {}
        _,actions=power_profiles.state()
        return {k:v for k,v in PROFILES.items() if k in actions}
    except (OSError,RuntimeError,subprocess.SubprocessError):return {}

def path(config,game):
    import hashlib
    return config/'games'/(hashlib.sha256(game.encode()).hexdigest()+'.json')

def load(config,game):
    try:data=json.loads(path(config,game).read_text())
    except (ValueError,OSError):return {}
    return data if isinstance(data,dict) else {}

def prepare(config,game,command):
    settings=load(config,game)
    env={}
    for key,option,value in [('focus','SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS','0'),
                             ('buffer','PULSE_LATENCY_MSEC','60'),
                             ('software','LIBGL_ALWAYS_SOFTWARE','1')]:
        if settings.get(key) is True:env[option]=value
    args=list(command)
    if args[:2]==['flatpak','run'] and args[-1]==game:
        args[-1:-1]=['--env='+k+'='+v for k,v in env.items()]
        env={}
    profile=settings.get('profile','default')
    if profile in ('power-saver','performance') and profile in choices():
        args=['powerprofilesctl','launch','--profile',profile,'--reason','Oscara game session',
              '--appid','org.horizonware.Oscara.Games','--',*args]
    elif (config/'gamemode').is_file() and shutil.which('gamemoderun'):
        args=['gamemoderun',*args]
    return args,dict(os.environ,**env)

def controllers(root=Path('/sys/class/input')):
    import re
    nodes=[]
    for node in sorted(root.glob('js*')):
        if re.fullmatch(r'js[0-9]+',node.name):
            try:name=(node/'device/name').read_text().strip()
            except OSError:name=node.name
            nodes.append((Path('/dev/input')/node.name,name))
    return nodes

def events(data):
    for _,value,kind,number in struct.iter_unpack('=IhBB',data):
        if kind==1:yield f'Button {number}   '+('pressed' if value else 'released')
        if kind==2:yield f'Axis {number}   {value}'

def test_controller(parent):
    from gi.repository import Gtk,GLib
    nodes=controllers()
    if not nodes:raise RuntimeError('No joystick interface found. Connect a controller and retry. Some devices expose only evdev.')
    dialog=Gtk.Dialog(title='Controller test',transient_for=parent,modal=True)
    dialog.add_button('Close',Gtk.ResponseType.CLOSE)
    select=Gtk.ComboBoxText()
    for device,name in nodes:select.append_text(name+'  '+str(device))
    status=Gtk.Label(margin=20,wrap=True,max_width_chars=45)
    dialog.get_content_area().add(select)
    dialog.get_content_area().add(status)
    fd=None
    def close():
        nonlocal fd
        if fd is not None:os.close(fd)
        fd=None
    def change(_):
        nonlocal fd
        close()
        try:fd=os.open(nodes[select.get_active()][0],os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
        except OSError as exc:status.set_text(str(exc))
        else:status.set_text('Press a button or move a stick.')
    def poll():
        if fd is None:return True
        try:
            block=os.read(fd,512)
            if not block:raise OSError('Controller disconnected.')
            for message in events(block):status.set_text(message)
        except BlockingIOError:pass
        except OSError as exc:
            close()
            status.set_text(str(exc))
        return True
    select.connect('changed',change)
    select.set_active(0)
    timer=GLib.timeout_add(75,poll)
    dialog.show_all()
    try:dialog.run()
    finally:
        GLib.source_remove(timer)
        close()
        dialog.destroy()

def preferences(parent,game):
    import core
    from gi.repository import Gtk
    settings=load(core.CONFIG,game)
    d=Gtk.Dialog(title='Launch options',transient_for=parent,modal=True)
    d.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Save',Gtk.ResponseType.OK)
    box=d.get_content_area()
    box.set_border_width(16)
    box.set_spacing(10)
    box.add(Gtk.Label(label=game,xalign=0))
    checks={}
    for key,label in OPTIONS.items():
        check=Gtk.CheckButton(label=label)
        check.set_active(settings.get(key) is True)
        checks[key]=check
        box.add(check)
    menu=Gtk.ComboBoxText()
    profiles=choices()
    menu.append('default',PROFILES['default'])
    for key,label in profiles.items():menu.append(key,label)
    old=settings.get('profile')
    if old in ('performance','power-saver') and old not in profiles:
        menu.append(old,PROFILES[old]+' (unavailable)')
    if not menu.set_active_id(old if isinstance(old,str) else 'default'):menu.set_active(0)
    box.add(menu)
    box.add(Gtk.Label(label='A supported power profile overrides GameMode until the tracked launcher exits. Software rendering can be slow. These options depend on the game and never grant additional device access.',wrap=True,max_width_chars=48))
    d.show_all()
    try:
        if d.run()==Gtk.ResponseType.OK:
            prefs={k:c.get_active() for k,c in checks.items()}
            prefs['profile']=menu.get_active_id()
            core.save(path(core.CONFIG,game),json.dumps(prefs))
    finally:d.destroy()
