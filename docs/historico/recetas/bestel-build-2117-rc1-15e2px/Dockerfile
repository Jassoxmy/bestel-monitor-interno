FROM bestel-monitor:2.1.16
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    tmp=$(mktemp -d); \
    printf '%s\n' dbus-user-session dconf-gsettings-backend dconf-service \
      gsettings-desktop-schemas libcryptsetup12 libdevmapper1.02.1 \
      libgtk-3-common libgtk-4-common libpam-systemd systemd systemd-sysv \
      | sort > "$tmp/esperados"; \
    apt-get -s remove libdevmapper1.02.1 > "$tmp/plan"; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' "$tmp/plan"; \
    grep -Fxq '0 upgraded, 0 newly installed, 11 to remove and 0 not upgraded.' "$tmp/plan"; \
    awk '/^Remv / {print $2}' "$tmp/plan" | sort > "$tmp/previstos"; \
    diff -u "$tmp/esperados" "$tmp/previstos"; \
    inventario() { \
      dpkg-query -W -f='${Package} ${db:Status-Status} ${Version}\n' > "$tmp/dpkg"; \
      awk '$2=="installed" {print $1, $3}' "$tmp/dpkg" | sort; \
    }; \
    inventario > "$tmp/antes"; \
    apt-get -y remove libdevmapper1.02.1; \
    apt-get check; \
    inventario > "$tmp/despues"; \
    awk 'NR==FNR {retirar[$1]=1; next} !($1 in retirar)' \
      "$tmp/esperados" "$tmp/antes" > "$tmp/inventario-esperado"; \
    diff -u "$tmp/inventario-esperado" "$tmp/despues"; \
    echo 'RETIRO VERIFICADO: los otros paquetes instalados conservan sus versiones.'; \
    rm -rf -- "$tmp"
USER 1000:1000
