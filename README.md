# Hue Scene Palette

<img src="custom_components/hue_scene_palette_companion/brand/icon.png" width="96" alt="Hue Scene Palette project icon">

An optional Home Assistant companion integration for [Hue Room Cards](https://github.com/johnhaxx/hue-room-cards).

It exposes representative two-stop display gradients and live playback status for Hue V2 scenes, by reading the existing native Philips Hue integration's in-memory scene cache. No additional pairing, credentials or cloud service is required. Reading the cache sends no extra requests to the bridge; the explicit scene recall action uses the existing authenticated connection.

> **Status:** pre-release; no public release yet. Version 0.2.3 is running on a real Hue Bridge Pro, with 93 scene palettes discovered. Broader hardware compatibility testing is ongoing.

This is an independent community project, not affiliated with Philips Hue or Home Assistant.

## Screenshots

The integration is configured through the standard Home Assistant integration interface.

<img src="assets/screenshots/integration-overview.jpg" width="440" alt="Hue Scene Palette version 0.2.3, installed with one entity in Home Assistant">

The companion sensor reports the number of available scene palettes. This example shows 93 scenes from a connected Hue Bridge Pro.

<img src="assets/screenshots/palette-sensor.jpg" width="760" alt="Hue Scene Palette Companion sensor reporting 93 scene palettes">

## Installation

### Home Assistant Marketplace / HACS (custom repository)

> Installation instructions are for the upcoming public release. The repository is currently in private pre-release testing.

1. Open **Settings → Marketplace** (Home Assistant 2026.11+) or HACS on older versions, and open the custom repositories menu.
2. Add `https://github.com/johnhaxx/hue-scene-palette` with the category **Integration**.
3. Install **Hue Scene Palette** and restart Home Assistant.
4. Add **Hue Scene Palette** under **Settings → Devices & services → Add integration**.

### Manual

Copy `custom_components/hue_scene_palette_companion` into your configuration's `custom_components` directory, restart Home Assistant, and add the integration as above.

### Requirements

- Home Assistant 2026.1 or newer (tested on 2026.1.3, 2026.4.4, 2026.10.4 and 2026.12.0).
- The native Philips Hue integration, with at least one V2 bridge. V1 bridges are counted but not supported.
- One installation per Home Assistant instance (enforced).

An existing `hue_scene_palette_companion:` YAML entry still creates the config entry, for compatibility; new installations should use the UI.

## Output

One diagnostic sensor (default entity ID `sensor.hue_scene_palette_companion`). Its state is the number of scene gradients from currently connected V2 bridges. Its attributes include:

- `palette_provider`: `hue_scene_palette_companion`
- `palette_schema`: `1`
- `palettes`: map from Home Assistant scene entity IDs to two `#rrggbb` values
- `playback_schema`: `1`
- `scene_playback`: map from regular scene entity IDs to `dynamic` (capability), `auto_dynamic` (saved preference), `active` (`inactive`, `static`, `dynamic_palette` or `unknown`) and `effects` (explicit effect identifiers)
- `dynamic_scenes`, `playing_scenes`, `playback_scenes`: counts for diagnostics
- `connected_bridges`, `configured_bridges`, `unsupported_bridges`: bridge diagnostics

Hue Room Cards discovers the provider by these versioned attributes, not by entity ID, so renaming the sensor is safe.

Scene events trigger a coalesced cache refresh, and so does any change in a Hue bridge config entry's state (for example a reload or reconnect). A 30-second poll of the in-memory cache is the fallback; it sends no network requests. Scene entity IDs are resolved through config-entry-scoped entity registry IDs, so renamed entities and multiple bridges are supported. Disabled or unresolved scene entities and unsupported palettes are omitted. If all bridges are offline, the provider becomes unavailable. The `palettes` and `scene_playback` maps are excluded from recorder history.

The whole `scene_playback` map is re-sent to open dashboards whenever any scene's status changes. That is negligible for typical installations (around 100 scenes is roughly 10 KB); very large installations may notice it.

### Privacy

Anyone who can read Home Assistant states can see which scene is active in each room, in real time. The same information is already visible from light and scene states, but consider it if you use restricted users.

## Gradients

Gradients are representative UI colors, not exact rendered light output: widely spaced colors are selected from the scene palette or static actions, and the second stop is darkened. Color-temperature and gradient-point actions are supported. When a normal color palette is absent, explicit Hue V2 effect parameters (XY chromaticity and color temperature) from the scene palette or individual light actions are used; effect names are never used to invent colors. On/off-only scenes use a neutral approximation. Smart scenes without usable palette data are omitted.

## Recall action

`hue_scene_palette_companion.recall_scene` takes one Hue scene entity ID and a `mode`:

- `follow`: recall respecting the scene's saved autoplay preference.
- `static`: recall the saved static colors.
- `dynamic`: start dynamic palette playback (only for dynamic-capable scenes).

It checks that the calling user may control the scene, resolves the native Hue registry entry, and sends only a recall request through the existing authenticated connection. It does not freeze the current animation frame or change `auto_dynamic`. Smart scenes are not supported. No bridge writes occur except when a user or automation explicitly invokes this action. The action is available whenever the integration is installed, even while its sensor is unloaded.

## Compatibility notes

The integration reads Hue runtime objects, which are internal Home Assistant APIs and may change. The contract tests in `tests/test_contract.py` check every internal it relies on against the installed Home Assistant and aiohue versions, and CI runs them weekly. Standard V2 bridges and the Bridge Pro are both intended to work; only the Pro has been verified on real hardware. Multiple bridges, disconnects, reloads and renames are covered by automated tests.

## Development

```sh
# Full Home Assistant test harness (Python 3.14):
pip install -r requirements_test.txt
python -m pytest -v

# Against a specific Home Assistant release (unit and contract tests;
# the harness-only tests are skipped):
pip install "homeassistant==2026.12.0" "aiohue==4.9.3" pytest pytest-asyncio
python -m pytest -v

# Synthetic benchmark:
PYTHONPATH=.:tests python tests/benchmark.py
```

See `RELEASING.md` for the release process and `CHANGELOG.md` for changes.

## License

Licensed under the [Apache License, Version 2.0](LICENSE) (SPDX: `Apache-2.0`). Third-party dependencies retain their own licenses.
