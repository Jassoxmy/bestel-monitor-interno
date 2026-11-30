FROM bestel-monitor:2.1.14
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    printf '%s\n' humanity-icon-theme adwaita-icon-theme ubuntu-mono \
      gtk-update-icon-cache librsvg2-2 libgtk-4-1 libgtk-3-0t64 \
      libgdk-pixbuf-2.0-0 libgdk-pixbuf2.0-common | sort > /tmp/esperados; \
    apt-get -s remove libgdk-pixbuf-2.0-0 libgdk-pixbuf2.0-common > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Fxq '0 upgraded, 0 newly installed, 9 to remove and 0 not upgraded.' /tmp/plan; \
    awk '/^Remv / {print $2}' /tmp/plan | sort > /tmp/previstos; \
    diff -u /tmp/esperados /tmp/previstos; \
    apt-get -y remove libgdk-pixbuf-2.0-0 libgdk-pixbuf2.0-common; \
    apt-get check; \
    dpkg-query -W -f='${Package} ${db:Status-Status}\n' > /tmp/inventario; \
    while read -r pkg; do \
      if grep -Fxq "$pkg installed" /tmp/inventario; then echo "Sigue instalado: $pkg"; exit 1; fi; \
      echo "RETIRO VERIFICADO: $pkg"; \
    done < /tmp/esperados; \
    rm -f /tmp/esperados /tmp/previstos /tmp/plan /tmp/inventario
USER 1000:1000
