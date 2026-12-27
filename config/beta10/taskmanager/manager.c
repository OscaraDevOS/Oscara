#define _GNU_SOURCE
#include <gtk/gtk.h>
#include <sys/pidfd.h>
#include <sys/statvfs.h>
#include <sys/stat.h>
#include <unistd.h>
#include <signal.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <glob.h>
#include <inttypes.h>

typedef guint64 U;
enum { NAME, PID, CPU, RAM, START, FIELDS };
typedef struct { U ticks, start; int pid; double rss; char name[256]; } Process;
static GtkWidget *window, *pages, *search, *tree, *graph, *stats, *status, *interval;
static GtkListStore *store;
static GHashTable *previous;
static gint64 prev_us;
static guint timer;
static double history[90];
static long ticks;
static int page_size;

static char *line(const char *file, char *buf, int size) {
    FILE *f = fopen(file, "re");
    if (!f) return NULL;
    char *result = fgets(buf, size, f);
    fclose(f);
    if (result) g_strchomp(result);
    return result;
}

static gboolean read_process(int pid, Process *p) {
    char file[64], buf[4096];
    snprintf(file,sizeof file,"/proc/%d/stat",pid);
    if (!line(file,buf,sizeof buf)) return FALSE;
    char *a=strchr(buf,'('), *b=strrchr(buf,')');
    if (!a || !b || b<=a || (size_t)(b-a)>=sizeof p->name) return FALSE;
    *b=0;
    if (!g_utf8_validate(a+1,-1,NULL)) return FALSE;
    g_strlcpy(p->name,a+1,sizeof p->name);
    p->pid=pid;
    char *save=NULL;
    char *field=strtok_r(b+1," ",&save);
    for (int i=3;i<=24;i++,field=strtok_r(NULL," ",&save)) {
        if (!field) return FALSE;
        U v=g_ascii_strtoull(field,NULL,10);
        if (i==14) p->ticks=v;
        if (i==15) p->ticks+=v;
        if (i==22) p->start=v;
        if (i==24) p->rss=(double)v*page_size/1048576;
    }
    return TRUE;
}

static gboolean selected(int *pid, U *start) {
    GtkTreeIter it;
    if (!gtk_tree_selection_get_selected(gtk_tree_view_get_selection(GTK_TREE_VIEW(tree)),NULL,&it))
        return FALSE;
    gtk_tree_model_get(GTK_TREE_MODEL(store),&it,PID,pid,START,start,-1);
    return TRUE;
}

static gboolean protected(const Process *p) {
    static const char *const names[]={"systemd","init","xfce4-panel","xfwm4","xfdesktop",
        "xfce4-session","xfsettingsd","xfce4-power-man","dbus-daemon","dbus-broker",
        "pipewire","pipewire-pulse","wireplumber","polkitd","Xorg","light-locker",
        "xfconfd","picom","lightdm","login","gnome-keyring-d","ssh-agent",
        "xfce4-notifyd","sudo","apt","apt-get","dpkg","calamares","nm-applet",NULL};
    if (p->pid<=1 || p->pid==getpid() || p->pid==getppid() || !getuid()) return TRUE;
    char path[64],buf[1024];
    struct stat st;
    snprintf(path,sizeof path,"/proc/%d",p->pid);
    if (stat(path,&st) || st.st_uid!=getuid()) return TRUE;
    snprintf(path,sizeof path,"/proc/%d/cgroup",p->pid);
    if (!line(path,buf,sizeof buf) || strstr(buf,"/system.slice/") ||
        strstr(buf,"/init.scope") || strstr(buf,"/session.slice/")) return TRUE;
    for (int i=0; names[i]; ++i)
        if (!strcmp(p->name,names[i])) return TRUE;
    return FALSE;
}

