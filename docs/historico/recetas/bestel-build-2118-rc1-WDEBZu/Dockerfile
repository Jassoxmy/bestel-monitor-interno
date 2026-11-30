FROM bestel-monitor:2.1.17
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    tmp=$(mktemp -d); \
    set -- libavahi-client3 libavahi-common3 libavahi-common-data; \
    printf '%s\n' "$@" | sort > "$tmp/esperados"; \
    apt-get -s remove "$@" > "$tmp/plan"; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' "$tmp/plan"; \
    grep -Fxq '0 upgraded, 0 newly installed, 3 to remove and 0 not upgraded.' "$tmp/plan"; \
    awk '/^Remv / {print $2}' "$tmp/plan" | sort > "$tmp/previstos"; \
    diff -u "$tmp/esperados" "$tmp/previstos"; \
    apt-get -y remove "$@"; \
    apt-get check; \
    dpkg-query -W -f='${Package} ${db:Status-Status}\n' > "$tmp/inventario"; \
    for pkg in "$@"; do \
      if grep -Fxq "$pkg installed" "$tmp/inventario"; then echo "Sigue instalado: $pkg"; exit 1; fi; \
      echo "RETIRO VERIFICADO: $pkg"; \
    done; \
    rm -rf -- "$tmp"
USER 1000:1000
