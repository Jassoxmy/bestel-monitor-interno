FROM bestel-monitor:2.1.12-rc2
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    set -- libopenjp2-7 libvpl2; \
    apt-get -s remove "$@" > /tmp/plan; \
    grep -E '^[0-9]+ upgraded,|^(Remv|Inst|Conf) ' /tmp/plan; \
    grep -Eq '^0 upgraded, 0 newly installed, 2 to remove and ' /tmp/plan; \
    awk '/^Remv / {print $2}' /tmp/plan | sort > /tmp/retiro; \
    printf '%s\n' "$@" | sort | cmp - /tmp/retiro; \
    apt-get -y remove "$@"; \
    apt-get check; \
    rm -f /tmp/plan /tmp/retiro
USER 1000:1000
