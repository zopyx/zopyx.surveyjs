Changelog
=========


1.0b8 (unreleased)
------------------

- Demo deployment: Plone virtual hosting via VirtualHostMonster. The WSGI
  middleware ``zopyx.surveyjs.virtualhost`` (PasteDeploy filter
  ``egg:zopyx.surveyjs#virtualhost``, wired into the instance pipeline in
  ``base.cfg``) rewrites requests into
  ``/VirtualHostBase/<scheme>/<host>/demo/VirtualHostRoot/...`` using the
  external host and ``X-Forwarded-Proto``. The demo site is therefore served
  at the server root (``https://demo.privacyforms.studio/en``). The legacy ``/demo``
  prefix keeps working (requests are stripped to the same virtual root and
  generate root-relative links). The Vercel ``/`` ->
  ``/demo`` redirect is removed, hardcoded ``/demo/...`` asset URLs in the
  demo welcome content are root-relative, and the docs list the root URL.

- Development/Docker stack: Plone 6.2.3 -> 6.2.4. ``test_plone60.cfg``
  extends ``https://dist.plone.org/release/6.2.4/versions.cfg`` and points
  ``find-links`` at the same release, so the Docker image (built by running
  the buildout chain) and the test suite both resolve 6.2.4.
- The 6.2.4 KGS moves Zope 6.2 -> 6.4 and adds security overrides for
  ``AccessControl`` 7.9, ``filelock`` 4.3.3 and ``soupsieve`` 4.1.4; it also
  raises robotframework-browser 20.6.0 -> 21.1.0, click 8.5.0 -> 8.5.1 and
  certifi 2026.10.23 -> 2026.11.20.
- ``base.cfg``: the local ``soupsieve = 4.1.3`` pin is removed because
  soupsieve is now in the KGS (4.1.4) - a local pin would shadow it.
  ``protobuf = 7.35.1`` stays (robotframework-browser 21.1.0 still requires
  that exact version).
- Toolchain in ``requirements.txt``/``pyproject.toml`` follows the 6.2.4
  release requirements: pip 26.2.2 -> 26.3, setuptools 84.1.0 -> 84.2.1,
  zc.buildout 6.0.2 -> 6.1.0.
- Tests on the new stack: 926 zope tests with 0 failures/0 errors/68 skipped
  and 135 pytest cases, all passing.
- Demo deployment: Vercel is now the only automated deployment path. The
  Vercel container build, proxy configuration, source exclusions and root
  redirect are added; the legacy GHCR/remote-server push deployment and the
  scheduled remote restart are removed.
- SurveyJS: upgrade the vendored renderer, creator, analytics, PDF and theme
  assets from 3.2.8 to 3.4.0 and refresh the creator translations. The
  server-side validator moves from survey-core 3.2.7 to 3.4.0, with matching
  ``package.json``/``bun.lock`` and ``deno_build.py`` pins and updated docs.
  Verified with 56 JavaScript syntax checks, a local browser running 3.4.0,
  39 passing Playwright screenshot tests (2 skipped), and valid/invalid
  fixtures through Bun, the rebuilt Deno binary and the Python wrapper.

1.0b7 (released 2026-12-06)
---------------------------

- Development stack: Plone 6.2.2.1 -> 6.2.3, which carries the Plone security
  fix 20261110 (remote code execution). The bump also clears every real
  dependency advisory from the 2026-11-29 audit: pillow 12.3.0 -> 13.0.0,
  PyJWT 2.13.0 -> 2.15.1, RestrictedPython 8.1 -> 9.0 and pip 21.3.1 -> 26.3
  come from the 6.2.3 KGS pins. No add-on code changed.
- The stale local ``[versions]`` pins in ``base.cfg`` (Pillow,
  RestrictedPython, click, urllib3, robotframework-seleniumlibrary) are
  removed. They overrode the KGS and were the reason the vulnerability fixes
  never reached the buildout; ``click`` had also become unsatisfiable for
  robotframework-browser (>= 8.4.2 vs the pinned 8.3.1).
- ``soupsieve = 4.1.3`` is pinned explicitly: it is not in the KGS, so
  buildout kept the installed 2.9.1 forever (four advisories, two HIGH ReDoS).
  ``protobuf = 7.35.1`` stays pinned because robotframework-browser requires
  that exact version.
- Toolchain: zc.buildout 5.2.0 -> 6.0.2 (``buildout.plonetest`` now requires
  it, and it rejects pip < 25) and setuptools 81.0.0 -> 84.1.0
  (GHSA-xmj3-9gf7-h52w) in ``requirements.txt``/``pyproject.toml``.
- Tests on the new stack: 926 zope tests with 0 failures/0 errors/68 skipped,
  135 pytest cases plus 48 subtests.
- Browser assets: the vendored SurveyJS bundle is upgraded and fully pinned
  (``fetch_surveyjs.bash`` left plotly floating and hardcoded jsPDF).
  jsPDF 2.5.1 -> 4.2.1 clears all ten advisories, two of them CRITICAL, and is
  inside survey-pdf's ``^2.3.0 || ^3 || ^4`` range; SurveyJS 3.2.7 -> 3.2.8,
  chart.js 4.5.1 -> 4.6.3, plotly pinned at 3.7.0. Quill moves from the
  unmaintained 1.3.7 CDN build to 2.0.2 (no advisories; 2.0.3 reintroduced an
  HTML-export XSS advisory that this editor would hit). Verified: the bundle
  loads, ``window.jspdf.jsPDF`` is present, SurveyPDF constructs jsPDF twice
  without an error, and the rendered bytes were not captured headlessly -
  the PDF export needs a click-through before release.
- Deliberately not upgraded: SurveyJS 3.3.0 (minor, needs the screenshot
  suite), plotly 4.x (major), and ``survey-core`` in ``data_validation``,
  which is pinned in ``deno_build.py`` and the validator binaries' provenance
  metadata.


1.0b6 (released 2026-11-29)
---------------------------

- Replace python-diskcache with ``diskcache-oxide==0.5.8``, the actively
  maintained Rust/SQLite rewrite of the same API, for the three local KV
  stores (authenticity-token replay markers, trusted-access metadata, Direct
  DOM embed tokens, monitoring counters). python-diskcache has had no commit
  since 2023 and receives no fixes (#92).
- **Breaking: Python floor is now 3.14.** ``diskcache-oxide`` publishes
  CPython 3.14 and 3.15 wheels only, so ``python_requires``, the classifiers,
  the CI matrix, the sdist job and ``docs/installation.rst`` drop 3.12 and
  3.13. Plone 6.2 itself still supports 3.10-3.14; this add-on no longer does.
- **Breaking: the disk cache starts cold after the upgrade.** The new engine
  writes ``diskcache-oxide.sqlite`` and never opens the old ``cache.db``, so
  trusted-access and embed tokens issued before the upgrade must be
  reissued and the monitoring history restarts. Keep the old directories
  until a rollback is no longer needed. For shared multi-server state use
  ``kv_cache_backend = rdbms`` as before.
- The KV facade is behaviour-compatible: the same contract suite in
  ``tests/test_kv.py`` passes against the new engine, including the
  multi-process ``add()`` race that backs replay protection. Values are now
  msgpack-encoded rather than pickled. Tests:
  ``test_kv.py::DiskCacheStoreTests``,
  ``test_kv.py::SubprocessAddRaceTests::test_diskcache_subprocess_add_race``.
- ``tests/test_integration_views.py`` reads the ``auth:`` markers through
  ``get_kv_store()`` instead of opening the library directly, so the
  integration coverage no longer depends on the on-disk format.


1.0b5 (released 2026-11-19)
---------------------------

- AI: the custom provider accepts PDF attachments. ``build_llm_model()`` now
  passes ``vision=True`` to ``get_custom_model()``, so a document uploaded in
  the AI workspace reaches the model instead of failing locally with "This
  model does not support attachments" (#85, #86). Test:
  ``test_ai_settings.py::test_custom_model_accepts_pdf_attachments``.
- Docs deployment: Vercel builds only ``master`` (``docs/vercel.json``
  ``git.deploymentEnabled``), so pull requests no longer collect a failing
  "Vercel" check. Configuration-only change, no runtime behaviour.


1.0b4 (released 2026-11-18)
---------------------------

- Render the surveys in the page font stack: the SJS2 default theme sets
  ``--sjs2-typography-font-family-text`` to a bare ``Open Sans`` without any
  fallback, and no Open Sans webfont ships with the add-on, so every client
  without that font installed locally (iOS, Android, most Linux desktops)
  rendered the whole form in the browser default font, i.e. Times/serif.
  ``viewer.css`` now sets the variable to ``var(--bs-font-sans-serif, ...)``
  on ``.sd-root-modern.sd-theme-root`` (a plain class selector is required —
  the library rule is wrapped in ``:where()`` and would win an equal-specificity
  override).
- Admission control for public submissions (security review findings 3–6).
  ``@@save-poll`` now consumes a per-survey, per-client bucket before any
  parsing and answers ``429 rate_limited`` (with ``Retry-After``) over the
  limit and ``503 rate_limit_unavailable`` when the bucket store is
  unavailable (fail closed). New settings
  ``submission_rate_limit_enabled`` / ``_per_minute`` / ``_per_hour`` /
  ``_trust_proxy`` in the "Security" fieldset, profile version 1004 with a
  registry upgrade step (``upgrades.to_1004``). Tests:
  ``test_ratelimit.py``, ``test_coverage_views.py::SavePollRateLimitTests``,
  ``test_integration_views.py::test_save_poll_rate_limit_*``.
- Bind direct-embed tokens to their survey: ``@@save-poll`` rejects a token
  whose ``sub`` claim is not the target survey's UID (``survey_mismatch``) and
  refuses embed submissions for surveys that are not in ``direct`` mode
  (``direct_embedding_not_enabled``); both share the token issuance helpers
  (``embed_security.get_survey_uid`` / ``is_direct_embedding_mode``). Tests:
  ``test_integration_views.py::test_save_poll_rejects_embed_token_issued_for_another_survey``
  and neighbours.
- Sanitize generated result HTML with a parser-based allow list
  (``converters/sanitize.py``), closing the stored, click-triggered XSS in the
  result detail view, the HTML/PDF exports and the mail body. Values are no
  longer trusted just because they passed the validator. Tests:
  ``test_converters.py::test_build_html_neutralises_click_triggered_javascript_urls``
  and the ``test_sanitize_html_*`` cases.
- Prevent server-side requests during PDF rendering: ``write_pdf()`` applies
  the allow-list sanitizer in data-images-only mode before calling WeasyPrint,
  removing network, file and relative image sources while preserving inline
  images. Test:
  ``test_converters.py::test_write_pdf_drops_non_inline_images_but_keeps_inline_images``.
- Neutralise spreadsheet formula injection in the CSV/XLSX exports
  (``converters/spreadsheet.py``): formula-leading values are written as text
  in ``converters/csv_export.py``, ``converters/xlsx_export.py`` and the CSV
  download of the dashboard. Tests:
  ``test_converters.py::test_write_csv_escapes_formula_leading_values`` and
  ``test_write_xlsx_stores_formula_leading_values_as_text``.
- Remove the ``authenticity_token_cache_path`` setting (UI "Token cache
  path") and the ``legacy_diskcache_path`` argument of
  ``kv.get_configured_kv_store()``. The authenticity-token cache location is
  derived solely from ``kv_cache_directory`` (``<directory>/auth``) or the
  ``rdbms`` caching backend; ``docs/security.rst`` and
  ``docs/global-options.rst`` describe the current behaviour.
- Wire the previously inert AI prompt settings: "Prompt before" and "Prompt
  after" now wrap the user prompt for prompt-based creation and refinement
  (``browser/services/ai.py::apply_prompt_wrapper()``), and "Default prompt"
  prefills the prompt field of an empty AI workspace (``browser/ai.pt``).
  Tests: ``test_ai_settings.py::ApplyPromptWrapperTests``,
  ``LoadPromptSettingsTests`` and ``AIPromptWiringTests``.
- Replace the dead ``PDFFormExtractor`` call path with the current
  ``privacyforms.pdf`` API (``PDFFormService``, ``PDFField.layout`` /
  ``choices`` / ``field_flags``). ``PDFFormExtractor`` does not exist in any
  published ``privacyforms.pdf`` >= 0.2.0, so field extraction ran through
  the inline pypdf implementation and the AI-upload PDF detection always
  failed. The inline duplicate (204 lines) and the ``fitz`` import alias are
  gone; ``test_fillable_pdf_view.py::PDFFieldExtractionTests`` covers the
  extraction against a real PDF.
- Remove dead code: ``views._find_sample_forms_dir()``,
  ``views._extract_json_object()``/``_parse_json_loose()`` (the tolerant
  extractor lives in ``json_extract.py``), ``monitoring._get_cache_dir()``,
  ``storage._sqlite_path_to_uri()``, ``SQLiteResultStorage``,
  ``FormsSettingsEditForm``/``FormsSettingsControlPanel``,
  ``OriginNotAllowedError``, ``PDFValidationError``, ``ISurveyMonitorView``,
  ``migrate_zodb_results_to_sqlite()`` and the ``@@get-polls-json`` endpoint
  (v1, no caller — the dashboard uses ``@@get-polls-json2``).
- Remove the remaining compatibility shims: the AI provider derivation from
  "legacy populated fields" (``load_ai_settings()``,
  ``FormsSettingsView._effective_ai_provider()``), the registry-record
  creation in ``_save_to_registry()``, the ``hasattr`` mail-settings branch
  in ``utils.resolve_mail_settings()``, the ``ComponentLookupError`` fallback
  in ``ssrf.get_post_endpoint_policy()`` and the optional ``privacyforms_ai``
  imports of ``vocabularies/ai_models.py``, ``chatbot/engine.py`` and
  ``setuphandlers._prebuild_deno_binary()``.
- Remove test and repository leftovers: ``tests/legacy_survey_template.py``,
  the emptied ``tests/integration/`` directory, seven permanently skipped
  tests in ``test_integration_views.py``, the root directories
  ``sample_forms/``, ``fillable_forms/``, ``embedding_demo1/`` and
  ``uv-plone62/``, plus ``FilledForm.pdf``, ``bobtemplate.cfg`` and
  ``mprocs.yaml``. ``.webui_secret_key`` is untracked and gitignored, and
  ``AGENTS.md`` no longer names the removed ``test_plone52.cfg``.
- Remove the orphaned ``@@pfs-theme-editor`` view
  (``browser/pdf_theme_editor.py``, its template and the two static assets).
  It was registered for the site root but referenced by no template,
  JavaScript, test or documentation; the survey theme system lives in
  ``@@theme-manager``/``@@theme-editor``.
- Remove the ``@@demo-content`` view (``browser/demo_content.py``, 1446
  lines). The demo content is provided by the ``zopyx.surveyjs:demo``
  GenericSetup profile; ``scripts/init_plone.py`` no longer invokes the view
  and the endpoint is gone from ``docs/views.rst``.
- Remove the unused command-line surface of the result converter
  (``converters/cli.py``): the ``argparse`` entry point (``main()``,
  ``parse_args()``, ``data_default()``, ``form_default()``,
  ``parse_formats()``), the PEP 723 script header and the CLI-only path
  constants. The module keeps the export/mail engine (``SurveyConverter``)
  used by ``subscribers.py`` and ``browser/survey_results.py``, plus
  ``slugify()`` and ``load_dotenv()``; ``converters.__init__`` no longer
  re-exports the argparse helpers.
- Remove the unused Robot Framework scaffold: ``tests/test_robot.py``, the
  two ``tests/robot/*.robot`` files (plone/Dexterity boilerplate), the
  ``ZOPYX_SURVEYJS_ACCEPTANCE_TESTING`` layer with its
  ``plone.app.robotframework``/``zserver`` fixture bases and the ``robot``
  buildout part. No workflow, Makefile target or documentation ever used
  them. The ``plone.app.robotframework[debug]`` *test* dependency stays: it
  is imported by ``plone.app.contenttypes.testing``, which ``testing.py``
  builds on.
- Document the transparency obligations of Article 50 of the EU AI Act for
  the AI features (``docs/ai.rst`` → "AI transparency (EU AI Act, Article
  50)", ``docs/limitations.rst``). The section maps Art. 50(1), (2), (4) and
  (5) onto ``@@ai``, ``@@chatbot`` and the export pipeline, states that the
  open-source carve-out of Art. 2(12) does not apply to systems falling under
  Art. 5 or Art. 50, and records that the add-on implements neither the
  interaction disclosure nor the marking of AI-generated output, so the duty
  remains with the operator. Documentation only, no code change.
- Pin the buildout chain to Plone 6.2.2.1 instead of the moving
  ``6.2-latest`` KGS: ``test_plone60.cfg`` extends
  ``https://dist.plone.org/release/6.2.2.1/versions.cfg`` (after the
  ``buildout.plonetest`` extends, so its pins win) and sets ``find-links``
  to the same release, and ``requirements.txt`` follows that release's own
  requirements file (pip 26.2.2, setuptools 81.0.0, zc.buildout 5.2.0).
  CI previously aborted in "Setup Plone Buildout" with
  ``VersionConflict: (zc-buildout 5.2.0, Requirement.parse('zc.buildout==6.0.2'))``,
  raised while mr.developer was installed as a buildout extension from the
  6.2-latest pins. ``base.cfg [versions]`` additionally drops the
  ``typing-extensions`` 4.15.0 override (pydantic needs >= 4.16.0, the
  chain pins 4.16.0), pins ``urllib3`` 2.8.0 (kubernetes >= 37) and
  ``protobuf`` 6.33.6 (robotframework-browser pins it exactly). Verified
  with ``./.venv/bin/buildout`` (Products.CMFPlone 6.2.2) and ``make test``
  (598 tests, 0 failures).
- Update the vendored SurveyJS libraries from 3.0.4 to 3.2.7: survey-core
  (``survey.core.min.js``, ``survey-core.min.css``, i18n, themes),
  survey-js-ui, survey-creator-core (+ combined and per-language i18n),
  survey-creator-js, survey-analytics and survey-pdf, all refetched from
  unpkg via ``fetch_surveyjs.bash`` / ``download_creator_i18n.sh`` (the two
  scripts now pin ``3.2.7``). The server-side validator follows with
  ``SURVEY_CORE_PIN = "npm:survey-core@3.2.7"`` in ``deno_build.py``,
  ``survey-core: 3.2.7`` in ``data_validation/package.json`` and the
  regenerated ``bun.lock``. ``docs/installation.rst`` and
  ``docs/data-validation-cli.rst`` name the new pin.
- Make the hardcoded browser pages translatable (issue #82): the theme editor,
  theme manager, survey monitor, token store, LLM model list, fillable-PDF
  screens and the embedded demo template use ``i18n:translate`` instead of
  literal English, the theme choices and the monitor time-window labels are
  localised server-side, and the theme editor/manager status messages, monitor
  chart labels and AI preview alerts go through the ``_t`` helper. The
  untranslated ``confirm()`` handlers read their texts from data attributes.
  Multi-value labels (``${count} KB``, ``${count} fields``, ``Page ${page}``,
  ``Options: ${options}``, ``Cache: ${path}``, ``Last updated: ${time}``,
  ``Step back: ${step}``) use ``i18n:name`` placeholders so translators can
  reorder them. 211 new msgids in ``locales/zopyx.surveyjs.pot``, every
  ``*.po`` re-synced, and a malformed entry missing its ``msgstr`` fixed.
- Add the Basque locale (issue #83): ``locales/eu/LC_MESSAGES/zopyx.surveyjs.po``
  plus the generated ``browser/static/i18n/eu.js``, so the SurveyJS UI,
  creator and analytics bundles follow the Basque site language.
- Measure the whole package in ``make test``: the Plone suite now runs under
  ``coverage run bin/test -s zopyx.surveyjs`` and the pytest subset is appended
  to the same data file, so ``browser/**/*.py`` — where most of the package
  logic lives — is no longer invisible in the CI gate. Nine coverage modules
  (``test_coverage_ai.py``, ``_auth``, ``_controlpanel``, ``_embed``,
  ``_gaps``, ``_pdf``, ``_survey_add``, ``_theme``, ``_views``) take the
  ``browser`` package from 72 % to 100 % (4500 statements, none missed);
  ``make coverage-browser`` remains the browser-only target.
- Record the September 2026 security review (``security-2026-09-23.md``):
  verified findings with severity, preconditions and file references, the
  deployment credential and image-secret risks, dependency advisory context,
  positive controls, test results and audit limitations. All findings that
  required code changes are fixed in this release (see the entries above).
- Trim the source distribution: ``MANIFEST.in`` now prunes what
  ``graft src/zopyx`` copies out of a working tree that a fresh checkout does
  not have — ``data_validation/node_modules`` (74 MB), the compiled
  ``validate-mac``/``validate-linux`` validator with its ``.sha256``,
  ``.meta.json`` and ``.verified`` sidecars (136 MB) and the IDE project
  directory tracked under ``schema/.idea`` — plus ``.validate-build.lock`` and
  ``.DS_Store``. A local ``make sdist`` used to produce a 53 MB tarball with a
  macOS binary inside; it is 16 MB now (45 MB uncompressed, 488 files). The
  validator binaries are gitignored and built on install/upgrade by
  ``deno_build.py``, so nothing is lost.
- Documentation: the shibuya footer prints the build timestamp of every
  generated page (``html_last_updated_fmt``/``html_last_updated_use_utc`` plus
  a ``_templates/partials/extra-foot.html`` override, since the theme renders
  ``last_updated`` nowhere), and the landing page carries the Privacy Forms
  Studio logo (``docs/_static/logo.png``, cropped from ``scripts/logos`` with
  Pillow at 2x display width). ``html_logo`` stays unset on purpose: shibuya
  renders a header logo at a fixed 28 px height and hides the project name, so
  the stacked shield+wordmark would degrade to an illegible thumbnail.


1.0b3 (released 2026-09-21)
----------------------------

- Add configurable outbound POST endpoint policies under the Forms control
  panel's Security fieldset. The default public-endpoint policy blocks private
  and special-use destinations; strict allowlist mode accepts exact hostnames
  and ``*.suffix`` patterns only. Redirects are disabled and outbound POSTs
  use a bounded timeout.
- Return HTTP 405 for unsupported methods on the public form JSON and
  submission endpoints instead of exposing 500 ``AttributeError`` responses.
- Fix the ZODB conflict → replay 403 cascade in ``@@save-poll`` (issue #35).
  The ``received:`` auth-token replay marker is written when the token is
  accepted, before the submission is stored. A ZODB ``ConflictError`` makes
  Zope abort the attempt and re-run the whole request with the same form
  data, so the retried attempt found its own marker and rejected the
  submission with ``auth_token_replay`` (403): every conflict surfaced as a
  client-visible auth failure instead of a clean retry. The marker is now
  released again when the attempt's transaction aborts
  (``kv.release_key_on_abort()``), which keeps the fail-closed
  "consumed on receipt" behaviour for a committed submission while letting
  the retry pass its own token check. Tests:
  ``test_kv.py::ReleaseKeyOnAbortTests``,
  ``test_auth_services.py::AuthServiceTests::test_replay_marker_is_released_when_the_attempt_aborts``
  and
  ``test_integration_views.py::SurveyViewIntegrationTests::test_save_poll_releases_the_replay_marker_when_the_attempt_aborts``.
- Document the fixed retry behaviour in ``docs/security.rst`` (replay
  protection) and ``docs/load-testing.rst`` (the conflict hotspot is no
  longer an auth failure, but the conflict rate remains the scaling
  ceiling of the write path).


1.0b2 (released 2026-09-13)
---------------------------

- Set the package version to ``1.0b2``.
- Add the optional GenericSetup profile ``zopyx.surveyjs:demo``
  (``profiles/demo/``, handlers in ``demo_profile.py``). It seeds the four
  SurveyJS theme presets (``light``, ``dark``, ``light-no-panels``,
  ``dark-no-panels``) and creates a published ``demo-forms`` folder with three
  complex English example forms, one per scope and each using a different
  theme: employee onboarding, customer satisfaction and conference
  registration. Both import steps are idempotent, and a form gets a new version
  only when its shipped definition changed, so re-applying the profile after an
  upgrade refreshes the demo content without duplicating anything.
- Add the Plone site distribution ``surveyjs`` (``distributions.zcml`` plus
  ``distributions/surveyjs/``). It creates a Classic UI site with this add-on
  installed and uses the demo profile as its example content, so the themes and
  the ``demo-forms`` folder are created when a site is created with example
  content (``setup_content``). Documented in ``docs/distribution.rst``.
- Add seven diagrams to the documentation (``docs/_static/diagrams/``): the
  component overview and the submission lifecycle, the validation pipeline, the
  deployment topology, the token lifecycle, the export pipeline and the storage
  backends. Every raster image links to its interactive HTML artifact (zoom,
  pan, light/dark themes, guided views, search), the generator specifications
  ship alongside so the diagrams stay reproducible, and the images are embedded
  in ``overview.rst``, ``actions.rst``, ``validation.rst``, ``storage.rst``,
  ``security.rst``, ``exports.rst`` and ``installation.rst``.
- Fix ``browser/ai.py``: ``_to_jsonable()`` logged from its ``except`` branches
  through a module logger that was never defined, so a serializer method that
  raised turned the whole call into a ``NameError`` instead of falling through
  to the next strategy (``vars(value)``). The logger is defined now, and
  ``tests/test_ai.py::AIViewTests::test_to_jsonable_survives_failing_serializer_methods``
  covers the fallback.
- Make the repository pass ``ruff`` completely: ``ruff format`` and
  ``ruff check --fix`` reformatted 41 files (docstring whitespace, blank lines
  after the import block, import grouping, comment indentation) without any
  behaviour change, and the ten findings that survived the automatic fixes were
  fixed by hand — the missing logger above, an unused
  ``PDFFormNotFoundError`` re-export in ``browser/fillable_pdf.py``, and unused
  locals in the token-store and theme-manager tests, which now assert the
  behaviour their comments only described. ``RELEASE.rst`` requires a clean
  ``ruff check``/``ruff format --check`` run as part of the release gate and no
  longer tolerates pre-existing findings.


1.0b1 (released 2026-09-12)
---------------------------

First beta release. The functional changes since the last published version on
PyPI (``1.0a4``) are described in the ``1.0a5``–``1.0a7`` sections below; the
entries here are the release-preparation changes of the beta itself.

- Set the package version to ``1.0b1``.
- Declare the runtime dependencies that previously existed only in this
  repository's buildout: ``privacyforms.ai`` (imported by the AI generator,
  the AI service and the model vocabulary) and ``privacyforms.pdf`` (the
  fillable-PDF workflow). PDF *filling* needs PyMuPDF, which is shipped as the
  optional extra ``zopyx.surveyjs[pdf]`` instead of a hard requirement because
  it is dual-licensed (AGPL-3.0 or a commercial Artifex licence).
- Import ``privacyforms_ai`` lazily (``browser/services/ai.py:get_ai_helper()``)
  instead of at module level in ``browser/ai.py``. A deployment without the
  helper now fails the single AI feature with an actionable message instead of
  failing while Zope configures the add-on (ZCML resolves ``.ai.AIView``).
- Remove unreachable PDF code: ``browser/services/pdf.py`` (no caller at all,
  its ``extract_mode="llm"`` branch imported the deleted ``ai_generator``
  module) and ``pdf_forms.py`` (the unwired pdfcpu pipeline, reachable only
  from the removed module). The supported paths are the AI generator
  (``@@ai-upload``) and the fillable-PDF workflow.
- Documentation corrections: the fillable-PDF pages no longer claim that
  survey data is merged into a PDF template (values come from the fill form,
  keyed by raw PDF field names; signature fields are never written), the
  ``todo`` page is replaced by ``limitations.rst`` documenting the known gaps
  (rate limiting, automatic PDF merge, security items tracked in SECURITY.md,
  multi-server KV behaviour), the stale test-baseline numbers in ``SECURITY.md``
  and ``docs/security.rst`` are refreshed to the measured 475 Plone tests /
  115 pytest tests, and ``docs/old/`` carries a README marking its files as
  historical, non-authoritative notes.
- Add ``RELEASE.rst`` with the release checklist, and use Python 3.14 in the
  PyPI/TestPyPI publish workflows so the publishing interpreter matches the
  one the test suite runs on.
- Enable the ``pdf`` extra in this repository's buildout (``base.cfg``) so the
  documented "Download Filled PDF" workflow actually works in the dev and demo
  instance; PyMuPDF was previously missing there, so the feature failed with
  "PyMuPDF is required". PyMuPDF stays an extra because of its dual licence
  (AGPL-3.0 or commercial).
- Remove the pdfcpu binary from the container image and delete the unreachable
  pdfcpu CLI wrapper ``pdf_form_extract.py`` together with its tests. With
  ``pdf_forms.py`` gone, nothing used the binary any more; the supported PDF
  extraction path is ``privacyforms.pdf``.
- Remove the remaining add-on-template leftovers: ``constraints.txt`` (it only
  contained ``-c constraints_plone52.txt``), ``.travis.yml`` and
  ``.gitlab-ci.yml`` (both pinned to ``python:2.7``). GitHub Actions is the CI.
- Ignore the local buildout variant ``test-6.2.x.cfg`` and the local ``uv.lock``
  in ``.gitignore`` (``requirements.txt`` pins the buildout toolchain).
- ``SECURITY.md`` now itemises the unfixed security findings with location,
  impact and recommendation — SSRF via ``post_endpoint_url``, missing rate
  limiting, CSV/XLSX formula injection, unaudited exports, token-store
  atomicity, key length/rotation, missing token/session binding, container
  hardening, dependency pinning, bot controls, output encoding and CSRF —
  instead of naming them in prose only.
- Add ``scripts/invalidate_tokens.py`` to invalidate the tokens of a leaked
  CSV export across all surveys (dry run by default, ``--apply`` to write).


1.0a7 (unreleased)
------------------

- Update the vendored SurveyJS browser bundles, translations, and server-side
  validator to SurveyJS 3.0.4.
- Build the validator without Deno's 24-hour minimum-dependency-age window, so
  a deliberately pinned ``survey-core`` release compiles immediately instead of
  failing the CI validator job and install-time builds for a day after each
  upstream release.
- Remove a timing race from the KV store TTL expiry test that failed
  intermittently on loaded CI runners.
- Correct the package metadata: the PyPI project URLs now point at the actual
  repository (``zopyx/zopyx.surveyjs``) instead of the never-existing
  ``collective/zopyx.surveyjs``, and they document where the documentation
  and the changelog live. The classifiers now list only the supported
  platform (Plone 6.2, replacing the obsolete Plone 5.2 entry) and the
  Python versions that CI actually exercises (3.12, 3.13, 3.14).
- Add a CI job that installs the built distribution and runs the Plone-free
  test subset (converters, schema, validator wrapper) on Python 3.12, 3.13
  and 3.14, so the advertised Python support is verified rather than assumed.
- Remove the legacy Plone 5.2 buildout configuration (``test_plone52.cfg``)
  and the ``tox.ini`` inherited from the add-on template, which still
  targeted Python 2.7/3.7 and Plone 4.3–5.2 and referred to a constraints
  file that no longer exists.
- Exclude local-only documentation from the source distribution:
  ``docs/old`` describes removed features, ``docs/html``/``docs/_build`` are
  artifacts of a local ``make docs`` run.
- Tag pre-releases (``a``/``b``/``rc``) are published as GitHub pre-releases
  instead of full releases, so a beta is never offered as the latest release.
- Ignore generated security-review artifacts and local scratch files
  (``tokens.csv``, the vulnerability report snapshots, ``tmp/``, local
  agent/tool directories) so they cannot be committed accidentally.


1.0a6 (unreleased)
------------------

- Add per-survey SurveyJS theme selection with default theme support.
- Add the Theme Manager configlet, theme creation/upload actions, and
  improved upload and creation button styling with icons.
- Improve the theme editor toolbar with semantic action colors and a restore
  version action icon.
- Apply panelless SurveyJS themes correctly in the editor preview.
- Show version numbers in the theme history and restore-version dialog.
- Update the vendored SurveyJS browser bundles, translations, and server-side
  validator to SurveyJS 3.0.2.
- Fix CI buildout action paths and use Python 3.14 for the Plone environment.


1.0a5 (unreleased)
------------------

- Version bump to 1.0a5 to trigger a fresh CI run of all workflows.


1.0a4 (released 2026-08-11)
---------------------------

- Fix: the generated demo site (``scripts/init_plone.py``) showed up without
  any theme. ``addPloneSite`` was called with an invalid ``distribution``
  keyword (the parameter is ``distribution_name`` since Plone 6.1), so the
  classic distribution never ran and the Plone Classic theme (Barceloneta)
  was never applied. Use ``distribution_name`` and enable the ``barceloneta``
  theme instead of ``privacyforms.theme``.


1.0a3 (released 2026-08-11)
---------------------------

- Nothing changed yet.


1.0a2 (released 2026-08-11)
---------------------------

- Nothing changed yet.


1.0a1 (unreleased)
------------------

- Initial release.
  [zopyx]