static void terminate(GtkButton *btn,gpointer data) {
    (void)btn;
    int pid, sig=GPOINTER_TO_INT(data);
    U start;
    if (!selected(&pid,&start)) return;
    int fd=pidfd_open(pid,0);
    Process p;
    const char *result="Task protected or no longer available.";
    if (fd>=0 && read_process(pid,&p) && p.start==start && !protected(&p)) {
        GtkWidget *d=gtk_message_dialog_new(GTK_WINDOW(window),GTK_DIALOG_MODAL,
            GTK_MESSAGE_WARNING,GTK_BUTTONS_CANCEL,"%s %s (PID %d)?",
            sig==SIGKILL?"Force stop":"End",p.name,pid);
        gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(d),
            "Unsaved work may be lost. Only continue if you recognize this task.");
        gtk_dialog_add_button(GTK_DIALOG(d),sig==SIGKILL?"Force stop":"End task",GTK_RESPONSE_OK);
        gtk_dialog_set_default_response(GTK_DIALOG(d),GTK_RESPONSE_CANCEL);
        int answer=gtk_dialog_run(GTK_DIALOG(d));
        gtk_widget_destroy(d);
        result="Cancelled";
        if (answer==GTK_RESPONSE_OK) {
            Process now;
            result="Task changed or became protected.";
            if (read_process(pid,&now) && now.start==start && !strcmp(now.name,p.name) && !protected(&now))
                result=pidfd_send_signal(fd,sig,NULL,0) ? g_strerror(errno) : "Signal sent.";
        }
    }
    if (fd>=0) close(fd);
    gtk_label_set_text(GTK_LABEL(status),result);
}

static void processes(void) {
    GDir *dir=g_dir_open("/proc",0,NULL);
    if (!dir) return;
    gint64 now=g_get_monotonic_time();
    double dt=(now-prev_us)/1e6;
    const char *entry;
    int pid=0;
    U born=0;
    selected(&pid,&born);
    g_autofree char *needle=g_utf8_casefold(gtk_entry_get_text(GTK_ENTRY(search)),-1);
    GHashTable *next=g_hash_table_new_full(g_direct_hash,g_direct_equal,NULL,g_free);
    gtk_list_store_clear(store);
    while ((entry=g_dir_read_name(dir))) {
        if (!g_ascii_isdigit(*entry)) continue;
        Process p={0};
        if (!read_process(atoi(entry),&p)) continue;
        gpointer key=GINT_TO_POINTER(p.pid);
        Process *old=g_hash_table_lookup(previous,key);
        double busy=0;
        if (old && old->start==p.start && dt>0 && p.ticks>=old->ticks)
            busy=(p.ticks-old->ticks)*100.0/(dt*ticks);
        g_hash_table_insert(next,key,g_memdup2(&p,sizeof p));
        g_autofree char *fold=g_utf8_casefold(p.name,-1);
        if (!strstr(fold,needle) && !strstr(entry,needle)) continue;
        GtkTreeIter row;
        gtk_list_store_insert_with_values(store,&row,-1,NAME,p.name,PID,p.pid,
            CPU,busy,RAM,p.rss,START,p.start,-1);
        if (pid==p.pid && born==p.start)
            gtk_tree_selection_select_iter(gtk_tree_view_get_selection(GTK_TREE_VIEW(tree)),&row);
    }
    g_dir_close(dir);
    g_hash_table_unref(previous);
    previous=next;
    prev_us=now;
}

static void decimal(GtkTreeViewColumn *c,GtkCellRenderer *r,GtkTreeModel *model,GtkTreeIter *it,gpointer data) {
    (void)c;
    double value;
    char buf[32];
    gtk_tree_model_get(model,it,GPOINTER_TO_INT(data),&value,-1);
    g_snprintf(buf,sizeof buf,"%.1f",value);
    g_object_set(r,"text",buf,NULL);
}

