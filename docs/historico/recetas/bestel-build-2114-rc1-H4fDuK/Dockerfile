FROM bestel-monitor:2.1.13
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    pkg=libxslt1.1; \
    apt-get -s remove "$pkg" > /tmp/plan-xslt; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan-xslt; \
    grep -Fxq '0 upgraded, 0 newly installed, 1 to remove and 0 not upgraded.' /tmp/plan-xslt; \
    test "$(awk '/^Remv / {print $2}' /tmp/plan-xslt)" = "$pkg"; \
    apt-get -y remove "$pkg"; \
    apt-get check; \
    dpkg-query -W -f='${Package} ${db:Status-Status}\n' > /tmp/inventario-xslt; \
    if grep -Fxq "$pkg installed" /tmp/inventario-xslt; then \
      echo "ERROR: $pkg sigue instalado"; exit 1; \
    fi; \
    rm -f /tmp/plan-xslt /tmp/inventario-xslt; \
    echo "RETIRO VERIFICADO: $pkg"
USER 1000:1000
