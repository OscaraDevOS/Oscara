// Build against GTK 3 as an ordinary user. Run only with tests/native-task.
#define main oscara_gui_main
#include "../config/beta10/taskmanager/manager.c"
#undef main
#include <sys/wait.h>

static gboolean confirm(gpointer arg) {
    GList *windows=gtk_window_list_toplevels();
    for (GList *i=windows;i;i=i->next)
        if (GTK_IS_MESSAGE_DIALOG(i->data))
            gtk_dialog_response(GTK_DIALOG(i->data),GPOINTER_TO_INT(arg));
    g_list_free(windows);
    return G_SOURCE_REMOVE;
}

int main(int argc,char **argv) {
    g_assert_nonnull(getenv("OSCARA_TEST_PROFILE"));
    gtk_init(&argc,&argv);
    previous=g_hash_table_new_full(g_direct_hash,g_direct_equal,NULL,g_free);
    ticks=sysconf(_SC_CLK_TCK);
    page_size=sysconf(_SC_PAGESIZE);
    Process me;
    g_assert_true(read_process(getpid(),&me));
    g_assert_true(protected(&me));
    GtkApplication *app=gtk_application_new("org.horizonware.TestTasks",G_APPLICATION_NON_UNIQUE);
    g_assert_true(g_application_register(G_APPLICATION(app),NULL,NULL));
    activate(app,NULL);
    for (int i=0;i<2;i++) {
        int fd[2];
        g_assert_cmpint(pipe(fd),==,0);
        pid_t child=fork();
        if (!child) {
            close(fd[0]);
            alarm(10);
            if (write(fd[1],"a",1)!=1) _exit(1);
            for (;;) pause();
        }
        g_assert_cmpint(child,>,1);
        char ready;
        close(fd[1]);
        g_assert_cmpint(read(fd[0],&ready,1),==,1);
        close(fd[0]);
        Process owned;
        g_assert_true(read_process(child,&owned));
        g_assert_false(protected(&owned));
        char digits[24];
        snprintf(digits,sizeof digits,"%d",child);
        gtk_entry_set_text(GTK_ENTRY(search),digits);
        processes();
        GtkTreeIter row;
        gboolean found=gtk_tree_model_get_iter_first(GTK_TREE_MODEL(store),&row);
        int pid;
        while (found) {
            gtk_tree_model_get(GTK_TREE_MODEL(store),&row,PID,&pid,-1);
            if (pid==child) break;
            found=gtk_tree_model_iter_next(GTK_TREE_MODEL(store),&row);
        }
        g_assert_true(found);
        gtk_tree_selection_select_iter(gtk_tree_view_get_selection(GTK_TREE_VIEW(tree)),&row);
        int sig=i?SIGKILL:SIGTERM;
        g_idle_add(confirm,GINT_TO_POINTER(GTK_RESPONSE_CANCEL));
        terminate(NULL,GINT_TO_POINTER(sig));
        g_assert_cmpint(kill(child,0),==,0);
        g_idle_add(confirm,GINT_TO_POINTER(GTK_RESPONSE_OK));
        terminate(NULL,GINT_TO_POINTER(sig));
        int rc;
        waitpid(child,&rc,0);
        g_assert_true(WIFSIGNALED(rc));
        g_assert_cmpint(WTERMSIG(rc),==,sig);
    }
    performance();
    performance();
    g_assert_nonnull(strstr(gtk_label_get_text(GTK_LABEL(stats)),"Uptime"));
    GtkWidget *boot=gtk_notebook_get_nth_page(GTK_NOTEBOOK(pages),2);
    GList *children=gtk_container_get_children(GTK_CONTAINER(boot));
    GtkWidget *view=gtk_bin_get_child(GTK_BIN(children->data));
    GtkWidget *list=gtk_bin_get_child(GTK_BIN(view));
    g_list_free(children);
    children=gtk_container_get_children(GTK_CONTAINER(list));
    gboolean changed=FALSE;
    for (GList *i=children;i;i=i->next) {
        GtkWidget *b=i->data;
        if (!GTK_IS_CHECK_BUTTON(b))continue;
        if (!strcmp(gtk_button_get_label(GTK_BUTTON(b)),"Disposable test")) {
            gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(b),FALSE);
            changed=TRUE;
        } else g_assert_false(gtk_widget_get_sensitive(b));
    }
    g_list_free(children);
    g_assert_true(changed);
    puts("PASS self protection, process filtering, cancel, TERM and KILL on spawned children, performance and startup locks");
    return 0;
}
