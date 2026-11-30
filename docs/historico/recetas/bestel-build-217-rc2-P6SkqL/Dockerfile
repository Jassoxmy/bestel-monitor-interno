FROM bestel-monitor:2.1.7-rc1
USER root

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get -y \
       --no-remove --no-install-recommends \
       -o APT::Get::AutomaticRemove=false \
       install --only-upgrade \
       apt=2.8.4ubuntu0.1 \
       libapt-pkg6.0t64=2.8.4ubuntu0.1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER 1000:1000
