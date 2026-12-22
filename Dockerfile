FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PATH="/root/.local/bin:${PATH}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        git \
        libbz2-dev \
        libffi-dev \
        libjpeg-dev \
        liblzma-dev \
        libncurses5-dev \
        libncursesw5-dev \
        libreadline-dev \
        libsqlite3-dev \
        libssl-dev \
        libxml2-dev \
        libxslt1-dev \
        python3 \
        python3-dev \
        python3-venv \
        xz-utils \
        zlib1g-dev \
        libglib2.0-0 \
        libcairo2 \
        libpango-1.0-0 libpangocairo-1.0-0 libpangoft2-1.0-0 \
        libgdk-pixbuf-2.0-0 \
        shared-mime-info \
        fonts-dejavu-core \
        imagemagick \
        ghostscript \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app

RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# Pure uv installation (no buildout): Plone 6.2.4 pinned through the Plone
# release constraints (same release as buildout.cfg/base.cfg), the add-on
# and its privacyforms/persistentlogger siblings from git.
RUN uv venv .venv --python 3.14 --clear \
    && uv pip install --python .venv/bin/python \
        -c https://dist.plone.org/release/6.2.4/constraints.txt \
        "Plone==6.2.4" \
        ".[pdf]" \
        "privacyforms.theme @ git+https://github.com/zopyx/privacyforms.theme.git" \
        "privacyforms.ai @ git+https://github.com/zopyx/privacyforms.ai.git" \
        "privacyforms.pdf @ git+https://github.com/zopyx/privacyforms.pdf.git" \
        "zopyx.plone.persistentlogger[ods, xlsx] @ git+https://github.com/zopyx/zopyx.plone.persistentlogger.git@modernize-governance-logging"

# Zope WSGI instance: admin2:2admin (consumed by the first Zope startup below),
# port 8082, blob storage, virtualhost WSGI pipeline (see base.cfg [instance]).
RUN .venv/bin/mkwsgiinstance -d instance -u admin2:2admin \
    && .venv/bin/python scripts/prepare_instance.py instance

RUN --mount=type=secret,id=ai_model,env=AI_MODEL \
    --mount=type=secret,id=ai_api_key,env=AI_API_KEY \
    .venv/bin/zconsole run instance/etc/zope.conf scripts/init_plone.py \
    && rm -f /app/surveyjs.licensekey

EXPOSE 8082

CMD [".venv/bin/runwsgi", "instance/etc/zope.ini"]
