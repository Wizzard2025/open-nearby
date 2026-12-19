# Release scan 1.10.0

Quality gate **Strict (open-nearby)**: **OK**

| Condition | Actual | Fails when | Status |
|---|---|---|---|
| new_duplicated_lines_density | 0.0 | GT 3 | OK |
| duplicated_lines_density | 0.0 | GT 3 | OK |
| blocker_violations | 0 | GT 0 | OK |
| new_software_quality_maintainability_rating | 1 | GT 1 | OK |
| new_software_quality_reliability_rating | 1 | GT 1 | OK |
| new_software_quality_security_rating | 1 | GT 1 | OK |
| new_violations | 0 | GT 0 | OK |
| software_quality_maintainability_rating | 1 | GT 1 | OK |
| software_quality_reliability_rating | 1 | GT 1 | OK |
| software_quality_security_rating | 1 | GT 1 | OK |

Lines of code: 6825. Open issues: 532. Hotspots to review: 0.

Open issues by quality: maintainability 532.
Most frequent rules: javascript:S121 (296), javascript:S2681 (22), css:S4664 (19), python:S3776 (17), python:S7498 (16), javascript:S134 (15), javascript:S3776 (13), python:S1192 (13).

Recorded reviews applied (tools/sonar/reviews.json): 0 hotspots, 2 false positives.

SonarQube 26.11.0.134175, profile "Strict (open-nearby)", scanner 12.4.0.4321_8.4.0.

# Dependency check

| Package | Version | Ecosystem | Where |
|---|---|---|---|
| maplibre-gl | 5.24.1 | npm | index.html:36 (CDN) |
| maplibre-gl | 5.24.1 | npm | index.html:242 (CDN) |
| @supabase/supabase-js | 2.118.0 | npm | index.html:245 (CDN) |
| opening_hours | 3.14.0 | npm | index.html:244 (vendored vendor/opening_hours.js) |
| suncalc | 1.9.0 | npm | index.html:243 (vendored vendor/suncalc.js) |
| @mapbox/mapbox-gl-rtl-text | 0.3.0 | npm | app.js:493 (vendored vendor/mapbox-gl-rtl-text.js) |
| actions/checkout | 4.4.0 | GitHub Actions | .github/workflows/deploy.yml:15 (workflow) |
| actions/setup-python | 5.6.0 | GitHub Actions | .github/workflows/deploy.yml:16 (workflow) |
| actions/upload-pages-artifact | 3.0.1 | GitHub Actions | .github/workflows/deploy.yml:33 (workflow) |
| actions/deploy-pages | 4.0.5 | GitHub Actions | .github/workflows/deploy.yml:41 (workflow) |
| duckdb | 2.0.0 | PyPI | .github/workflows/deploy.yml:23 (workflow) |

Findings: 0


