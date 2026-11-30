FROM bestel-monitor:2.1.19
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    pkgs='gstreamer1.0-plugins-base libgstreamer-gl1.0-0 libgstreamer-plugins-base1.0-0'; \
    tmp=$(mktemp -d); \
    inventario() { \
      dpkg-query -W -f='${Package} ${Architecture} ${Version} ${db:Status-Status}\n' > "$tmp/raw"; \
      awk '$4=="installed"' "$tmp/raw" | sort > "$1"; \
    }; \
    inventario "$tmp/antes"; \
    for p in $pkgs; do grep -q "^$p " "$tmp/antes"; done; \
    printf '%s\n' $pkgs | sort > "$tmp/solicitados"; \
    apt-get -s remove $pkgs > "$tmp/plan"; \
    awk '/^Remv / {print $2}' "$tmp/plan" | sort > "$tmp/retiros"; \
    diff -u "$tmp/solicitados" "$tmp/retiros"; \
    if grep -Eq '^(Inst|Conf) ' "$tmp/plan"; then cat "$tmp/plan"; exit 1; fi; \
    apt-get -y remove $pkgs; \
    apt-get check; \
    inventario "$tmp/despues"; \
    awk 'NR==FNR {quitar[$1]=1; next} !($1 in quitar)' \
      "$tmp/solicitados" "$tmp/antes" > "$tmp/esperado"; \
    diff -u "$tmp/esperado" "$tmp/despues"; \
    for p in $pkgs; do echo "RETIRO VERIFICADO: $p"; done; \
    echo 'Los demás paquetes conservan sus versiones.'; \
    rm -rf "$tmp"
USER 1000:1000
