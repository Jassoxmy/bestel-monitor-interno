FROM bestel-monitor:2.1.10
USER root
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    apt-get -s remove libzvbi-common libzvbi0t64 > /tmp/zvbi-plan; \
    grep -Eq '^0 upgraded, 0 newly installed, 2 to remove and ' /tmp/zvbi-plan; \
    awk '/^Remv / {print $2}' /tmp/zvbi-plan | sort > /tmp/zvbi-retiro; \
    printf '%s\n' libzvbi-common libzvbi0t64 | cmp - /tmp/zvbi-retiro; \
    apt-get -y remove libzvbi-common libzvbi0t64; \
    apt-get check; \
    rm -f /tmp/zvbi-plan /tmp/zvbi-retiro
USER 1000:1000
