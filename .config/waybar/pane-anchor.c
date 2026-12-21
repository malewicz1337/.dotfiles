#include <gtk/gtk.h>
#include <gtk-layer-shell.h>

/* Waybar unsets both horizontal anchors for a content-sized top bar. */
static gboolean anchor_pane(GSignalInvocationHint *hint, guint count,
                            const GValue *params, gpointer data) {
    GtkWidget *widget = g_value_get_object(params);
    if (!GTK_IS_WINDOW(widget) || !gtk_layer_is_layer_window(GTK_WINDOW(widget)))
        return TRUE;

    GtkWindow *window = GTK_WINDOW(widget);
    const char *name = gtk_layer_get_namespace(window);
    if (g_strcmp0(name, "pane-left") == 0)
        gtk_layer_set_anchor(window, GTK_LAYER_SHELL_EDGE_LEFT, TRUE);
    else if (g_strcmp0(name, "pane-right") == 0)
        gtk_layer_set_anchor(window, GTK_LAYER_SHELL_EDGE_RIGHT, TRUE);
    return TRUE;
}

G_MODULE_EXPORT void gtk_module_init(gint *argc, gchar ***argv) {
    gpointer widget_class = g_type_class_ref(GTK_TYPE_WIDGET);
    g_signal_add_emission_hook(g_signal_lookup("realize", GTK_TYPE_WIDGET),
                               0, anchor_pane, NULL, NULL);
    g_type_class_unref(widget_class);
}
