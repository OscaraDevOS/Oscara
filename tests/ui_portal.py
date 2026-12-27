"""Run under Xvfb with the Beta 10 rootfs as argument and core.py on PYTHONPATH."""
import io
from pathlib import Path
import runpy
import sys
import tempfile
import time
from unittest.mock import patch

lib=Path(sys.argv[1]).resolve()/'usr/lib/oscara'
sys.path.insert(0,str(lib))
import core, portal
W=runpy.run_path(str(lib/'renaissance'),run_name='PortalTest')['Window']
env=W.games.__globals__
Gtk=env['Gtk']
app=Gtk.Application(application_id='org.horizonware.PortalTest')
app.register(None)

def widgets(w):
    yield w
    if isinstance(w,Gtk.Container):
        for child in w.get_children():
            yield from widgets(child)

def buttons(w,name):
    return [b for b in widgets(w.body) if isinstance(b,Gtk.Button) and b.get_label()==name]

def wait(w):
    for _ in range(200):
        while Gtk.events_pending(): Gtk.main_iteration()
        if w.body.get_sensitive(): return
        time.sleep(.01)
    raise AssertionError('Timeout')

with tempfile.TemporaryDirectory() as tmp, patch.object(core,'CONFIG',Path(tmp)), patch.object(
        env['Gio'].AppInfo,'get_all',return_value=[]), patch.object(portal,'installed',return_value={}) as listing:
    env['mode']='games'
    w=W(app)
    wait(w)
    search=next(b for b in widgets(w) if isinstance(b,Gtk.SearchEntry))
    search.set_text('Minecraft')
    assert sum(b.get_mapped() for b in buttons(w,'Install'))==1
    search.set_text('')
    buttons(w,'Installed')[0].clicked()
    assert not any(b.get_mapped() for b in buttons(w,'Install'))
    buttons(w,'Discover')[0].clicked()
    assert all(b.get_mapped() for b in buttons(w,'Install'))
    with patch.dict(env,terminal=lambda *args:sent.append(args)):
        sent=[]
        for b in buttons(w,'Install'): b.clicked()
        assert [a[-1] for a in sent]==list(portal.GAMES)
        assert all(a[-2]=='get-flatpak' for a in sent)
    listing.return_value={key:title for key,(title,*_) in portal.CATALOG.items()}
    listing.return_value['org.example.Other']='Other'
    buttons(w,'Refresh')[0].clicked()
    wait(w)
    assert len(buttons(w,'Play'))==3 and not buttons(w,'Install')
    w.destroy()
    env['mode']='bridge'
    w=W(app)
    wait(w)
    assert len(buttons(w,'Open'))==4 and len(buttons(w,'Play'))==3
    assert len(buttons(w,'Diagnostics'))==7
    buttons(w,'Network')[-1].set_active(False)
    with patch.dict(env,call=lambda *args:sent.append(args),terminal=lambda *args:sent.append(args)):
        buttons(w,'Open')[-1].clicked()
        assert sent[-1][-1]=='org.example.Other' and '--unshare=network' in sent[-1]
        buttons(w,'Open')[0].clicked()
        assert '--unshare=network' not in sent[-1]
        for label,action in [('Update','update'),('Remove','uninstall')]:
            buttons(w,label)[-1].clicked()
            assert sent[-1][1:]==('flatpak',action,'--user','org.example.Other')
    w.destroy()
    print('PASS catalog, refresh, play, personal apps, scoped permissions, update and remove commands')

with patch('os.geteuid',return_value=1000),patch('shutil.which',return_value='flatpak'),patch(
        'urllib.request.urlopen',return_value=io.BytesIO(b'changed')),patch('subprocess.call') as install:
    try: portal.install(portal.STEAM)
    except ValueError as e: assert 'reference changed' in str(e)
    else: raise AssertionError('Accepted altered reference')
    install.assert_not_called()
    print('PASS rejected changed download')
