# Changelog

## 0.2.3 (unreleased)

### Changed
- The `recall_scene` action is registered when the integration loads, not per config entry, so automations validate even while the sensor is unloaded. It no longer disappears on unload.
- A change in any Hue bridge config entry's state (reload, reconnect) triggers a prompt refresh and resubscription, instead of waiting up to 30 seconds for the next poll.
- The sensor uses entity name translations, an icon translation, and the diagnostic entity category. Its unique ID (`hue_scene_palette_companion`) and display name are unchanged, so existing entity IDs are kept.
- Only one installation per Home Assistant instance (`single_config_entry`), enforced by Home Assistant itself. The existing unique-ID check is kept.
- Action names, descriptions and mode labels moved to translations; `icons.json` added.
- Sensor state set up once at startup (previously updated twice).

### Added
- Contract tests against the real Home Assistant and aiohue classes the integration depends on.
- End-to-end tests in a real Home Assistant test instance: config flow, YAML import, setup and unload, entity ID preservation, event coalescing, Hue reload, offline bridges and recall permissions.
- CI for hassfest, HACS validation and tests across Home Assistant releases; Dependabot.
- HACS installation documentation.

### Compatibility
- Minimum Home Assistant version lowered from 2026.12.0 to 2026.1.0, the oldest release tested. Releases using aiohue 4.7 (for example 2025.1 and 2025.7) lack the scene status model that playback status needs.
