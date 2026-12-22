=============================
License Key and AI Parameters
=============================

The SurveyJS license key and the AI generator parameters are written into the
Plone registry by ``scripts/init_plone.py`` while the demo site is built. How
the values reach that script differs between local development, local Docker
builds, and the Vercel deployment. This page documents all three paths.

Registry records
================

.. list-table::
   :header-rows: 1

   * - Setting
     - Registry record
     - Purpose
   * - SurveyJS License Key
     - ``zopyx.surveyjs.interfaces.IFormsSettings.surveyjs_license_key``
     - License for the commercial SurveyJS components. Without a key the
       editor/viewer run in evaluation mode and show the SurveyJS
       "Unlicensed" watermark.
   * - AI model
     - ``zopyx.surveyjs.interfaces.IFormsSettings.ai_model``
     - Model for the AI generator (a ``schema.Choice`` against the
       ``AIModels`` vocabulary, i.e. only models known to the ``llm`` plugin
       registry are accepted).
   * - AI API key
     - ``zopyx.surveyjs.interfaces.IFormsSettings.ai_api_key``
     - Provider API key for the AI generator (``schema.Password``; empty
       values are ignored, so a blank key never overwrites a stored one).

Key format
==========

SurveyJS expects the **raw key** in the format ``<uuid>;1=YYYY-MM-DD``
(49 characters, e.g. ``…;1=2027-01-15``) — base64-encoded values produce the
"Unlicensed" watermark even when the record is set. ``init_plone.py``
normalizes the value automatically: if the value (or its padding-tolerant
base64 decoding) does not match the raw-key pattern it is stored unchanged.

SurveyJS license key — sources and precedence
=============================================

``configure_surveyjs_license()`` in ``scripts/init_plone.py`` resolves the
key in this order:

1. **Key file** — ``surveyjs.licensekey`` (next to the repository root or in
   the current working directory). Local Docker builds can provide this file
   explicitly.
2. **1Password fallback** — ``op read "op://Private/SurveyJS License
   Key/Licence"`` via the 1Password CLI. The field is spelled **"Licence"**
   (British spelling, not "License") and lives in the personal "Private"
   vault. This path is for **local development only** — it relies on the
   desktop-app authentication of the ``op`` CLI and is not usable in CI
   (1Password service accounts cannot be granted access to personal vaults,
   so a ``OP_SERVICE_ACCOUNT_TOKEN`` in GitHub Actions cannot read this
   item).

The Vercel build provides neither source. Its demo therefore runs in
evaluation mode with the SurveyJS "Unlicensed" watermark.

Failure handling is fail-open: a missing file, missing ``op`` CLI, timeout,
or non-zero exit logs a message and the demo continues without a license key
(watermark visible).

AI parameters — environment variables
=====================================

``configure_ai_model_from_env()`` reads two environment variables:

* ``AI_MODEL`` — the model name (e.g. ``gpt-4o``). Locally it comes from
  ``.env``; a local Docker build can receive it as an explicit BuildKit
  secret. The Vercel build leaves it unset.
* ``AI_API_KEY`` — the provider API key. ``OPENAI_API_KEY`` is kept as a
  fallback for local ``.env`` setups. The Vercel build leaves it unset.

Validation is fail-closed for the model: ``ai_model`` is a ``schema.Choice``
against the ``AIModels`` vocabulary, so an invalid model name raises
``ConstraintNotSatisfied`` and aborts the whole init run (a build with a
typo'd model fails loudly instead of silently shipping an unconfigured AI).
A missing key (or model) simply skips the corresponding record.

Vercel deployment (``Dockerfile.vercel``)
=========================================

The Vercel image builds the demo site at image build time with
``RUN .venv/bin/zconsole run instance/etc/zope.conf scripts/init_plone.py``
(the uv-only installation, no buildout). Vercel's Buildah
builder does not support ``RUN --mount=type=secret``, so the Dockerfile
deliberately omits the AI build secrets. It also supplies no SurveyJS license
key and removes any key file in the same init ``RUN``.

``.vercelignore`` excludes ``.env*``, local build artifacts, dependency trees,
and local source checkouts from the upload. The build installs the required
sibling packages directly from git via ``uv pip install``. No license key or AI
credentials are baked into the Vercel image.

Local Docker build (``make build``)
===================================

A plain ``docker build`` does not provide the BuildKit secrets, so the AI
parameters stay unset (fail-open). To test the AI wiring locally pass dummy
secrets:

.. code-block:: shell

   AI_MODEL=gpt-4o AI_API_KEY=sk-test-… docker build \
       --secret id=ai_model,env=AI_MODEL \
       --secret id=ai_api_key,env=AI_API_KEY \
       -t privacyforms/demo .

For the license key, place a ``surveyjs.licensekey`` file in the repository
root (the local ``op`` CLI fallback also works when the 1Password desktop
app is running).

Important: ``.env`` never reaches the Docker or Vercel image
============================================================

``.dockerignore`` and ``.vercelignore`` exclude environment files from their
respective build contexts, and the builds receive no environment variables.
The ``.env`` chain (``.env.encrypted`` → ``scripts/filecrypt.py`` →
``load_env_file()``) and the ``SURVEY_SMTP_*`` / ``OPENAI_API_KEY`` variables
therefore apply to **local non-Docker development only**. Explicit BuildKit
secrets for a local Docker build are separate from this chain.

Verification
============

* Registry: Site Setup → Forms → SurveyJS fieldset (license key) / AI
  fieldset (model, key), or ``api.portal.get_registry_record`` for the
  records listed above.
* Editor DOM: the survey editor template renders
  ``data-license-key`` from the registry record; a raw 49-character value
  there means the license is active.
* Build log: local image builds with explicit secrets show the masked
  "Configured …" lines. The current Vercel build instead logs that no
  SurveyJS license key was found and skips the AI configuration.
