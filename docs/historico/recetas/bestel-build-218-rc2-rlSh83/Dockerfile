FROM bestel-monitor:2.1.8-rc1
USER root

RUN set -eu; \
    pkgs="gstreamer1.0-plugins-good libsoup-3.0-0 libsoup-3.0-common"; \
    printf '%s\n' $pkgs | sort > /tmp/bestel-esperados; \
    LC_ALL=C apt-get -s -o APT::Get::AutomaticRemove=false \
        remove $pkgs > /tmp/bestel-plan; \
    awk '$1=="Remv" {print $2}' /tmp/bestel-plan \
        | sort > /tmp/bestel-retiros; \
    diff -u /tmp/bestel-esperados /tmp/bestel-retiros; \
    apt-get -y -o APT::Get::AutomaticRemove=false remove $pkgs; \
    rm -f /tmp/bestel-esperados /tmp/bestel-plan /tmp/bestel-retiros

USER 1000:1000
