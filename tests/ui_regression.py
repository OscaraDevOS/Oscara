"""Run with /usr/bin/python3 under Xvfb, passing the extracted Beta 10 root."""
import io
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import Mock, patch

lib = Path(sys.argv[1]).resolve() / "usr/lib/oscara"
sys.path.insert(0, str(lib))
import aqua_apps
from aqua_apps import Suite, Gtk, Gdk
from gi.repository import GLib
import core


def widgets(widget):
    yield widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from widgets(child)


def paint_test(folder):
    win = Gtk.Window()
    app = Suite(win, 'paint')
    area = next(w for w in widgets(win) if isinstance(w, Gtk.EventBox))
    def stroke(x):
        e = Gdk.Event.new(Gdk.EventType.BUTTON_PRESS)
        e.x, e.y, e.button = x, 30, 1
        area.emit('button-press-event', e)
    def close():
        return win.emit('delete-event', Gdk.Event.new(Gdk.EventType.DELETE))
    assert not close()
    stroke(30)
    with patch.object(Gtk, 'MessageDialog') as prompt:
        response = prompt.return_value.run
        response.return_value = Gtk.ResponseType.CANCEL
        assert close()
        response.return_value = Gtk.ResponseType.ACCEPT
        with patch.object(app, 'dialog', return_value=None):
            assert close()
        with patch.object(app, 'dialog', return_value=str(folder)), patch.object(aqua_apps,'error') as err:
            assert close() and err.called
        photo = folder/'saved.png'
        with patch.object(app, 'dialog', return_value=str(photo)):
            assert not close() and photo.is_file()
        prompt.reset_mock()
        assert not close() and not prompt.called
        stroke(90)
        response.return_value = Gtk.ResponseType.REJECT
        assert not close() and prompt.called
    win.destroy()
    print('PASS Paint cancel, cancelled save, failed save, save, clean close and discard')


def app_tests(folder):
    with patch.object(sys, 'argv', ['renaissance','games']):
        W = runpy.run_path(str(lib/'renaissance'),run_name='Beta9Fix')['Window']
    env = W.games.__globals__
    ui = Mock()
    app=Gtk.Application(application_id='org.horizonware.GameCheck')
    app.register(None)
    with patch.object(env['portal'],'installed',return_value={core.SOBER:'Sober'}), patch.object(env['Gio'].AppInfo,'get_all',return_value=[]), patch.object(core,'CONFIG',folder):
        window=W(app)
        for _ in range(100):
            while Gtk.events_pending(): Gtk.main_iteration()
            if window.body.get_sensitive(): break
            time.sleep(.01)
        play=next(b for b in widgets(window) if isinstance(b,Gtk.Button) and b.get_label()=='Play')
        if (lib/'gaming.py').exists():
            import gaming
            options=next(b for b in widgets(window) if isinstance(b,Gtk.Button) and b.get_label()=='Launch options')
            def choose(d):
                check=next(c for c in widgets(d) if isinstance(c,Gtk.CheckButton)
                           and c.get_label()==gaming.OPTIONS['buffer'])
                check.set_active(True)
                return Gtk.ResponseType.OK
            with patch.object(gaming,'choices',return_value={}),patch.object(Gtk.Dialog,'run',choose):
                options.clicked()
            assert gaming.load(folder,core.SOBER)['buffer'] is True
            print('PASS per-game preferences dialog and saved audio option')
        window.track=Mock()
        core.save(folder/'bridge.json','{"network":false,"gpu":false,"audio":false}')
        play.clicked()
        args=window.track.call_args.args[1]
        assert '--unshare=network' in args and '--nosocket=pulseaudio' in args and '--device=dri' not in args
        core.save(folder/'bridge.json','{}')
        play.clicked()
        assert '--unshare=network' not in window.track.call_args.args[1]
        window.destroy()
    print('PASS Game Center re-reads all permissions at Play')
    with patch('glob.glob',return_value=['history.log']),patch('os.path.getmtime',return_value=1), \
         patch('builtins.open',return_value=io.StringIO('Start-Date: Earlier\nInstall: sample\nStart-Date: ')):
        W.history(ui)
        assert 'Earlier' in ui.note.call_args.args[0]
    print('PASS interrupted history retains previous transaction')


def network_test():
    N = runpy.run_path(str(lib/'network'), run_name='NetworkTest')['Network']
    for closed in (False,True):
        window, button, started, resume = Mock(closed=False), Mock(), threading.Event(), threading.Event()
        def wait():
            started.set()
            resume.wait(2)
            return 'ready'
        window.collect_details.side_effect=wait
        with patch.object(Gtk,'MessageDialog') as dialog:
            t = time.monotonic()
            N.details(window,button)
            assert started.wait(1) and time.monotonic()-t < 1
            window.closed=closed
            resume.set()
            while time.monotonic()-t < 2:
                if GLib.MainContext.default().iteration(False) and (closed or dialog.called):
                    break
                time.sleep(.005)
            assert dialog.called != closed
    print('PASS Wi-Fi details returns while worker waits and ignores closed window')


def sound_test(folder):
    env = dict(os.environ, HOME=str(folder), PATH=str(folder)+':/usr/bin:/bin')
    heard = folder/'heard'
    def tool(name, script):
        path=folder/name
        path.write_text('#!/bin/sh\n'+script+'\n')
        path.chmod(0o755)
    def play():
        subprocess.run([lib/'chime','out'],env=env,check=True,timeout=5)
    tool('pw-play','echo ok >> "$HOME/heard"')
    tool('wpctl','sleep 1; echo "Volume: 0.40"')
    play()
    tool('wpctl','test -f "$HOME/retry" || { touch "$HOME/retry"; exit 1; }; echo "Volume: 0.4"')
    play()
    tool('wpctl','echo "Volume: 0.40 [MUTED]"')
    play()
    tool('wpctl','echo "Volume: 0.40"')
    (folder/'.config/oscara').mkdir(parents=True,exist_ok=True)
    (folder/'.config/oscara/silent').touch()
    play()
    assert heard.read_text().splitlines()==['ok','ok']
    print('PASS delayed audio query, retry, mute and silent mode')


with tempfile.TemporaryDirectory() as d:
    folder=Path(d)
    paint_test(folder)
    app_tests(folder)
    network_test()
    sound_test(folder)
