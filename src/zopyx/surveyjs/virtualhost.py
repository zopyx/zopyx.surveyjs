"""WSGI middleware applying Plone VirtualHostMonster rewriting.

Plone serves a site below its ZODB root object id (e.g. ``demo``).  To expose
the site at the server root without a reverse-proxy rewrite configuration,
this middleware prefixes every incoming request path with the canonical
VirtualHostMonster path::

    /VirtualHostBase/<scheme>/<host>/<site-id>/VirtualHostRoot<rest>

Zope's ``virtual_hosting`` object then traverses into the site and Plone
generates all URLs relative to the virtual host root (no ``/demo`` prefix).

Requests that already contain virtual host information, and legacy requests
using the ``/<site-id>/...`` prefix (stripped here), are handled as well.
"""

import os
import re

HOST_RE = re.compile(r"^(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(?::\d+)?$")


def _scheme(environ):
    """Return the external request scheme, honouring X-Forwarded-Proto."""
    forwarded = environ.get("HTTP_X_FORWARDED_PROTO", "")
    if forwarded:
        candidate = forwarded.split(",", 1)[0].strip().lower()
        if candidate in ("http", "https"):
            return candidate
    scheme = environ.get("wsgi.url_scheme", "http").strip().lower()
    return scheme if scheme in ("http", "https") else "http"


def _host(environ, scheme):
    """Return the external host[:port], validated against the Host header."""
    host = (environ.get("HTTP_HOST") or "").strip()
    if host and HOST_RE.match(host):
        return host

    host = environ.get("SERVER_NAME", "localhost")
    port = environ.get("SERVER_PORT")
    if port and not (
        (scheme == "http" and port == "80") or (scheme == "https" and port == "443")
    ):
        host = f"{host}:{port}"
    return host


class VirtualHostMiddleware:
    """Rewrite PATH_INFO into a VirtualHostMonster path for ``site_id``."""

    def __init__(self, app, site_id="demo"):
        self.app = app
        self.site_id = site_id.strip("/")

    def _relative_path(self, path):
        """Strip a legacy ``/<site_id>`` prefix and normalise the root."""
        if not path or path == "/":
            return ""
        prefix = "/" + self.site_id
        if path == prefix or path == prefix + "/":
            return ""
        if path.startswith(prefix + "/"):
            return path[len(prefix) :]
        return path

    def __call__(self, environ, start_response):
        path = environ.get("PATH_INFO", "") or "/"

        if path.startswith("/VirtualHostBase/") or "++vh++" in path:
            return self.app(environ, start_response)

        scheme = _scheme(environ)
        host = _host(environ, scheme)
        rest = self._relative_path(path)

        environ = environ.copy()
        environ["PATH_INFO"] = (
            f"/VirtualHostBase/{scheme}/{host}/{self.site_id}/VirtualHostRoot{rest}"
        )
        return self.app(environ, start_response)


def filter_factory(global_conf, **local_conf):
    """PasteDeploy filter factory (``egg:zopyx.surveyjs#virtualhost``)."""
    site_id = (
        local_conf.get("site_id") or os.environ.get("VIRTUAL_HOST_SITE_ID") or "demo"
    )

    def filter(app):
        return VirtualHostMiddleware(app, site_id=site_id)

    return filter