static gboolean plot(GtkWidget *area,cairo_t *cr,gpointer data) {
    (void)data;
    int w=gtk_widget_get_allocated_width(area),h=gtk_widget_get_allocated_height(area);
    cairo_set_source_rgba(cr,0.02,0.16,0.25,0.94);
    cairo_paint(cr);
    cairo_set_source_rgba(cr,.71,.95,1,.2);
    for (int i=1;i<5;i++){cairo_move_to(cr,0,i*h/5.);cairo_line_to(cr,w,i*h/5.);}
    cairo_stroke(cr);
    cairo_set_source_rgb(cr,.45,.84,.31);
    cairo_set_line_width(cr,2);
    for (int i=0;i<90;i++) cairo_line_to(cr,i*w/89.,(h-2)*(1-history[i]/100.)+1);
    cairo_stroke(cr);
    return FALSE;
}

static void io_counts(U *rx,U *tx,U *rd,U *wr) {
    char buf[1024],dev[80],path[140];
    FILE *f=fopen("/proc/net/dev","re");
    if (f) {
        while (fgets(buf,sizeof buf,f)) {
            char *p=strchr(buf,':');
            if (!p) continue;
            *p=0;
            if (!strcmp(g_strstrip(buf),"lo")) continue;
            U a,b;
            if (sscanf(p+1,"%"SCNu64" %*s %*s %*s %*s %*s %*s %*s %"SCNu64,&a,&b)==2) {
                *rx+=a; *tx+=b;
            }
        }
        fclose(f);
    }
    f=fopen("/proc/diskstats","re");
    if (!f) return;
    while (fgets(buf,sizeof buf,f)) {
        U a,b;
        if (sscanf(buf,"%*s %*s %79s %*s %*s %"SCNu64" %*s %*s %*s %"SCNu64,dev,&a,&b)!=3) continue;
        snprintf(path,sizeof path,"/sys/block/%s/device",dev);
        if (!access(path,F_OK)) {*rd+=a*512; *wr+=b*512;}
    }
    fclose(f);
}

static void sensors(GString *out,const char *pattern,const char *title,double scale,const char *suffix) {
    glob_t g={0};
    int n=0;
    g_string_append_printf(out,"\n%s    ",title);
    if (!glob(pattern,0,NULL,&g))
        for (size_t i=0;i<g.gl_pathc && n<12;i++) {
            char b[64];
            if (!line(g.gl_pathv[i],b,sizeof b)) continue;
            g_string_append_printf(out,"%.0f%s  ",g_ascii_strtod(b,NULL)/scale,suffix);
            n++;
        }
    if (!n) g_string_append(out,"Unavailable");
    globfree(&g);
}

