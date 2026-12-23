"""Native Aquamarine shell. Applications run only on request."""
import os
from pathlib import Path
import subprocess
import gi
gi.require_version('Gtk','3.0')
gi.require_version('Gdk','3.0')
from gi.repository import Gtk, Gdk, Gio, GLib, GdkPixbuf, Pango

LIB=Path(__file__).resolve().parent
SHARE=LIB.parents[1]/'share/oscara'
TITLES={'libraries':'Libraries','settings':'System Settings','start':'Start',
        'paint':'Oscara Paint','photos':'Oscara Photos','media':'Oscara Media',
        'notes':'Oscara Notes','recorder':'Oscara Recorder','connect':'Oscara Connect','care':'Oscara Care'}
ICONS=dict(libraries='files',settings='gear',photos='pictures',start='home')
DIRS=dict(documents=GLib.UserDirectory.DIRECTORY_DOCUMENTS,
          music=GLib.UserDirectory.DIRECTORY_MUSIC,pictures=GLib.UserDirectory.DIRECTORY_PICTURES,
          videos=GLib.UserDirectory.DIRECTORY_VIDEOS,downloads=GLib.UserDirectory.DIRECTORY_DOWNLOAD,
          desktop=GLib.UserDirectory.DIRECTORY_DESKTOP)


def box(vertical=False,space=0):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=space)


def put(parent,child,expand=False,style=None):
    if style:
        child.get_style_context().add_class(style)
    parent.pack_start(child,expand,True,0)
    return child


def text(t,limit=0):
    w=Gtk.Label(label=t,xalign=0)
    if limit:
        w.set_ellipsize(Pango.EllipsizeMode.END)
        w.set_max_width_chars(limit)
    return w


def icon(name,size):
    obj=Gtk.Image()
    if isinstance(name,str):
        obj.set_from_icon_name(name,Gtk.IconSize.DIALOG)
    elif name:
        obj.set_from_gicon(name,Gtk.IconSize.DIALOG)
    obj.set_pixel_size(size)
    return obj


def button(label,fn,image=None,size=20,style='link'):
    b=Gtk.Button()
    b.get_style_context().add_class(style)
    row=box(False,8)
    b.add(row)
    if image: put(row,icon(image,size))
    if label: put(row,text(label,26),True)
    b.get_accessible().set_name(label or str(image))
    b.connect('clicked',lambda *_:fn())
    return b


def directory(key):
    target=GLib.get_user_special_dir(DIRS[key])
    return Path(target) if target else Path.home()/key.title()


def execute(key):
    if callable(key): return key()
    if isinstance(key,tuple): return subprocess.Popen(key)
    if key in DIRS:
        d=directory(key)
        d.mkdir(exist_ok=True)
        return subprocess.Popen(['thunar',d])
    if key in TITLES: return subprocess.Popen([LIB/'aquamarine',key])
    if key in ['store','personalize','sound','updates','games','boost']:
        return subprocess.Popen([LIB/'renaissance',key])
    if key=='network': return subprocess.Popen([LIB/'network'])
    if key=='browser': return subprocess.Popen(['exo-open','--launch','WebBrowser'])
    if key=='recovery': return subprocess.Popen(['/usr/bin/python3',SHARE/'recovery.py'])
    if key=='user': return subprocess.Popen(['thunar',Path.home()])
    if key=='power': return subprocess.Popen([LIB/'power-options'])
    app=Gio.DesktopAppInfo.new(key+'.desktop')
    if not app: raise OSError('Application unavailable: '+key)
    return app.launch([],None)


def error(window,exc):
    dialog=Gtk.MessageDialog(transient_for=window,modal=True,message_type=Gtk.MessageType.ERROR,
                             buttons=Gtk.ButtonsType.CLOSE,text=str(exc))
    dialog.run()
    dialog.destroy()


def launch(window,key):
    try:
        execute(key)
        return True
    except (OSError,GLib.Error,ValueError) as exc:
        error(window,exc)
        return False


