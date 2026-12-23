"""On-demand utilities for the Aquamarine desktop."""
from pathlib import Path
import os
import platform
import shutil
import signal
import subprocess
import tempfile
import time
from aqua import Gtk, Gdk, GLib, GdkPixbuf, Gio, LIB, SHARE, TITLES, ICONS
from aqua import box, text, put, icon, button, directory, launch, error


def stroke(pix,x,y,endx,endy,r,color):
    """Draw a continuous brush line even if motion events were coalesced."""
    w,h=pix.get_width(),pix.get_height()
    count=max(abs(endx-x),abs(endy-y),1)
    for n in range(count+1):
        a,b=x+(endx-x)*n//count,y+(endy-y)*n//count
        left,top=max(0,a-r),max(0,b-r)
        right,bottom=min(w,a+r+1),min(h,b+r+1)
        if left<right and top<bottom:
            pix.new_subpixbuf(left,top,right-left,bottom-top).fill(color)


class Suite:
    def __init__(self,win,mode):
        self.win=win
        root=box(True)
        win.add(root)
        self.bar=put(root,box(False,6),False,'nav')
        put(self.bar,icon('oscara-'+ICONS.get(mode,mode),28))
        self.body=put(root,box(True,6),True,'pane')
        self.status=put(self.body,text('',76))
        self.status.set_margin_start(11)
        self.body.set_child_packing(self.status,False,True,6,Gtk.PackType.END)
        getattr(self,mode)()
        win.show_all()

    def tool(self,label,fn):
        def action():
            try: fn()
            except (OSError,GLib.Error,ValueError) as exc: error(self.win,exc)
        return put(self.bar,button(label,action,style='crumb'))

    def dialog(self,title,mode=Gtk.FileChooserAction.OPEN,name=None,multi=False):
        dialog=Gtk.FileChooserDialog(title=title,transient_for=self.win,action=mode)
        dialog.add_buttons('_Cancel',Gtk.ResponseType.CANCEL,title,Gtk.ResponseType.OK)
        dialog.set_select_multiple(multi)
        if name:
            dialog.set_current_name(name)
            dialog.set_do_overwrite_confirmation(True)
        result=dialog.run()
        files=dialog.get_filenames() if result==Gtk.ResponseType.OK else []
        dialog.destroy()
        return files if multi else (files[0] if files else None)

    def scrolling(self,child):
        scroll=put(self.body,Gtk.ScrolledWindow(),True)
        scroll.add(child)
        return scroll

    def notes(self):
        view=Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR,left_margin=14,right_margin=14,top_margin=12)
        buf=view.get_buffer()
        self.scrolling(view)
        def save():
            filename=self.dialog('Save',Gtk.FileChooserAction.SAVE,'Note.txt')
            if not filename: return
            data=buf.get_text(*buf.get_bounds(),True)
            Gio.File.new_for_path(filename).replace_contents(data.encode(),None,False,Gio.FileCreateFlags.NONE,None)
            buf.set_modified(False)
            self.status.set_text(filename)
        def confirm(*_):
            if not buf.get_modified(): return False
            dlg=Gtk.MessageDialog(transient_for=self.win,modal=True,text='Discard unsaved changes?')
            dlg.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Discard',Gtk.ResponseType.OK)
            cancel=dlg.run()!=Gtk.ResponseType.OK
            dlg.destroy()
            return cancel
        def load():
            if confirm(): return
            path=self.dialog('Open')
            if path:
                if Path(path).stat().st_size>4*1024**2: raise ValueError('Choose a text file under 4 MiB.')
                content=Path(path).read_text()
                if '\0' in content: raise ValueError('Choose a plain text file.')
                buf.set_text(content)
                buf.set_modified(False)
                self.status.set_text(path)
        self.win.connect('delete-event',confirm)
        self.tool('Open',load)
        self.tool('Save As…',save)
        self.tool('Copy',lambda:buf.copy_clipboard(Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)))
        self.status.set_text('Untitled  ·  Plain text')
        view.grab_focus()

    def paint(self):
        pix=GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB,False,8,720,400)
        pix.fill(0xffffffff)
        image=Gtk.Image.new_from_pixbuf(pix)
        area=Gtk.EventBox(halign=Gtk.Align.CENTER,valign=Gtk.Align.CENTER)
        area.add(image)
        self.scrolling(area)
        color=put(self.bar,Gtk.ColorButton())
        c=Gdk.RGBA()
        c.parse('#199ddd')
        color.set_rgba(c)
        put(self.bar,text('Brush'))
        radius=put(self.bar,Gtk.SpinButton.new_with_range(1,24,1))
        radius.set_value(4)
        last=None
        saved = pix.get_pixels()
        history=[]
        def cache():
            history.append(pix.copy())
            if len(history)>6: history.pop(0)
        def undo():
            if history:
                history.pop().copy_area(0,0,720,400,pix,0,0)
                image.set_from_pixbuf(pix)
        def clear():
            cache()
            pix.fill(0xffffffff)
            image.set_from_pixbuf(pix)
        def draw(_,event):
            nonlocal last
            if event.type==Gdk.EventType.BUTTON_PRESS:
                cache()
                last=None
            elif not event.state&Gdk.ModifierType.BUTTON1_MASK: return
            pt=int(event.x),int(event.y)
            rgb=color.get_rgba()
            value=int(rgb.red*255)<<24|int(rgb.green*255)<<16|int(rgb.blue*255)<<8|255
            stroke(pix,*(last or pt),*pt,radius.get_value_as_int(),value)
            image.set_from_pixbuf(pix)
            last=pt
        def save():
            nonlocal saved
            path=self.dialog('Save PNG',Gtk.FileChooserAction.SAVE,'Painting.png')
            if path:
                pix.savev(path,'png',[],[])
                saved = pix.get_pixels()
                self.status.set_text(path)
                return True
            return False
        def confirm(*_):
            if pix.get_pixels() == saved:
                return False
            dialog=Gtk.MessageDialog(transient_for=self.win,modal=True,text='Save your painting before closing?')
            dialog.add_buttons('Cancel',Gtk.ResponseType.CANCEL,'Discard',Gtk.ResponseType.REJECT,
                               'Save PNG…',Gtk.ResponseType.ACCEPT)
            dialog.set_default_response(Gtk.ResponseType.CANCEL)
            answer=dialog.run()
            dialog.destroy()
            if answer==Gtk.ResponseType.REJECT:
                return False
            if answer==Gtk.ResponseType.ACCEPT:
                try:
                    return not save()
                except (OSError, GLib.Error, ValueError) as exc:
                    error(self.win,exc)
            return True
        self.win.connect('delete-event',confirm)
        area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON1_MOTION_MASK)
        area.connect('button-press-event',draw)
        area.connect('motion-notify-event',draw)
        self.tool('Undo',undo)
        self.tool('Clear',clear)
        self.tool('Save PNG…',save)
        self.status.set_text('720 × 400  ·  Drag to paint. Save your drawing before closing.')

    def photos(self):
        files=sorted((SHARE.parent/'backgrounds/oscara').glob('*.jpg'))
        image=put(self.body,Gtk.Image(),True)
        index=0
        def show(step):
            nonlocal index
            if not files:return
            index=(index+step)%len(files)
            width=max(480,self.win.get_size()[0]-24)
            height=max(240,self.win.get_size()[1]-104)
            try:
                pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(files[index]),width,height,True)
                image.set_from_pixbuf(pix.apply_embedded_orientation())
                self.status.set_text(f'{files[index].name}    ·    {index+1} of {len(files)}')
            except GLib.Error as exc:
                image.clear()
                self.status.set_text(str(exc))
            return True
        def choose():
            nonlocal files,index
            selected=self.dialog('Open photos',multi=True)
            if selected:
                files=list(map(Path,selected))
                index=0
                show(0)
        self.tool('Open…',choose)
        self.tool('Previous',lambda:show(-1))
        self.tool('Next',lambda:show(1))
        timer=None
        def slide():
            nonlocal timer
            if timer:
                GLib.source_remove(timer)
                timer=None
            elif files:timer=GLib.timeout_add_seconds(4,show,1)
            slidebtn.get_child().get_children()[0].set_text('Pause' if timer else 'Slideshow')
        slidebtn=self.tool('Slideshow',slide)
        show(0)

    def media(self):
        queue=[]
        rows=Gtk.ListBox()
        self.scrolling(rows)
        def add():
            for path in self.dialog('Add media',multi=True):
                queue.append(path)
                row=text(Path(path).name,64)
                row.set_margin_top(6)
                row.set_margin_bottom(6)
                rows.add(row)
            rows.show_all()
            self.status.set_text(f'{len(queue)} items  ·  Playback controls open in Parole.')
        def play(*args):
            selected=rows.get_selected_row()
            if queue: launch(self.win,tuple(['parole']+queue[selected.get_index() if selected else 0:]))
            else: add()
        def remove():
            row=rows.get_selected_row()
            if row:
                queue.pop(row.get_index())
                rows.remove(row)
                self.status.set_text(f'{len(queue)} items')
        rows.connect('row-activated',play)
        self.tool('Add music or video…',add)
        self.tool('Play',play)
        self.tool('Remove',remove)
        self.status.set_text('Add local music or videos, then choose Play to open the queue in Parole.')

    def recorder(self):
        child=None
        path=None
        started=0
        def update():
            nonlocal child
            if child.poll() is None:
                self.status.set_text(f'Recording  ·  {int(time.monotonic()-started)} seconds')
                return True
            ok=path.exists() and path.stat().st_size>44 and child.returncode in (0,-signal.SIGINT)
            self.status.set_text(str(path) if ok else 'Recording failed. Check the microphone and PipeWire.')
            if not ok and path.exists() and path.stat().st_size==0:path.unlink()
            child=None
            record.set_sensitive(True)
            stop.set_sensitive(False)
            play.set_sensitive(ok)
            return False
        def begin():
            nonlocal child,path,started
            folder=directory('music')/'Recordings'
            folder.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=folder,prefix=time.strftime('Voice-%Y%m%d-%H%M%S-'),suffix='.wav',delete=False) as f:
                path=Path(f.name)
            try:child=subprocess.Popen(['pw-record','--channels=1','--rate=44100',path])
            except OSError:
                path.unlink()
                raise
            started=time.monotonic()
            record.set_sensitive(False)
            play.set_sensitive(False)
            stop.set_sensitive(True)
            GLib.timeout_add(250,update)
        def end(*args):
            if child and child.poll() is None:
                child.send_signal(signal.SIGINT)
                stop.set_sensitive(False)
        put(self.body,icon('oscara-recorder',132),True)
        record=self.tool('Record',begin)
        stop=self.tool('Stop and save',end)
        play=self.tool('Play',lambda:launch(self.win,('parole',path)))
        stop.set_sensitive(False)
        play.set_sensitive(False)
        self.win.connect('destroy',end)
        self.status.set_text('WAV recordings are saved in Music / Recordings.')

    def care(self):
        from core import memory,graphics,temperature
        report=put(self.body,text(''),True)
        report.set_margin_start(22)
        report.set_selectable(True)
        def refresh():
            free=shutil.disk_usage(Path.home()).free//(1024**2)
            used,total=memory()
            report.set_text(f'Linux {platform.release()}\n\nMemory    {used} of {total} MiB\n\nHome storage    {free:,} MiB free\n\nGraphics    {graphics()}\n\nTemperature    {temperature()}')
        self.tool('Refresh',refresh)
        self.tool('Network diagnostics',lambda:launch(self.win,'network'))
        self.tool('Recovery',lambda:launch(self.win,'recovery'))
        self.tool('Updates',lambda:launch(self.win,'updates'))
        self.status.set_text('Readings are local and refresh on request.')
        refresh()

    def connect(self):
        monitor=Gio.VolumeMonitor.get()
        devices=box(True,4)
        self.scrolling(devices)
        def refresh(*_):
            for row in devices.get_children():devices.remove(row)
            for mount in monitor.get_mounts():
                uri=mount.get_root().get_uri()
                put(devices,button(mount.get_name(),lambda u=uri:launch(self.win,('thunar',u)),mount.get_icon(),40,'tile'))
            if not devices.get_children():
                put(devices,Gtk.Label(label="No mounted devices. Connect a drive and open Computer to mount it.",margin=24,wrap=True))
            devices.show_all()
        self.tool('Computer',lambda:launch(self.win,('thunar','computer:///')))
        self.tool('Refresh',refresh)
        monitor.connect('mount-added',refresh)
        monitor.connect('mount-removed',refresh)
        self.status.set_text('Open a mounted location in Files. Phone pairing is unavailable in this preview.')
        refresh()
