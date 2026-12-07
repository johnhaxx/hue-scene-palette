# Hue Scene Palette

An optional Home Assistant integration that provides scene colors and live playback information for [Hue Room Cards](https://github.com/johnhaxx/hue-room-cards).

<img src="assets/screenshots/integration-overview.jpg" width="440" alt="Integration overview">

## Features

- Automatic Hue scene palette discovery.
- Scene gradients for dashboard cards.
- Live dynamic and static playback status.
- Special effect identification.
- Explicit static and dynamic scene activation.
- Automatic updates when scenes change.

Uses the existing Home Assistant Hue integration. No additional pairing, credentials, cloud services, or bridge polling required.

## Installation

**Requirements:**
- Home Assistant 2026.1 or newer.
- Philips Hue integration with a V2 bridge.

### Marketplace / HACS

1. Open Custom repositories.
2. Add `https://github.com/johnhaxx/hue-scene-palette` as an Integration repository.
3. Install Hue Scene Palette.
4. Restart Home Assistant.
5. Go to Settings → Devices & services → Add integration.
6. Select Hue Scene Palette.

### Manual

Copy `custom_components/hue_scene_palette_companion` into your Home Assistant `custom_components` directory, restart Home Assistant, and add the integration.

## Usage

Hue Room Cards automatically discovers the companion integration. No additional card configuration is required.

The integration creates a sensor:

`sensor.hue_scene_palette_companion`

Its state represents the number of available scene palettes.

<img src="assets/screenshots/palette-sensor.jpg" width="760" alt="Palette sensor">

### Sensor attributes

| Attribute | Description |
|---|---|
| `palettes` | Scene gradient colors |
| `scene_playback` | Playback status and special effects |
| `dynamic_scenes` | Dynamic-capable scene count |
| `playing_scenes` | Active dynamic scene count |
| `playback_scenes` | Scenes with playback metadata |
| `connected_bridges` | Connected Hue bridges |
| `configured_bridges` | Configured V2 bridges |
| `unsupported_bridges` | Unsupported V1 bridges |
| `palette_provider` | Provider identifier |
| `palette_schema` | Palette schema version |
| `playback_schema` | Playback schema version |

## Scene recall action

The integration provides an action for explicit scene playback control:

```yaml
action: hue_scene_palette_companion.recall_scene
data:
  entity_id: scene.example_evening
  mode: static
```

| Mode | Behavior |
|---|---|
| `follow` | Respect saved Hue autoplay settings |
| `static` | Recall saved static scene |
| `dynamic` | Start dynamic playback |

The action respects Home Assistant user permissions and does not modify saved scene settings.

## Compatibility

- Designed for Hue V2 bridges and Hue Bridge Pro.
- Tested on physical Bridge Pro hardware.
- Multiple bridges, renamed entities, and reconnection handling are covered by automated tests.
- V1 bridges are not supported.

Scene gradients represent approximate scene colors rather than exact light output. The integration uses internal Hue APIs, with automated compatibility tests across supported Home Assistant versions.

Scene data is accessible to users with permission to read Home Assistant states. Large palette and playback maps are excluded from recorder history.

## Development

```bash
pip install -r requirements_test.txt
python -m pytest -v
```

See the [changelog](CHANGELOG.md) for updates.

## License

[Apache License 2.0](LICENSE)

Independent community project, not affiliated with Philips Hue or Home Assistant.
