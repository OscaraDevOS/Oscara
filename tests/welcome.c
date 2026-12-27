/* Exercise the real GTK widgets with a recorder instead of launching tools. */
#include <gtk/gtk.h>
static char **record;

static gboolean record_launch(const gchar *dir, gchar **args, gchar **env,
        GSpawnFlags flags, GSpawnChildSetupFunc setup, gpointer data,
        GPid *pid, GError **error) {
    (void)dir; (void)env; (void)flags; (void)setup; (void)data; (void)pid;
    g_assert_true((flags & G_SPAWN_DO_NOT_REAP_CHILD) != 0);
    g_assert_nonnull(pid);
    record = args;
    g_set_error_literal(error, G_SPAWN_ERROR, G_SPAWN_ERROR_NOENT, "test failure");
    return FALSE;
}

#define g_spawn_async record_launch
#define main welcome_main
#include "../config/beta10/welcome.c"
#undef main

static int buttons;
static GtkWidget *status_label;
static void visit(GtkWidget *widget, gpointer data) {
    if (GTK_IS_BUTTON(widget)) {
        Action *a = g_object_get_data(G_OBJECT(widget), "action");
        g_assert_nonnull(a);
        record = NULL;
        gtk_button_clicked(GTK_BUTTON(widget));
        g_assert_true(record == a->args);
        g_assert_true(g_path_is_absolute(record[0]));
        if (!live) g_assert_cmpstr(record[0], !=, "/bin/sh");
        buttons++;
    } else if (GTK_IS_LABEL(widget) && gtk_widget_get_no_show_all(widget)) {
        status_label = widget;
    } else if (GTK_IS_CONTAINER(widget)) {
        gtk_container_foreach(GTK_CONTAINER(widget), visit, data);
    }
}

int main(void) {
    g_autoptr(GtkApplication) app = gtk_application_new("org.oscara.WelcomeTest", G_APPLICATION_NON_UNIQUE);
    g_assert_true(g_application_register(G_APPLICATION(app), NULL, NULL));
    g_autofree char *path = g_build_filename(g_get_user_config_dir(), "oscara", "welcome-seen", NULL);
    marker = path;
    first_run = TRUE;
    activate(app, NULL);
    GtkWindow *window = gtk_application_get_active_window(app);
    g_assert_nonnull(window);
    activate(app, NULL);
    g_assert_cmpuint(g_list_length(gtk_application_get_windows(app)), ==, 1);
    g_assert_true(g_file_test(marker, G_FILE_TEST_IS_REGULAR));
    visit(GTK_WIDGET(window), NULL);
    g_assert_cmpint(buttons, ==, 7);
    g_assert_nonnull(status_label);
    g_assert_true(gtk_widget_get_visible(status_label));
    g_assert_cmpstr(gtk_label_get_text(GTK_LABEL(status_label)), ==, "test failure");
    gtk_widget_destroy(GTK_WIDGET(window));
    g_print("PASS Welcome launcher actions, error feedback, single window and first-run marker\n");
    return 0;
}
