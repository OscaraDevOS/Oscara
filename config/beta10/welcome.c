/* The existing Oscara Welcome screen without a resident Python interpreter. */
#include <gtk/gtk.h>
#include <malloc.h>
#include <string.h>

typedef struct {
    const char *label, *icon, *fallback;
    char *args[3];
} Action;

#define SUITE "/usr/lib/oscara/"
#define SHARE "/usr/share/oscara/"
#define LOGO "/usr/share/icons/hicolor/128x128/apps/oscara.png"

static Action actions[] = {
    {"Theme Manager", "oscara-personalize", "oscara", {"/usr/bin/oscara-themes"}},
    {"Control Center", "oscara-settings", "preferences-system", {SUITE "settings"}},
    {"Update Manager", "oscara-updates", "system-software-update", {SUITE "center", "updates"}},
    {"Files", "oscara-files", "system-file-manager", {SUITE "aquamarine", "libraries"}},
    {"Test installer in VM", "oscara-install", "system-software-install", {"/bin/sh", SHARE "installer/launch"}},
    {"Recovery Assistant", "oscara-recovery", "oscara", {"/usr/bin/python3", SHARE "recovery.py"}},
    {"Oscara Store", "oscara-software", "synaptic", {SUITE "renaissance", "store"}},
    {"Network Connections", "oscara-browser", "network-wired", {SUITE "network"}}
};

static gboolean live, first_run;
static char *marker;

static void child_done(GPid pid, gint status, gpointer hold) {
    (void)status;
    g_spawn_close_pid(pid);
    if (hold) g_application_release(G_APPLICATION(hold));
}

static void launch(GtkButton *button, gpointer status) {
    Action *item = g_object_get_data(G_OBJECT(button), "action");
    g_autoptr(GError) error = NULL;
    // Default GLib spawning double-forks. pkexec correctly refuses an
    // orphaned installer. Keep our direct child and reap it asynchronously.
    GPid child;
    if (g_spawn_async(NULL, item->args, NULL, G_SPAWN_DO_NOT_REAP_CHILD, NULL, NULL, &child, &error)) {
        GApplication *hold = NULL;
        if (g_strcmp0(item->args[1], SHARE "installer/launch") == 0) {
            hold = g_application_get_default();
            g_application_hold(hold);
        }
        g_child_watch_add(child, child_done, hold);
        gtk_widget_hide(status);
    } else {
        gtk_label_set_text(GTK_LABEL(status), error->message);
        gtk_widget_show(status);
    }
}

static void pack(GtkWidget *box, GtkWidget *child, gboolean expand) {
    gtk_box_pack_start(GTK_BOX(box), child, expand, expand, 0);
}

static GtkWidget *label(const char *text) {
    GtkWidget *w = gtk_label_new(text);
    gtk_label_set_xalign(GTK_LABEL(w), 0);
    gtk_label_set_line_wrap(GTK_LABEL(w), TRUE);
    return w;
}

static GtkWidget *action_button(Action *item, GtkWidget *status) {
    GtkWidget *button = gtk_button_new();
    gtk_style_context_add_class(gtk_widget_get_style_context(button), "oscara-welcome-action");
    GtkWidget *row = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 10);
    g_object_set(row, "margin", 7, NULL);
    const char *name = gtk_icon_theme_has_icon(gtk_icon_theme_get_default(), item->icon)
        ? item->icon : item->fallback;
    GtkWidget *image = gtk_image_new_from_icon_name(name, GTK_ICON_SIZE_DIALOG);
    gtk_image_set_pixel_size(GTK_IMAGE(image), 30);
    pack(row, image, FALSE);
    pack(row, label(item->label), TRUE);
    gtk_container_add(GTK_CONTAINER(button), row);
    gtk_widget_set_size_request(button, -1, 47);
    g_object_set_data(G_OBJECT(button), "action", item);
    g_signal_connect(button, "clicked", G_CALLBACK(launch), status);
    return button;
}

