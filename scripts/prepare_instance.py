#!/usr/bin/env python3
"""Configure a ``mkwsgiinstance``-generated Zope instance for the container.

Replaces the settings the buildout recipe provided in ``base.cfg``
(``[instance]``):

- listen on all interfaces (``http-address = 8082``),
- blob storage next to ``Data.fs``,
- environment variables (``zope_i18n_compile_mo_files``, ``PYTHONWARNINGS``),
- WSGI pipeline ``translogger -> Zope httpexceptions -> zopyx.surveyjs
  virtualhost -> Zope`` so the site is served at the server root,
- optional Waitress ``trusted_proxy`` settings (used by ``Dockerfile.vercel``).
"""

import argparse
import re
from pathlib import Path

PIPELINE = """[pipeline:main]
pipeline =
    translogger
    egg:Zope#httpexceptions
    egg:zopyx.surveyjs#virtualhost
    zope
"""

OLD_PIPELINE = re.compile(r"\[pipeline:main\]\n.*?\n\n", re.S)

ZODB_BLOCK = """<zodb_db main>
   <filestorage>
     path $INSTANCE/var/Data.fs
   </filestorage>
"""

ZODB_BLOCK_WITH_BLOBS = """<zodb_db main>
   <filestorage>
     path $INSTANCE/var/Data.fs
     blob-dir $INSTANCE/var/blobstorage
   </filestorage>
"""

ENVIRONMENT_BLOCK = """<environment>
  CHAMELEON_CACHE $INSTANCE/var/cache
</environment>
"""

ENVIRONMENT_BLOCK_WITH_VARS = """<environment>
  CHAMELEON_CACHE $INSTANCE/var/cache
  zope_i18n_compile_mo_files true
  PYTHONWARNINGS ignore
</environment>
"""


def _replace_once(text, old, new, filename):
    if text.count(old) != 1:
        raise SystemExit(f"{filename}: expected exactly one match for: {old!r}")
    return text.replace(old, new, 1)


def patch_zope_ini(text, address, port, trusted_proxy):
    text = _replace_once(
        text,
        "[server:main]\nuse = egg:waitress#main\nhost = 127.0.0.1\nport = 8080\n",
        (
            "[server:main]\n"
            "use = egg:waitress#main\n"
            f"host = {address}\n"
            f"port = {port}\n"
            "clear_untrusted_proxy_headers = false\n"
        ),
        "zope.ini",
    )
    if trusted_proxy:
        text = _replace_once(
            text,
            "clear_untrusted_proxy_headers = false\n",
            (
                "clear_untrusted_proxy_headers = false\n"
                "trusted_proxy = *\n"
                "trusted_proxy_headers = x-forwarded-proto\n"
            ),
            "zope.ini",
        )
    if len(OLD_PIPELINE.findall(text)) != 1:
        raise SystemExit("zope.ini: could not locate [pipeline:main] section")
    return OLD_PIPELINE.sub(PIPELINE + "\n", text, count=1)


def patch_zope_conf(text):
    text = _replace_once(text, ZODB_BLOCK, ZODB_BLOCK_WITH_BLOBS, "zope.conf")
    return _replace_once(
        text, ENVIRONMENT_BLOCK, ENVIRONMENT_BLOCK_WITH_VARS, "zope.conf"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance_dir", type=Path)
    parser.add_argument("--address", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8082)
    parser.add_argument(
        "--trusted-proxy",
        action="store_true",
        help="trust X-Forwarded-Proto from a reverse proxy (Vercel)",
    )
    args = parser.parse_args()

    etc = args.instance_dir / "etc"
    zope_ini = etc / "zope.ini"
    zope_conf = etc / "zope.conf"

    zope_ini.write_text(
        patch_zope_ini(
            zope_ini.read_text(), args.address, args.port, args.trusted_proxy
        )
    )
    zope_conf.write_text(patch_zope_conf(zope_conf.read_text()))
    (args.instance_dir / "var" / "blobstorage").mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    main()
