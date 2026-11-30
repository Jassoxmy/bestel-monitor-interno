FROM bestel-monitor:2.1.12-rc6
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    set -- glib-networking glib-networking-services libproxy1v5 libduktape207; \
    apt-get -s remove libduktape207 > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Eq '^0 upgraded, 0 newly installed, 4 to remove and ' /tmp/plan; \
    awk '/^Remv / {print $2}' /tmp/plan | sort > /tmp/retiro; \
    printf '%s\n' "$@" | sort | cmp - /tmp/retiro; \
    apt-get -y remove libduktape207; \
    apt-get check; \
    for pkg do \
      estado="$(dpkg-query -W -f='${db:Status-Status}' "$pkg" 2>/dev/null)" || { \
        rc=$?; test "$rc" -eq 1 || exit "$rc"; estado=ausente; \
      }; \
      case "$estado" in \
        ausente|not-installed|config-files) echo "RETIRO VERIFICADO: $pkg" ;; \
        *) echo "Estado inesperado: $pkg = $estado"; exit 1 ;; \
      esac; \
    done; \
    test "$(dpkg-query -W -f='${db:Status-Status}' glib-networking-common)" = installed; \
    rm -f /tmp/plan /tmp/retiro
USER 1000:1000
