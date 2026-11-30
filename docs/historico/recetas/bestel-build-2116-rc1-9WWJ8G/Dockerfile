FROM bestel-monitor:2.1.15
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    pkg=libcups2t64; \
    apt-get -s remove "$pkg" > /tmp/plan-cups; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan-cups; \
    grep -Fxq '0 upgraded, 0 newly installed, 1 to remove and 0 not upgraded.' /tmp/plan-cups; \
    test "$(awk '/^Remv / {print $2}' /tmp/plan-cups)" = "$pkg"; \
    apt-get -y remove "$pkg"; \
    apt-get check; \
    dpkg-query -W -f='${Package} ${db:Status-Status}\n' > /tmp/inventario-cups; \
    if grep -Fxq "$pkg installed" /tmp/inventario-cups; then \
      echo "ERROR: $pkg sigue instalado"; exit 1; \
    fi; \
    rm -f /tmp/plan-cups /tmp/inventario-cups; \
    echo "RETIRO VERIFICADO: $pkg"
USER 1000:1000
