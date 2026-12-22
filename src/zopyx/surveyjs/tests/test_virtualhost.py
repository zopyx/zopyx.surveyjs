"""Tests for the VirtualHostMonster WSGI middleware."""

import unittest

from zopyx.surveyjs.virtualhost import filter_factory
from zopyx.surveyjs.virtualhost import VirtualHostMiddleware


class _Recorder:
    def __init__(self):
        self.environ = None

    def __call__(self, environ, start_response):
        self.environ = environ
        return [b"ok"]


def _call(middleware, environ):
    recorder = _Recorder()
    middleware.app = recorder
    body = middleware(environ, None)
    assert body == [b"ok"]
    return recorder.environ


class TestVirtualHostMiddleware(unittest.TestCase):
    def setUp(self):
        self.middleware = VirtualHostMiddleware(None, site_id="demo")

    def test_root_is_rewritten(self):
        environ = _call(
            self.middleware,
            {
                "PATH_INFO": "/",
                "HTTP_HOST": "demo.example.org",
                "wsgi.url_scheme": "http",
            },
        )
        self.assertEqual(
            environ["PATH_INFO"],
            "/VirtualHostBase/http/demo.example.org/demo/VirtualHostRoot",
        )

    def test_path_is_preserved(self):
        environ = _call(
            self.middleware,
            {
                "PATH_INFO": "/en/demos/prefilled/@@viewer",
                "HTTP_HOST": "demo.example.org:8082",
                "QUERY_STRING": "a=1",
            },
        )
        self.assertEqual(
            environ["PATH_INFO"],
            "/VirtualHostBase/http/demo.example.org:8082/demo/"
            "VirtualHostRoot/en/demos/prefilled/@@viewer",
        )
        self.assertEqual(environ["QUERY_STRING"], "a=1")

    def test_legacy_site_prefix_is_stripped(self):
        for path in ("/demo", "/demo/", "/demo/en/demos"):
            environ = _call(
                self.middleware,
                {"PATH_INFO": path, "HTTP_HOST": "demo.example.org"},
            )
            rest = "" if path in ("/demo", "/demo/") else "/en/demos"
            self.assertEqual(
                environ["PATH_INFO"],
                f"/VirtualHostBase/http/demo.example.org/demo/VirtualHostRoot{rest}",
            )

    def test_similar_prefix_is_not_stripped(self):
        environ = _call(
            self.middleware,
            {"PATH_INFO": "/demonstration", "HTTP_HOST": "demo.example.org"},
        )
        self.assertTrue(environ["PATH_INFO"].endswith("/VirtualHostRoot/demonstration"))

    def test_existing_virtual_host_path_is_untouched(self):
        original = "/VirtualHostBase/https/host/demo/VirtualHostRoot/en"
        environ = _call(self.middleware, {"PATH_INFO": original, "HTTP_HOST": "host"})
        self.assertEqual(environ["PATH_INFO"], original)

    def test_vh_special_path_is_untouched(self):
        original = "/++vh++https:host:80/demo/++/en"
        environ = _call(self.middleware, {"PATH_INFO": original, "HTTP_HOST": "host"})
        self.assertEqual(environ["PATH_INFO"], original)

    def test_forwarded_proto_is_used(self):
        environ = _call(
            self.middleware,
            {
                "PATH_INFO": "/en",
                "HTTP_HOST": "demo.example.org",
                "HTTP_X_FORWARDED_PROTO": "https, http",
                "wsgi.url_scheme": "http",
            },
        )
        self.assertEqual(
            environ["PATH_INFO"],
            "/VirtualHostBase/https/demo.example.org/demo/VirtualHostRoot/en",
        )

    def test_invalid_forwarded_proto_falls_back(self):
        environ = _call(
            self.middleware,
            {
                "PATH_INFO": "/en",
                "HTTP_HOST": "demo.example.org",
                "HTTP_X_FORWARDED_PROTO": "ftp",
                "wsgi.url_scheme": "https",
            },
        )
        self.assertTrue(
            environ["PATH_INFO"].startswith(
                "/VirtualHostBase/https/demo.example.org/demo/"
            )
        )

    def test_suspicious_host_header_falls_back(self):
        environ = _call(
            self.middleware,
            {
                "PATH_INFO": "/en",
                "HTTP_HOST": "evil.example/../x",
                "SERVER_NAME": "fallback.example",
                "SERVER_PORT": "8082",
            },
        )
        self.assertEqual(
            environ["PATH_INFO"],
            "/VirtualHostBase/http/fallback.example:8082/demo/VirtualHostRoot/en",
        )

    def test_default_port_is_omitted(self):
        environ = _call(
            self.middleware,
            {
                "PATH_INFO": "/en",
                "SERVER_NAME": "fallback.example",
                "SERVER_PORT": "80",
            },
        )
        self.assertEqual(
            environ["PATH_INFO"],
            "/VirtualHostBase/http/fallback.example/demo/VirtualHostRoot/en",
        )

    def test_ipv6_host_header_is_accepted(self):
        environ = _call(
            self.middleware,
            {"PATH_INFO": "/en", "HTTP_HOST": "[::1]:8080"},
        )
        self.assertEqual(
            environ["PATH_INFO"],
            "/VirtualHostBase/http/[::1]:8080/demo/VirtualHostRoot/en",
        )

    def test_filter_factory_returns_middleware(self):
        factory = filter_factory({}, site_id="other")
        app = lambda environ, start_response: []  # noqa: E731
        middleware = factory(app)
        self.assertIsInstance(middleware, VirtualHostMiddleware)
        self.assertEqual(middleware.site_id, "other")


if __name__ == "__main__":
    unittest.main()