def setup(window):
    screen=window.get_screen()
    provider=Gtk.CssProvider()
    provider.load_from_path(str(SHARE/'aqua/desktop.css'))
    Gtk.StyleContext.add_provider_for_screen(screen,provider,610)
    polish = Gtk.CssProvider()
    polish.load_from_path(str(SHARE/'aqua/beta9.css'))
    Gtk.StyleContext.add_provider_for_screen(screen,polish,611)
    def effects(settings, *_):
        context = window.get_style_context()
        if settings.props.gtk_theme_name == 'Oscara-Low' or not settings.props.gtk_enable_animations:
            context.add_class('reduced')
        else:
            context.remove_class('reduced')
    settings = window.get_settings()
    effects(settings)
    for prop in ('gtk-enable-animations', 'gtk-theme-name'):
        handler = settings.connect('notify::'+prop, effects)
        window.connect('destroy', lambda _, h=handler: settings.disconnect(h))


def search_keys(window, entry, results):
    """Keep search usable without leaving the keyboard or launching stale matches."""
    entry.get_accessible().set_name(entry.get_placeholder_text())
    def on_key(_, event):
        if event.state & Gdk.ModifierType.CONTROL_MASK and event.keyval in (Gdk.KEY_f, Gdk.KEY_F):
            entry.grab_focus()
            entry.select_region(0, -1)
            return True
        if entry.is_focus() and event.keyval in (Gdk.KEY_Down, Gdk.KEY_Up):
            if results:
                results[0 if event.keyval == Gdk.KEY_Down else -1].grab_focus()
            return True
        return False
    window.connect('key-press-event', on_key)
    entry.connect('activate', lambda *_: results[0].clicked() if results else None)


def start(win):
    win.set_name('start')
    win.set_decorated(False)
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_keep_above(True)
    win.set_type_hint(Gdk.WindowTypeHint.UTILITY)
    display=win.get_display()
    mon=display.get_primary_monitor() or display.get_monitor(0)
    area=mon.get_workarea()
    screen=win.get_screen()
    if screen.is_composited() and screen.get_rgba_visual():
        win.set_visual(screen.get_rgba_visual())
    outer=box()
    win.add(outer)
    main=put(outer,box(False,9),True,'glass')
    paper=put(main,box(True,3),True,'paper')
    pane=Gtk.ScrolledWindow()
    pane.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
    pane.set_size_request(225,min(305,max(150,area.height-140)))
    put(paper,pane,True)
    rows=box(True,1)
    pane.add(rows)
    side=put(main,box(True,2),False,'side')
    side.set_size_request(152,-1)
    put(side,icon('oscara-flower',57),False,'badge').set_halign(Gtk.Align.CENTER)
    def go(action):
        if launch(win,action): win.destroy()
    def add(label,key):
        put(side,button(label,lambda:go(key)))
    add('Horizon User' if GLib.get_user_name()=='oscara' or GLib.get_real_name()=='Unknown' else GLib.get_real_name() or GLib.get_user_name(),'user')
    for label,key in [('Documents','documents'),('Pictures','pictures'),('Music','music'),
                      ('Computer','libraries'),('Control Panel','settings'),('Network','network'),
                      ('Personalize','personalize')]:
        if key in ('documents','libraries','settings'): put(side,Gtk.Separator())
        add(label,key)
    put(side,box(),True)
    put(side,button('Shut Down…',lambda:go('power'),'system-shutdown',18,'power'))
    put(paper,Gtk.Separator())
    toggle=Gtk.Button(label='▶    All Programs',halign=Gtk.Align.FILL)
    put(paper,toggle)
    search=Gtk.SearchEntry(placeholder_text='Search programs',width_chars=14)
    put(paper,search)
    favorites=[('Browser','browser','browser'),('Photos','pictures','photos'),
               ('Media Player','media','media'),('Paint','paint','paint'),
               ('Notes','notes','notes'),('Software Center','bag','store'),
               ('Settings','gear','settings'),('Recovery','recovery','recovery')]
    results=[]
    state={'all':False,'apps':None}
    def render(*_):
        q=search.get_text().casefold().strip()
        for c in rows.get_children(): rows.remove(c)
        if q or state['all']:
            if state['apps'] is None:
                state['apps']=sorted([a for a in Gio.AppInfo.get_all() if a.should_show()],key=lambda a:a.get_name().casefold())
            matches=[(a.get_name(),a.get_icon(),lambda a=a:a.launch([],None)) for a in state['apps']
                     if q in (a.get_name()+' '+(a.get_description() or '')).casefold()]
            if q:
                matches.sort(key=lambda item: q not in item[0].casefold())
        else: matches=[(n,'oscara-'+i,k) for n,i,k in favorites]
        toggle.set_label('◀    Back' if state['all'] or q else '▶    All Programs')
        results.clear()
        for label,i,key in matches:
            result = put(rows,button(label,lambda k=key:go(k),i,24 if state['all'] or q else 30))
            result.set_tooltip_text(label)
            results.append(result)
        if not matches: put(rows,text('No matching programs'))
        rows.show_all()
        pane.get_vadjustment().set_value(0)
    def flip(*_):
        state['all']=not (state['all'] or search.get_text())
        if search.get_text():
            search.set_text('')
        else:
            render()
        search.grab_focus()
    toggle.connect('clicked',flip)
    search.connect('changed',render)
    search_keys(win, search, results)
    def escape(_, event):
        if event.keyval != Gdk.KEY_Escape:
            return False
        if search.get_text():
            search.set_text('')
            search.grab_focus()
        else:
            win.destroy()
        return True
    win.connect('key-press-event', escape)
    win.connect('focus-out-event',lambda *_:GLib.timeout_add(220,lambda:None if win.is_active() else win.destroy()) and False)
    render()
    win.connect('size-allocate',lambda _,r:win.move(area.x+5,area.y+area.height-r.height-3))
    win.show_all()
    win.present()
    search.grab_focus()


