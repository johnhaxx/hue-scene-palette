# Independent review candidate

Unpublished source snapshot; the candidate has not been deployed to the live HA instance.

## Verification, December 6, 2026

20 tests passed inside HA Core 2026.12.0 with aiohue 4.9.2. Earlier versions
were verified on a real Bridge Pro with 93 scene resources. Mocked tests cover
renames, multi-bridge mapping, disconnected bridges, effects, subscription
cleanup and authorization of explicit recall.

Synthetic benchmark using 600 typed regular scene resources on three mock
bridges, 100 updates: median 10.33 ms, p95 11.43 ms, mean CPU 10.43 ms/update.
Incremental peak traced Python allocation 319.4 KiB in ten updates. These
measurements include playback metadata, not total memory or network latency.

## Changes during review

- Handle missing native API/controllers gracefully.
- Skip malformed playback metadata without losing valid palette data.
- Explicit recall fails closed if the native scene controller is unavailable.
- Benchmark now uses typed scene resources and verifies playback coverage.

## Reproduce

With HA dependencies installed, run from the repository root:

    PYTHONPATH=. python3 -m unittest discover -s tests -v
    PYTHONPATH=. python3 tests/benchmark.py

## Independent review priorities

- Internal Hue API dependencies and event subscription lifecycle under reload,
  disconnect, setup failure and HA upgrades. Polling is a fallback.
- Permission checks, service registration/unload, multi-bridge UUID resolution.
  The sensor exposes scene IDs, palette colors and playback/effect metadata to
  users who can read that sensor; evaluate restricted-user visibility.
- Malformed input, color precedence, scene size, event coalescing, recorder exclusion.
- Cache reading has no extra bridge traffic. Only explicit recall sends a request.
- Actual HA install/uninstall, standard V2 bridges, real multi-bridge and outage
  behavior, restricted-user tests and compatibility with other HA releases.

## Publication gates

Choose a license, real repository owner and support links. Manifest still needs
documentation, issue_tracker and codeowners values before catalog validation.
Validate with current Marketplace/HACS requirements. Do not publish credentials,
private dashboards, registry dumps, production logs, or household-specific examples.
