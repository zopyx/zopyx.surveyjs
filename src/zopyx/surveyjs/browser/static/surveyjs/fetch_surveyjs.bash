#!/bin/bash
# Fetch the vendored SurveyJS/browser assets from unpkg.
#
# Run from this directory:  bash fetch_surveyjs.bash
#
# Every version is pinned here on purpose: these files are committed to the
# repository, so an unpinned URL turns "re-run the recipe" into "silently ship
# whatever upstream published last night". The pins are also the input to the
# dependency audit (see the 2026-11-29 CVE audit in CHANGES.rst).
set -euo pipefail

# Patch release of the 3.2 line. 3.3.0 exists; a survey minor changes both the
# renderer and the creator and needs the screenshot suite as its own change.
SURVEY_VERSION="3.2.8"
CHART_VERSION="4.6.3"

# jsPDF 2.5.1 carried ten advisories, two of them CRITICAL (local file
# inclusion/path traversal, HTML injection in new-window paths). survey-pdf
# declares "jspdf: ^2.3.0 || ^3 || ^4", so 4.2.1 is inside its supported range.
JSPDF_VERSION="4.2.1"

# plotly is only used by the analytics/monitor charts. 4.x is a new major and
# has to pass the screenshot suite, so the pin stays on the 3.x line. The old
# recipe left plotly unpinned, which is how 3.7.0 got here in the first place.
PLOTLY_VERSION="3.7.0"

wget -O jspdf.umd.min.js "https://unpkg.com/jspdf@${JSPDF_VERSION}/dist/jspdf.umd.min.js"
wget -O plotly.min.js "https://unpkg.com/plotly.js-dist-min@${PLOTLY_VERSION}/plotly.min.js"
wget -O chart.umd.min.js "https://unpkg.com/chart.js@${CHART_VERSION}/dist/chart.umd.min.js"
wget -O survey.analytics.min.css "https://unpkg.com/survey-analytics@${SURVEY_VERSION}/survey.analytics.min.css"
wget -O survey.analytics.min.js "https://unpkg.com/survey-analytics@${SURVEY_VERSION}/survey.analytics.min.js"
wget -O survey-core.min.css "https://unpkg.com/survey-core@${SURVEY_VERSION}/survey-core.min.css"
wget -O survey.core.min.js "https://unpkg.com/survey-core@${SURVEY_VERSION}/survey.core.min.js"
wget -O survey.i18n.min.js "https://unpkg.com/survey-core@${SURVEY_VERSION}/survey.i18n.min.js"
wget -O contrast-dark.min.js "https://unpkg.com/survey-core@${SURVEY_VERSION}/themes/contrast-dark.min.js"
wget -O contrast-light.min.js "https://unpkg.com/survey-core@${SURVEY_VERSION}/themes/contrast-light.min.js"
wget -O index.min.js "https://unpkg.com/survey-core@${SURVEY_VERSION}/themes/index.min.js"
wget -O survey-creator-core.i18n.min.js "https://unpkg.com/survey-creator-core@${SURVEY_VERSION}/survey-creator-core.i18n.min.js"
wget -O survey-creator-core.min.css "https://unpkg.com/survey-creator-core@${SURVEY_VERSION}/survey-creator-core.min.css"
wget -O survey-creator-core.min.js "https://unpkg.com/survey-creator-core@${SURVEY_VERSION}/survey-creator-core.min.js"
mkdir -p ui-presets
wget -O ui-presets/index.min.js "https://unpkg.com/survey-creator-core@${SURVEY_VERSION}/ui-presets/index.min.js"
wget -O ui-preset-editor.min.js "https://unpkg.com/survey-creator-core@${SURVEY_VERSION}/ui-preset-editor.min.js"
wget -O survey-creator-js.min.js "https://unpkg.com/survey-creator-js@${SURVEY_VERSION}/survey-creator-js.min.js"
wget -O survey-js-ui.min.js "https://unpkg.com/survey-js-ui@${SURVEY_VERSION}/survey-js-ui.min.js"
wget -O survey.pdf.min.js "https://unpkg.com/survey-pdf@${SURVEY_VERSION}/survey.pdf.min.js"
