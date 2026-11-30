FROM bestel-monitor:2.1.9
USER root
COPY versiones.txt /tmp/bestel-versiones.txt
RUN set -eu; \
    export LC_ALL=C DEBIAN_FRONTEND=noninteractive; \
    apt-get -o APT::Update::Error-Mode=any update; \
    set -- $(cat /tmp/bestel-versiones.txt); \
    test "$#" -eq 17; \
    apt-get -s --no-remove --only-upgrade install "$@" > /tmp/bestel-plan; \
    grep '^17 upgraded, 0 newly installed, 0 to remove' /tmp/bestel-plan; \
    apt-get -y --no-remove --only-upgrade install "$@"; \
    for item do \
        actual="$(dpkg-query -W -f='${Version}' "${item%%=*}")"; \
        test "$actual" = "${item#*=}"; \
    done; \
    apt-get check; \
    rm -f /tmp/bestel-versiones.txt /tmp/bestel-plan; \
    rm -rf /var/lib/apt/lists/*
USER 1000:1000
