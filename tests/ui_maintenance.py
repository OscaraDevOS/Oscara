"""Run under Xvfb against the extracted ISO. Never modify host package state."""
from pathlib import Path
import runpy
import sys
import time
from unittest.mock import patch
from threading import Event

lib=Path(sys.argv[1]).resolve()/'usr/lib/oscara'
sys.path.insert(0,str(lib))
center=runpy.run_path(str(lib/'center'),run_name='MaintenanceTest')
Gtk=center['Gtk']
health=center['health']
upgrades=center['upgrades']

def wait_for(predicate):
    deadline=time.monotonic()+8
    while not predicate():
        while Gtk.events_pending():Gtk.main_iteration()
        if time.monotonic()>deadline:raise AssertionError('GTK worker timeout')
        time.sleep(.01)

def buttons(win):
    return {button.get_label():button for button in win.actions.get_children()}

def status(win):
    buf=win.view.get_buffer()
    return buf.get_text(*buf.get_bounds(),False)

def driver_fixture():
    return [('Network','Test device','No binding reported')]

with patch.object(health,'system',return_value=('overlay','BIOS',True)), \
     patch.object(health,'run',return_value=''),patch.object(health,'devices',driver_fixture), \
     patch.object(health,'report',return_value=''),patch.object(upgrades,'locked',return_value=False), \
     patch.object(upgrades,'preview',return_value='Cached plan'),patch.object(Gtk,'main_quit'):
    for name,blocked in [('drivers',set()),('recovery',{'Repair packages…','System snapshots…'}),
                         ('updates',{'Review and upgrade'})]:
        win=center['Window'](name)
        wait_for(lambda:not win.busy)
        assert not blocked.intersection(buttons(win))
        assert not win.progress.get_visible()
        if name=='drivers':
            assert 'Test device' in status(win)
            with patch.object(Gtk,'Dialog',side_effect=AssertionError('Live installation dialog')):
                win.firmware_review(('Inspect file',['firmware-iwlwifi']))
            assert 'installed system' in win.message.get_text()
        if name=='updates':
            proceed=Event()
            def fixture(kind,terminal,notify):
                assert kind=='refresh'
                notify('Download',37.5,'Reading packages')
                assert proceed.wait(5)
                raise RuntimeError('Refresh failed')
            with patch.object(upgrades,'transaction',fixture),patch.object(win,'ask',return_value=True):
                buttons(win)['Check for updates'].clicked()
                try:
                    wait_for(win.progress.get_visible)
                    assert win.progress.get_fraction()==.375
                    assert win.closing() and not win.actions.get_sensitive()
                finally:proceed.set()
                wait_for(lambda:not win.busy)
                assert not win.progress.get_visible() and win.actions.get_sensitive()
                assert 'Refresh failed' in win.message.get_text()
        win.destroy()
        print('PASS live protection and view behavior',name)
