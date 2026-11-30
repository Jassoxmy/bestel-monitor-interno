FROM bestel-monitor:2.1.12-rc3
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    pkg=libsrt1.5-gnutls; \
    tls_antes="$(dpkg-query -W -f='${Status} ${Version}' libgnutls30t64)"; \
    apt-get -s remove "$pkg" > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Eq '^0 upgraded, 0 newly installed, 1 to remove and ' /tmp/plan; \
    test "$(awk '/^Remv / {print $2}' /tmp/plan)" = "$pkg"; \
    apt-get -y remove "$pkg"; \
    apt-get check; \
    test "$(dpkg-query -W -f='${Status} ${Version}' libgnutls30t64)" = "$tls_antes"; \
    rm -f /tmp/plan
USER 1000:1000
