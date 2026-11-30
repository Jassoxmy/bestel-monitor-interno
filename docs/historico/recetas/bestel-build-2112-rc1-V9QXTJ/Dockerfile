FROM bestel-monitor:2.1.11
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    pkg=libgstreamer-plugins-good1.0-0; \
    apt-get -s remove "$pkg" > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Eq '^0 upgraded, 0 newly installed, 1 to remove and ' /tmp/plan; \
    test "$(awk '/^Remv / {print $2}' /tmp/plan)" = "$pkg"; \
    apt-get -y remove "$pkg"; \
    apt-get check; \
    rm -f /tmp/plan
USER 1000:1000