static void performance(void) {
    static U last[1025][2],old[4];
    static gint64 prev=0;
    GString *out=g_string_new("");
    FILE *f=fopen("/proc/stat","re");
    char b[1024],cpu[32];
    if (f) {
        while (fgets(b,sizeof b,f) && !strncmp(b,"cpu",3)) {
            U a[8]={0},sum=0;
            if (sscanf(b,"%31s %"SCNu64" %"SCNu64" %"SCNu64" %"SCNu64" %"SCNu64" %"SCNu64" %"SCNu64" %"SCNu64,
                cpu,&a[0],&a[1],&a[2],&a[3],&a[4],&a[5],&a[6],&a[7])<5) continue;
            int id=cpu[3]?atoi(cpu+3)+1:0;
            if (id<0 || id>1024) continue;
            for (int i=0;i<8;i++) sum+=a[i];
            U idle=a[3]+a[4];
            double pct=0;
            if (last[id][0] && sum>last[id][0] && idle>=last[id][1])
                pct=CLAMP(100.-100.*(idle-last[id][1])/(sum-last[id][0]),0.,100.);
            last[id][0]=sum; last[id][1]=idle;
            if (!id) {
                memmove(history,history+1,89*sizeof(double));
                history[89]=pct;
                g_string_append_printf(out,"Processor    %.1f%%\n",pct);
            } else g_string_append_printf(out,"CPU %d  %.0f%%   %s",id-1,pct,id%5?"":"\n");
        }
        fclose(f);
    }
    U total=0,avail=0,swap=0,free_swap=0;
    f=fopen("/proc/meminfo","re");
    if (f) {
        while (fgets(b,sizeof b,f)) {
            if (sscanf(b,"MemTotal: %"SCNu64,&total)==1) continue;
            if (sscanf(b,"MemAvailable: %"SCNu64,&avail)==1) continue;
            if (sscanf(b,"SwapTotal: %"SCNu64,&swap)==1) continue;
            sscanf(b,"SwapFree: %"SCNu64,&free_swap);
        }
        fclose(f);
    }
    g_string_append_printf(out,"\n\nMemory    %lu / %lu MiB     Swap    %lu / %lu MiB\n",
        (total-avail)/1024,total/1024,(swap-free_swap)/1024,swap/1024);
    U current[4]={0};
    io_counts(&current[0],&current[1],&current[2],&current[3]);
    gint64 now=g_get_monotonic_time();
    double rates[4]={0};
    for (int i=0;i<4;i++){
        if (prev && now>prev && current[i]>=old[i])
            rates[i]=(current[i]-old[i])*1e6/1024/(now-prev);
        old[i]=current[i];
    }
    prev=now;
    g_string_append_printf(out,"Network    ↓ %.1f   ↑ %.1f KiB/s\nDisk    Read %.1f   Write %.1f KiB/s\n",
        rates[0],rates[1],rates[2],rates[3]);
    struct statvfs fs;
    if (!statvfs("/",&fs)) g_string_append_printf(out,"System volume    %.1f GiB available of %.1f GiB",
        fs.f_bavail*(double)fs.f_frsize/1073741824,fs.f_blocks*(double)fs.f_frsize/1073741824);
    sensors(out,"/sys/class/drm/card[0-9]*/device/gpu_busy_percent","GPU",1,"%");
    sensors(out,"/sys/class/hwmon/hwmon*/temp*_input","Sensors",1000,"°C");
    if (line("/proc/uptime",b,sizeof b)) {
        long s=atol(b);
        g_string_append_printf(out,"\nUptime    %ld h %ld min",s/3600,s/60%60);
    }
    gtk_label_set_text(GTK_LABEL(stats),out->str);
    g_string_free(out,TRUE);
    gtk_widget_queue_draw(graph);
}

static gboolean tick(gpointer data) {
    (void)data;
    if (!gtk_widget_get_mapped(window) ||
        (gdk_window_get_state(gtk_widget_get_window(window)) & GDK_WINDOW_STATE_ICONIFIED))
        return G_SOURCE_CONTINUE;
    int page=gtk_notebook_get_current_page(GTK_NOTEBOOK(pages));
    if (!page) processes();
    if (page==1) performance();
    return G_SOURCE_CONTINUE;
}

static void restart_timer(void);

static void refresh_on_switch(GtkNotebook *book, GtkWidget *page, guint number, gpointer data) {
    (void)book; (void)page; (void)number; (void)data;
    restart_timer();
}

static void restart_timer(void) {
    if (timer) { g_source_remove(timer); timer=0; }
    if (!gtk_widget_get_mapped(window) ||
        gtk_notebook_get_current_page(GTK_NOTEBOOK(pages))==2) return;
    timer=g_timeout_add_seconds(gtk_spin_button_get_value_as_int(GTK_SPIN_BUTTON(interval)),tick,NULL);
    tick(NULL);
}

