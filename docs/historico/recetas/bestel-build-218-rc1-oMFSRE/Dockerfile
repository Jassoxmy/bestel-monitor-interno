FROM bestel-monitor:2.1.7
USER root

RUN set -eu; \
    pkgs="libcjson1 libmbedcrypto7t64 librist4"; \
    printf '%s\n' $pkgs | sort > /tmp/bestel-esperados; \
    LC_ALL=C apt-get -s -o APT::Get::AutomaticRemove=false \
        remove $pkgs > /tmp/bestel-plan; \
    awk '$1=="Remv" {print $2}' /tmp/bestel-plan \
        | sort > /tmp/bestel-retiros; \
    diff -u /tmp/bestel-esperados /tmp/bestel-retiros; \
    apt-get -y -o APT::Get::AutomaticRemove=false remove $pkgs; \
    rm -f /tmp/bestel-esperados /tmp/bestel-plan /tmp/bestel-retiros

USER 1000:1000
