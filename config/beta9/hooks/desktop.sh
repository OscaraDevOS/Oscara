#!/bin/sh
set -eu
share="${1:-/}/usr/share"
for theme in Oscara Oscara-Dark Oscara-Low; do
    target="$share/themes/$theme/gtk-3.0/beta9-panel.css"
    cp "$share/oscara/aqua/beta9-panel.css" "$target"
    if [ "$theme" = Oscara-Low ]; then
        printf '%s\n' '.xfce4-panel.background, .xfce4-panel.background .tasklist button { background: #114d76; box-shadow: none; }' \
            '.xfce4-panel.background button { transition: none; }' >> "$target"
    fi
    stylesheet="$share/themes/$theme/gtk-3.0/gtk.css"
    rule='@import url("beta9-panel.css");'
    if ! grep -Fqx "$rule" "$stylesheet"; then
        printf '\n%s\n' "$rule" >> "$stylesheet"
    fi
done
