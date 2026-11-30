FROM bestel-monitor:2.1.13-rc2
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    printf '%s\n' libldap2 libsasl2-2 libsasl2-modules libsasl2-modules-db | sort > /tmp/esperados; \
    apt-get -s remove libsasl2-2 libsasl2-modules libsasl2-modules-db > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Fxq '0 upgraded, 0 newly installed, 4 to remove and 0 not upgraded.' /tmp/plan; \
    awk '/^Remv / {print $2}' /tmp/plan | sort > /tmp/previstos; \
    diff -u /tmp/esperados /tmp/previstos; \
    apt-get -y remove libsasl2-2 libsasl2-modules libsasl2-modules-db; \
    apt-get check; \
    dpkg-query -W -f='${Package} ${db:Status-Status}\n' > /tmp/inventario; \
    while read -r pkg; do \
      if grep -Fxq "$pkg installed" /tmp/inventario; then echo "Sigue instalado: $pkg"; exit 1; fi; \
      echo "RETIRO VERIFICADO: $pkg"; \
    done < /tmp/esperados; \
    rm -f /tmp/esperados /tmp/previstos /tmp/plan /tmp/inventario
USER 1000:1000
