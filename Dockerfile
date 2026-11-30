FROM mcr.microsoft.com/playwright/python:v1.63.0-noble

USER root

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    TZ=America/Mexico_City

WORKDIR /app

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get --no-remove -y upgrade \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN python -m pip uninstall -y virtualenv \
    && python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check \
    && python -m pip freeze > /app/dependencies-installed.txt \
    && python -m pip uninstall -y pip \
    && rm -rf /root/.cache/virtualenv /root/.cache/pip \
    && python -c "import requests, urllib3, dotenv, playwright.sync_api; import importlib.util as u; assert u.find_spec('pip') is None; assert u.find_spec('virtualenv') is None"

COPY --chmod=0644 monitor_bestel.py healthcheck.py ./
COPY --chmod=0644 extractor_bestel.py verificar_lectura.py ./

RUN apt-get -y remove gstreamer1.0-plugins-bad libgstreamer-plugins-bad1.0-0 \
    && apt-get -y autoremove

# Retiro adicional validado en 2.1.7: sin otro autoremove.
RUN set -eu; \
    pkgs="gstreamer1.0-libav libavcodec60 libavfilter9 libavformat60 libavutil58 libpostproc57 libswresample4 libswscale7"; \
    printf '%s\\n' $pkgs | sort > /tmp/bestel-esperados; \
    LC_ALL=C apt-get -s -o APT::Get::AutomaticRemove=false remove $pkgs > /tmp/bestel-plan; \
    awk '$1=="Remv" {print $2}' /tmp/bestel-plan | sort > /tmp/bestel-retiros; \
    diff -u /tmp/bestel-esperados /tmp/bestel-retiros; \
    apt-get -y -o APT::Get::AutomaticRemove=false remove $pkgs; \
    rm -f /tmp/bestel-esperados /tmp/bestel-plan /tmp/bestel-retiros

# Exige al menos las versiones corregidas verificadas en RC2.
RUN set -eu; \
    for package in apt libapt-pkg6.0t64; do \
        version="$(dpkg-query -W "$package" | awk '{print $2}')"; \
        dpkg --compare-versions "$version" ge "2.8.4ubuntu0.1"; \
    done


# Retiros adicionales probados en 2.1.8-rc2, sin autoremove.
RUN set -eu; \
    pkgs="libcjson1 libmbedcrypto7t64 librist4 gstreamer1.0-plugins-good libsoup-3.0-0 libsoup-3.0-common"; \
    printf '%s\n' $pkgs | sort > /tmp/bestel-esperados; \
    LC_ALL=C apt-get -s -o APT::Get::AutomaticRemove=false \
        remove $pkgs > /tmp/bestel-plan; \
    awk '$1=="Remv" {print $2}' /tmp/bestel-plan \
        | sort > /tmp/bestel-retiros; \
    diff -u /tmp/bestel-esperados /tmp/bestel-retiros; \
    apt-get -y -o APT::Get::AutomaticRemove=false remove $pkgs; \
    rm -f /tmp/bestel-esperados /tmp/bestel-plan /tmp/bestel-retiros

USER 1000:1000

CMD ["python", "monitor_bestel.py"]
