# zopyx.surveyjs

SurveyJS integration for Plone: create, publish, validate, store, export, and
embed surveys and forms.

## Online resources

- **Documentation** — installation, configuration, usage, endpoints, security,
  and development reference: [docs.privacyforms.studio](https://docs.privacyforms.studio)
- **Online demo** — try Privacy Forms Studio in a running Plone instance:
  [demo.privacyforms.studio](https://demo.privacyforms.studio)
- **Website** — product information and services:
  [www.privacyforms.studio](https://www.privacyforms.studio)

### Documentation topics

- [Installation](docs/installation.rst)
- [Quick start](docs/quick-start.rst)
- [Configuration](docs/configuration.rst)
- [Endpoints](docs/endpoints.rst)
- [Security](docs/security.rst)
- [Development](docs/development.rst)

## Release notes

**1.0b6** — the local KV stores now use `diskcache-oxide` 0.5.8 instead of
the unmaintained python-diskcache (breaking: Python floor is 3.14, and the
disk cache starts cold, so trusted-access and embed tokens must be reissued).

Full version history: [CHANGES.rst](CHANGES.rst). Plone 6.2, Python 3.14.

## Development

```shell
uv venv --clear
uv pip install -r requirements.txt
.venv/bin/buildout
make test
make docs
```

See [Development](docs/development.rst) for the complete development setup.

## License

GPL-2.0-or-later. SurveyJS Creator licensing is documented by SurveyJS and may
require a commercial license.

## Releasing

The release checklist (version bump, gates, tag, GitHub pre-release, PyPI
trusted publishing) lives in `RELEASE.rst`. Known gaps that a release notes
entry must mention are collected in `docs/limitations.rst`.

