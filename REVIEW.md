# Review candidate after independent review

Unpublished companion 0.2.3, installed on a real Hue Bridge Pro.
Preserves the existing unique ID and schema; adds native HA contract tests,
config-flow/setup/unload/permission integration tests, reload subscription
handling, diagnostic metadata and translated service descriptions.

## Verification
December 6, 2026: independently reproduced 20 unit tests and six contract
tests inside HA Core 2026.12.0 with aiohue 4.9.2. No test dependencies installed
into the production container. The nine additional full-harness tests were
reported passing by the independent reviewer on HA 2026.10.4/aiohue 4.9.0;
not independently rerun in the production container. The full GitHub HA test
harness and the 2026.1.3 and 2026.12.0 jobs subsequently passed, as did hassfest.
HACS validation was skipped while private. The live upgrade preserved the
existing entity ID and reported 93 palettes with one connected bridge; the
custom icon was confirmed in the HA UI.
600 scenes, three mock bridges: 10.74 ms median, 12.22 ms p95;
319.5 KiB peak incremental traced allocations, not total process memory.

    python -m pip install -r requirements_test.txt
    python -m pytest -v
    PYTHONPATH=.:tests python tests/benchmark.py

The 2026.1.0 compatibility floor is based on the independent review's
2026.1.3 contract/unit tests; clean install on the floor is still unverified.
Standard bridge, multi-bridge hardware, actual outages, restricted-user tests
and HACS installation/uninstallation remain release gates.
See RELEASING.md for remaining repository identity and manifest/branding requirements.

## License

Apache-2.0 adopted by the owner. The companion imports Home Assistant and aiohue (Apache-2.0) and Voluptuous (BSD-3-Clause) from the existing Python environment; those dependencies are not bundled. No copied third-party source or required additional attribution was identified in the inspected tracked files; this is not an exhaustive provenance audit.
