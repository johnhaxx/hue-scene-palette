# Review notes

Development snapshot; not a public release.

## Verification

Seven unit tests run inside Home Assistant Core 2026.12.0 with aiohue 4.9.2.
One real Hue V2 Bridge Pro produced 93 scene gradients; multiple bridges and
disconnect/reconnect covered by mocked entries. Synthetic 600-scene, three-bridge
benchmark (100 timed updates): 8.87 ms median, 10.20 ms p95, 8.96 ms mean CPU time;
171.1 KiB peak incremental traced Python allocations during a separate ten-update
memory run. This is not total process RAM or a physical multi-bridge test.

## Reproduce

With HA dependencies installed and the repository root on PYTHONPATH:

python3 -m unittest discover -s tests -v
PYTHONPATH=. python3 tests/benchmark.py

## Independent review priorities

- Reliance on native Hue runtime internals; supported versions and fail-safe behavior.
- Config flow, unload/reload, no extra bridge traffic or credential exposure.
- Entity registry UUID mapping across bridge connections and renamed entities.
- Conversion of static color, temperature and gradient actions, malformed inputs,
  unsupported smart scenes, white-only approximations.
- Polling overhead, recorder exclusion, state attribute size and schema stability.
- HACS requirements and installation lifecycle.

## Outstanding validation

Physical standard bridge, real multi-bridge setup, actual bridge outage, and clean
install/uninstall in an isolated HA instance. No public distribution until review,
license selection and catalog validation.