SETTINGS=[
 ('System and Maintenance','System information, updates and health','computer','care'),
 ('Personalization','Background, colors and visual effects','pictures','personalize'),
 ('Network and Internet','Wi-Fi, connections and sharing','browser','network'),
 ('Connected Devices','Browse mounted devices and drives','connect','connect'),
 ('Hardware and Sound','Volume and audio devices','sound','sound'),
 ('Display','Resolution and monitor layout','monitor','xfce-display-settings'),
 ('Power Options','Battery, display and sleep','power','xfce4-power-manager-settings'),
 ('Ease of Access','Keyboard and accessibility','accessibility','xfce4-accessibility-settings'),
 ('Keyboard','Shortcuts and layouts','keyboard','xfce-keyboard-settings'),
 ('Mouse and Touchpad','Pointer and scrolling','pointer','xfce-mouse-settings'),
 ('Software Updates','Packages and history','updates','updates'),
 ('Recovery','Backups and troubleshooting','recovery','recovery')]


def explorer(win,mode):
    settings=mode=='settings'
    layout=box(True)
    win.add(layout)
    nav=put(layout,box(False,5),False,'nav')
    back=put(nav,button('',lambda:launch(win,'xfce-settings-manager' if settings else 'user'),'go-previous-symbolic',19,'arrow'))
    back.set_tooltip_text('All settings' if settings else 'Home folder')
    back.get_accessible().set_name(back.get_tooltip_text())
    other='libraries' if settings else 'settings'
    nextbtn=put(nav,button('',lambda:launch(win,other),'go-next-symbolic',19,'arrow'))
    nextbtn.set_tooltip_text(TITLES[other])
    nextbtn.get_accessible().set_name(TITLES[other])
    put(nav,button('▸  '+TITLES[mode]+'   ▸',lambda:launch(win,'xfce-settings-manager' if settings else ('thunar','computer:///')),
                   'oscara-'+ICONS.get(mode,mode),19,'crumb'),True)
    search=put(nav,Gtk.SearchEntry(placeholder_text='Search '+('Settings' if settings else 'Libraries'),width_chars=16))
    pane=put(layout,box(True),True,'pane')
    if not settings:
        toolbar=put(pane,box(False,13),False,'tools')
        for label,key in [('File Manager','user'),('Computer',('thunar','computer:///')),('Connect','connect'),('Recycle Bin',('thunar','trash:///'))]:
            put(toolbar,button(label,lambda k=key:launch(win,k)))
    body=put(pane,box(),True)
    rail=put(body,box(True),False,'water' if settings else 'rail')
    rail.set_size_request(181 if settings else 154,-1)
    if settings:
        brand=put(rail,box(True),False,'brand')
        word=put(brand,Gtk.Label())
        word.set_markup('<span size="24576" weight="bold" style="italic">Oscara</span><sup>™</sup>')
        put(brand,Gtk.Label(label='developed by'))
        put(brand,Gtk.Label()).set_markup('<span size="large">Horizonware</span>')
        extra=put(rail,button('All settings…',lambda:launch(win,'xfce-settings-manager')))
        extra.set_halign(Gtk.Align.CENTER)
        extra.set_margin_top(16)
    else:
        for label,i,key in [('Favorites','starred','user'),('Desktop','user-desktop','desktop'),
                ('Downloads','folder-download','downloads'),('Home','oscara-home','user'),
                ('Libraries','oscara-files','libraries'),('Documents','oscara-documents','documents'),
                ('Music','oscara-music','music'),('Pictures','oscara-pictures','pictures'),
                ('Videos','oscara-media','videos'),('Computer','oscara-computer',('thunar','computer:///'))]:
            btn=put(rail,button(label,lambda k=key:search.set_text('') if k=='libraries' else launch(win,k),i,19))
            if key=='libraries': btn.get_style_context().add_class('selected')
            if label in ['Libraries','Computer']:btn.set_margin_top(8)
    right=put(body,box(True),True,'content')
    if not settings: right.get_style_context().add_class('libraries')
    heading=put(right,text('Adjust your computer’s settings' if settings else 'Libraries'),False,'heading')
    heading.set_line_wrap(True)
    if not settings:
        note=put(right,text('Open a library to browse your files.'))
        note.set_margin_start(13)
    scroll=put(right,Gtk.ScrolledWindow(),True)
    scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
    grid=Gtk.Grid(column_homogeneous=True,column_spacing=8,row_spacing=6,margin=9)
    scroll.add(grid)
    cards=SETTINGS if settings else [(n,'Library',i,n.lower()) for n,i in
                                     [('Documents','documents'),('Music','music'),('Pictures','pictures'),('Videos','media')]]
    results = []
    tiles = []
    for index, (title,detail,i,key) in enumerate(cards):
        b=button('',lambda k=key:launch(win,k),'oscara-'+i,46 if settings else 65,'tile')
        b.get_accessible().set_name(title)
        b.get_accessible().set_description(detail)
        desc=put(b.get_child(),box(True,1),True)
        desc.set_valign(Gtk.Align.CENTER)
        for label, style in ((title,'title'),(detail,'detail')):
            line=put(desc,text(label),False,style)
            line.set_line_wrap(True)
            line.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
            line.set_max_width_chars(24)
        grid.attach(b,0,index,1,1)
        tiles.append((b, title.casefold(), detail.casefold()))
    empty = text('No matching items')
    grid.attach(empty,0,0,1,1)
    columns = 1
    def arrange():
        for index, tile in enumerate(results):
            grid.child_set_property(tile, 'left-attach', index % columns)
            grid.child_set_property(tile, 'top-attach', index // columns)
    def refill(*_):
        query = search.get_text().casefold().strip()
        results.clear()
        for tile, title, detail in sorted(tiles, key=lambda item: query not in item[1]):
            visible = query in title or query in detail
            tile.set_visible(visible)
            if visible:
                results.append(tile)
        empty.set_visible(not results)
        arrange()
        scroll.get_vadjustment().set_value(0)
    def resize(_, allocation):
        nonlocal columns
        new_columns = 2 if allocation.width >= 550 else 1
        if new_columns != columns:
            columns = new_columns
            arrange()
    scroll.connect('size-allocate', resize)
    search_keys(win, search, results)
    search.connect('changed',refill)
    search.connect('stop-search',lambda *_:search.set_text(''))
    win.show_all()
    refill()
    search.grab_focus()


def run(mode):
    if mode in DIRS:
        execute(mode)
        return 0
    GLib.set_prgname('oscara-'+mode)
    GLib.set_application_name(TITLES[mode])
    app=Gtk.Application(application_id='org.oscara.Aqua.'+mode)
    def activate(a):
        win=a.get_active_window()
        if win:
            if mode=='start':win.destroy()
            else:win.present()
            return
        win=Gtk.ApplicationWindow(application=a,title=TITLES[mode])
        win.set_icon_name('oscara-'+ICONS.get(mode,mode))
        win.set_name('aqua')
        setup(win)
        if mode=='start':
            start(win)
            return
        width, height = {'libraries':(740,420),'settings':(840,550),'paint':(790,540)}.get(mode,(690,425))
        display=win.get_display()
        workarea=(display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
        win.set_default_size(min(width,workarea.width-24),min(height,workarea.height-52))
        if mode in ('libraries','settings'): explorer(win,mode)
        else:
            from aqua_apps import Suite
            Suite(win,mode)
    app.connect('activate',activate)
    return app.run([])