static void startup_toggle(GtkToggleButton *btn,gpointer data) {
    const char *path=data;
    g_autoptr(GKeyFile) k=g_key_file_new();
    g_autoptr(GError) error=NULL;
    struct stat st;
    if (!lstat(path,&st) && S_ISREG(st.st_mode) && st.st_uid==getuid() &&
        g_key_file_load_from_file(k,path,G_KEY_FILE_KEEP_COMMENTS|G_KEY_FILE_KEEP_TRANSLATIONS,&error)) {
        gboolean on=gtk_toggle_button_get_active(btn);
        g_key_file_set_boolean(k,"Desktop Entry","Hidden",!on);
        if (g_key_file_has_key(k,"Desktop Entry","X-GNOME-Autostart-enabled",NULL))
            g_key_file_set_boolean(k,"Desktop Entry","X-GNOME-Autostart-enabled",on);
        if (g_key_file_save_to_file(k,path,&error)) return;
    }
    g_signal_handlers_block_by_func(btn,startup_toggle,data);
    gtk_toggle_button_set_active(btn,!gtk_toggle_button_get_active(btn));
    g_signal_handlers_unblock_by_func(btn,startup_toggle,data);
    gtk_widget_set_sensitive(GTK_WIDGET(btn),FALSE);
    gtk_label_set_text(GTK_LABEL(status),error?error->message:"Protected startup entry.");
}

static void timing_ready(GObject *source,GAsyncResult *result,gpointer data) {
    GtkLabel *label=GTK_LABEL(data);
    g_autofree char *out=NULL;
    gboolean ok=g_subprocess_communicate_utf8_finish(G_SUBPROCESS(source),result,&out,NULL,NULL);
    if (ok && g_subprocess_get_successful(G_SUBPROCESS(source)) && out && *g_strstrip(out))
        gtk_label_set_text(label,out);
    else
        gtk_label_set_text(label,"No activation timings available for this user session.");
    g_object_unref(label);
}

static void timings(GtkButton *button,gpointer data) {
    (void)button;
    GtkLabel *label=GTK_LABEL(data);
    g_autoptr(GSubprocess) query=g_subprocess_new(G_SUBPROCESS_FLAGS_STDOUT_PIPE |
        G_SUBPROCESS_FLAGS_STDERR_SILENCE,NULL,"/usr/bin/timeout","8",
        "/usr/bin/systemd-analyze","--user","--no-pager","blame",NULL);
    if (!query) {
        gtk_label_set_text(label,"Unable to read session timings.");
        return;
    }
    gtk_label_set_text(label,"Reading session timings…");
    g_subprocess_communicate_utf8_async(query,NULL,NULL,timing_ready,g_object_ref(label));
}

static void startup(GtkWidget *box) {
    g_autofree char *user=g_build_filename(g_get_user_config_dir(),"autostart",NULL);
    const char *dirs[]={user,"/etc/xdg/autostart",NULL};
    gtk_box_pack_start(GTK_BOX(box),gtk_label_new("Personal autostart • System entries are locked."),FALSE,FALSE,4);
    GtkWidget *measure=gtk_button_new_with_label("Show measured startup times");
    GtkWidget *timing=gtk_label_new("User service activation times only. Apps outside systemd have no timing.");
    gtk_label_set_xalign(GTK_LABEL(timing),0);
    gtk_label_set_selectable(GTK_LABEL(timing),TRUE);
    g_signal_connect(measure,"clicked",G_CALLBACK(timings),timing);
    gtk_box_pack_start(GTK_BOX(box),measure,FALSE,FALSE,0);
    gtk_box_pack_start(GTK_BOX(box),timing,FALSE,FALSE,4);
    for (int i=0;dirs[i];i++) {
        GDir *d=g_dir_open(dirs[i],0,NULL);
        if (!d) continue;
        const char *name;
        while ((name=g_dir_read_name(d))) {
            if (!g_str_has_suffix(name,".desktop")) continue;
            g_autofree char *path=g_build_filename(dirs[i],name,NULL);
            g_autofree char *over=g_build_filename(user,name,NULL);
            g_autofree char *system=g_build_filename(dirs[1],name,NULL);
            if (i && !access(over,F_OK)) continue;
            g_autoptr(GKeyFile) k=g_key_file_new();
            if (!g_key_file_load_from_file(k,path,G_KEY_FILE_NONE,NULL)) continue;
            const char *group="Desktop Entry";
            g_autofree char *title=g_key_file_get_locale_string(k,group,"Name",NULL,NULL);
            if (!title) continue;
            GtkWidget *btn=gtk_check_button_new_with_label(title);
            gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(btn),
                !g_key_file_get_boolean(k,group,"Hidden",NULL) &&
                (!g_key_file_has_key(k,group,"X-GNOME-Autostart-enabled",NULL) ||
                 g_key_file_get_boolean(k,group,"X-GNOME-Autostart-enabled",NULL)));
            gboolean locked=i || !access(system,F_OK) || g_str_has_prefix(name,"oscara") ||
                g_str_has_prefix(name,"xfce") || g_str_has_prefix(name,"org.xfce") ||
                g_file_test(path,G_FILE_TEST_IS_SYMLINK) ||
                g_key_file_has_key(k,group,"X-GNOME-Autostart-Phase",NULL);
            gtk_widget_set_sensitive(btn,!locked);
            gtk_widget_set_tooltip_text(btn,path);
            if (!locked) {
                g_object_set_data_full(G_OBJECT(btn),"path",path,g_free);
                g_signal_connect(btn,"toggled",G_CALLBACK(startup_toggle),path);
                path=NULL;
            }
            gtk_box_pack_start(GTK_BOX(box),btn,FALSE,FALSE,0);
        }
        g_dir_close(d);
    }
}

