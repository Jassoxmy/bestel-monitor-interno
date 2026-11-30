FROM bestel-monitor:2.1.18
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    pkg=libevent-2.1-7t64; \
    inventario() { dpkg-query -W -f='${Package} ${Architecture} ${Version} ${db:Status-Status}\n' > "$1.raw"; awk '$4=="installed"' "$1.raw" | sort > "$1"; }; \
    inventario /tmp/antes; \
    grep -q "^$pkg " /tmp/antes; \
    apt-get -s remove "$pkg" > /tmp/plan; \
    test "$(awk '/^(Remv|Inst|Conf) / {print $1, $2}' /tmp/plan)" = "Remv $pkg"; \
    apt-get -y remove "$pkg"; \
    apt-get check; \
    inventario /tmp/despues; \
    awk -v p="$pkg" '$1!=p' /tmp/antes > /tmp/esperado; \
    diff -u /tmp/esperado /tmp/despues; \
    rm -f /tmp/antes /tmp/antes.raw /tmp/despues /tmp/despues.raw /tmp/esperado /tmp/plan; \
    echo 'RETIRO VERIFICADO: solo libevent-2.1-7t64'
USER 1000:1000