static void activate(GtkApplication *app, gpointer unused) {
    (void)unused;
    GtkWindow *existing = gtk_application_get_active_window(app);
    if (existing) {
        gtk_window_present(existing);
        return;
    }
    GtkWidget *window = gtk_application_window_new(app);
    gtk_window_set_title(GTK_WINDOW(window), "Welcome to Oscara");
    gtk_window_set_default_size(GTK_WINDOW(window), 656, 410);
    gtk_window_set_position(GTK_WINDOW(window), GTK_WIN_POS_CENTER);
    gtk_window_set_icon_from_file(GTK_WINDOW(window), LOGO, NULL);
    GtkWidget *content = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_container_add(GTK_CONTAINER(window), content);
    GtkWidget *hero = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 14);
    gtk_style_context_add_class(gtk_widget_get_style_context(hero), "oscara-welcome-hero");
    gtk_widget_set_size_request(hero, -1, 112);
    pack(content, hero, FALSE);
    g_autoptr(GdkPixbuf) pix = gdk_pixbuf_new_from_file_at_scale(LOGO, 64, 64, TRUE, NULL);
    GtkWidget *logo = gtk_image_new_from_pixbuf(pix);
    gtk_widget_set_margin_start(logo, 22);
    pack(hero, logo, FALSE);
    GtkWidget *heading = label(NULL);
    gtk_label_set_markup(GTK_LABEL(heading), "<span size='x-large' weight='bold'>Welcome to Oscara OS</span>");
    pack(hero, heading, TRUE);

    GtkWidget *surface = gtk_box_new(GTK_ORIENTATION_VERTICAL, 0);
    gtk_style_context_add_class(gtk_widget_get_style_context(surface), "oscara-welcome-body");
    pack(content, surface, TRUE);
    GtkWidget *body = gtk_box_new(GTK_ORIENTATION_VERTICAL, 14);
    g_object_set(body, "margin", 18, NULL);
    pack(surface, body, TRUE);
    GtkWidget *intro = label(live
        ? "Beta 10  ·  Horizonware\nChoose a theme or explore Recovery. Live changes reset on reboot. Use a disposable VM for installation tests."
        : "Beta 10  ·  Horizonware\nChoose a profile in Personalize. You can change it at any time.");
    gtk_label_set_max_width_chars(GTK_LABEL(intro), 72);
    pack(body, intro, FALSE);
    GtkWidget *grid = gtk_grid_new();
    gtk_grid_set_column_spacing(GTK_GRID(grid), 10);
    gtk_grid_set_row_spacing(GTK_GRID(grid), 8);
    gtk_grid_set_column_homogeneous(GTK_GRID(grid), TRUE);
    pack(body, grid, FALSE);
    GtkWidget *status = label(NULL);
    gtk_widget_set_no_show_all(status, TRUE);
    pack(body, status, FALSE);
    int index = 0;
    for (size_t i = 0; i < G_N_ELEMENTS(actions); i++) {
        Action *a = &actions[i];
        if (!strcmp(a->args[0], "/bin/sh") && (!live || !g_file_test(a->args[1], G_FILE_TEST_IS_REGULAR)))
            continue;
        gtk_grid_attach(GTK_GRID(grid), action_button(a, status), index%2, index/2, 1, 1);
        index++;
    }
    gtk_widget_show_all(window);
    if (first_run) {
        g_autofree char *dir = g_path_get_dirname(marker);
        if (!g_mkdir_with_parents(dir, 0700))
            g_file_set_contents(marker, "", 0, NULL);
    }
    malloc_trim(0);
}

int main(int argc, char **argv) {
    first_run = argc == 2 && !strcmp(argv[1], "--first-run");
    g_autofree char *cmdline = NULL;
    if (!g_file_get_contents("/proc/cmdline", &cmdline, NULL, NULL)) return 1;
    g_auto(GStrv) args = g_strsplit_set(cmdline, " \t\n", -1);
    live = g_strv_contains((const gchar *const *)args, "boot=live");
    g_autofree char *path = g_build_filename(g_get_user_config_dir(), "oscara", "welcome-seen", NULL);
    marker = path;
    if (first_run && (g_file_test(marker, G_FILE_TEST_EXISTS) ||
                      g_strv_contains((const gchar *const *)args, "oscara.recovery=1"))) return 0;
    g_autoptr(GtkApplication) app = gtk_application_new("org.oscara.Welcome", G_APPLICATION_DEFAULT_FLAGS);
    g_signal_connect(app, "activate", G_CALLBACK(activate), NULL);
    return g_application_run(G_APPLICATION(app), 1, argv);
}
