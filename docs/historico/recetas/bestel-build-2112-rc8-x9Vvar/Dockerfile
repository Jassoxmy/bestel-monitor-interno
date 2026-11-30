FROM bestel-monitor:2.1.12-rc7
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    pkg=glib-networking-common; \
    apt-get -s remove "$pkg" > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Eq '^0 upgraded, 0 newly installed, 1 to remove and ' /tmp/plan; \
    test "$(awk '/^Remv / {print $2}' /tmp/plan)" = "$pkg"; \
    apt-get -y remove "$pkg"; \
    apt-get check; \
    estado="$(dpkg-query -W -f='${db:Status-Status}' "$pkg" 2>/dev/null)" || { \
      rc=$?; test "$rc" -eq 1 || exit "$rc"; estado=ausente; \
    }; \
    case "$estado" in \
      ausente|not-installed|config-files) echo "RETIRO VERIFICADO: $pkg" ;; \
      *) echo "Estado inesperado: $estado"; exit 1 ;; \
    esac; \
    rm -f /tmp/plan
USER 1000:1000
