FROM bestel-monitor:2.1.12-rc8
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    printf '%s\n' libpocketsphinx3 libpulse0 libsndfile1 libsphinxbase3t64 | sort > /tmp/esperados; \
    apt-get -s remove libsndfile1 > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Eq '^0 upgraded, 0 newly installed, 4 to remove and 0 not upgraded\.$' /tmp/plan; \
    awk '/^Remv / {print $2}' /tmp/plan | sort > /tmp/previstos; \
    diff -u /tmp/esperados /tmp/previstos; \
    apt-get -y remove libsndfile1; \
    apt-get check; \
    dpkg-query -W -f='${Package} ${db:Status-Status}\n' > /tmp/inventario; \
    while read -r pkg; do \
      if grep -Fxq "$pkg installed" /tmp/inventario; then echo "Sigue instalado: $pkg"; exit 1; fi; \
      echo "RETIRO VERIFICADO: $pkg"; \
    done < /tmp/esperados; \
    rm -f /tmp/esperados /tmp/previstos /tmp/plan /tmp/inventario
USER 1000:1000