static GtkWidget *page(const char *name) {
    GtkWidget *v=gtk_box_new(GTK_ORIENTATION_VERTICAL,8);
    gtk_container_set_border_width(GTK_CONTAINER(v),10);
    gtk_notebook_append_page(GTK_NOTEBOOK(pages),v,gtk_label_new(name));
    return v;
}

static void scroll(GtkWidget *v,GtkWidget *child) {
    GtkWidget *sc=gtk_scrolled_window_new(NULL,NULL);
    gtk_container_add(GTK_CONTAINER(sc),child);
    gtk_box_pack_start(GTK_BOX(v),sc,TRUE,TRUE,0);
}

static void activate(GtkApplication *app,gpointer data) {
    (void)data;
    if (gtk_application_get_active_window(app)) {
        gtk_window_present(gtk_application_get_active_window(app));
        return;
    }
    window=gtk_application_window_new(app);
    gtk_window_set_title(GTK_WINDOW(window),"Oscara Task Manager");
    gtk_window_set_icon_name(GTK_WINDOW(window),"oscara-tasks");
    gtk_window_set_default_size(GTK_WINDOW(window),650,505);
    GtkWidget *v=gtk_box_new(GTK_ORIENTATION_VERTICAL,6);
    gtk_container_set_border_width(GTK_CONTAINER(v),8);
    gtk_container_add(GTK_CONTAINER(window),v);
    pages=gtk_notebook_new();
    gtk_box_pack_start(GTK_BOX(v),pages,TRUE,TRUE,0);
    GtkWidget *procs=page("Processes"),*perf=page("Performance"),*boot=page("Startup");
    GtkWidget *bar=gtk_box_new(GTK_ORIENTATION_HORIZONTAL,6);
    gtk_box_pack_start(GTK_BOX(procs),bar,FALSE,FALSE,0);
    search=gtk_search_entry_new();
    gtk_entry_set_placeholder_text(GTK_ENTRY(search),"Search by name or PID");
    gtk_box_pack_start(GTK_BOX(bar),search,TRUE,TRUE,0);
    for (int i=0;i<2;i++) {
        GtkWidget *btn=gtk_button_new_with_label(i?"Force stop":"End task");
        g_signal_connect(btn,"clicked",G_CALLBACK(terminate),GINT_TO_POINTER(i?SIGKILL:SIGTERM));
        gtk_container_add(GTK_CONTAINER(bar),btn);
    }
    store=gtk_list_store_new(FIELDS,G_TYPE_STRING,G_TYPE_INT,G_TYPE_DOUBLE,G_TYPE_DOUBLE,G_TYPE_UINT64);
    tree=gtk_tree_view_new_with_model(GTK_TREE_MODEL(store));
    const char *names[]={"Process","PID","CPU %","RAM (MiB)"};
    for (int i=0;i<4;i++) {
        GtkCellRenderer *r=gtk_cell_renderer_text_new();
        GtkTreeViewColumn *c=gtk_tree_view_column_new_with_attributes(names[i],r,"text",i,NULL);
        gtk_tree_view_column_set_sort_column_id(c,i);
        gtk_tree_view_column_set_expand(c,i==0);
        gtk_tree_view_column_set_resizable(c,TRUE);
        if (i>=CPU) gtk_tree_view_column_set_cell_data_func(c,r,decimal,GINT_TO_POINTER(i),NULL);
        gtk_tree_view_append_column(GTK_TREE_VIEW(tree),c);
    }
    gtk_tree_sortable_set_sort_column_id(GTK_TREE_SORTABLE(store),RAM,GTK_SORT_DESCENDING);
    scroll(procs,tree);
    graph=gtk_drawing_area_new();
    gtk_widget_set_size_request(graph,-1,100);
    g_signal_connect(graph,"draw",G_CALLBACK(plot),NULL);
    gtk_box_pack_start(GTK_BOX(perf),graph,FALSE,FALSE,0);
    stats=gtk_label_new("Sampling…");
    gtk_label_set_xalign(GTK_LABEL(stats),0);
    gtk_label_set_yalign(GTK_LABEL(stats),0);
    gtk_label_set_selectable(GTK_LABEL(stats),TRUE);
    scroll(perf,stats);
    GtkWidget *list=gtk_box_new(GTK_ORIENTATION_VERTICAL,4);
    scroll(boot,list);
    startup(list);
    GtkWidget *footer=gtk_box_new(GTK_ORIENTATION_HORIZONTAL,6);
    gtk_box_pack_start(GTK_BOX(v),footer,FALSE,FALSE,0);
    status=gtk_label_new("Process CPU uses 100% per core. Memory shows RSS.");
    gtk_label_set_ellipsize(GTK_LABEL(status),PANGO_ELLIPSIZE_END);
    gtk_box_pack_start(GTK_BOX(footer),status,TRUE,TRUE,0);
    gtk_container_add(GTK_CONTAINER(footer),gtk_label_new("Refresh (s)"));
    interval=gtk_spin_button_new_with_range(1,30,1);
    gtk_spin_button_set_value(GTK_SPIN_BUTTON(interval),2);
    gtk_container_add(GTK_CONTAINER(footer),interval);
    g_signal_connect_swapped(interval,"value-changed",G_CALLBACK(restart_timer),NULL);
    g_signal_connect_swapped(search,"search-changed",G_CALLBACK(processes),NULL);
    g_signal_connect_after(pages,"switch-page",G_CALLBACK(refresh_on_switch),NULL);
    g_signal_connect_swapped(window,"map",G_CALLBACK(restart_timer),NULL);
    g_signal_connect_swapped(window,"unmap",G_CALLBACK(restart_timer),NULL);
    gtk_widget_show_all(window);
    gtk_widget_grab_focus(search);
    restart_timer();
}

int main(int argc,char **argv) {
    previous=g_hash_table_new_full(g_direct_hash,g_direct_equal,NULL,g_free);
    ticks=sysconf(_SC_CLK_TCK);
    page_size=sysconf(_SC_PAGESIZE);
    GtkApplication *app=gtk_application_new("org.horizonware.Oscara.Tasks",G_APPLICATION_DEFAULT_FLAGS);
    g_signal_connect(app,"activate",G_CALLBACK(activate),NULL);
    int rc=g_application_run(G_APPLICATION(app),argc,argv);
    if (timer) g_source_remove(timer);
    g_clear_object(&store);
    g_hash_table_unref(previous);
    g_object_unref(app);
    return rc;
}
