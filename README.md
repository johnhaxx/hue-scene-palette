# Hue Scene Palette

A Home Assistant companion integration for Hue Room Cards.
It exposes representative two-stop display gradients for Hue V2 scenes by reading
the existing native Hue integration's in-memory scene cache. No additional pairing, credentials or cloud service is required. Reading the cache sends no extra HTTP requests; explicit scene recall uses the existing authenticated connection.

## Installation (development)

Copy custom_components/hue_scene_palette_companion into the HA configuration
custom_components directory, restart Home Assistant, and add Hue Scene Palette
under Settings > Devices & services > Add integration. A native Philips Hue
integration must already be installed. Install only one companion per HA instance.
The HACS manifest is prepared for a future release; this is not a published HACS
repository yet.

## Output

The sensor's numeric state is the count of scene gradients from currently
connected V2 bridges. Its attributes include:

- palette_provider: hue_scene_palette_companion
- palette_schema: 1
- palettes: map from actual Home Assistant scene entity IDs to two #rrggbb values
- connected_bridges, configured_bridges, unsupported_bridges: bridge diagnostics

Scene events trigger a coalesced cache refresh; every 30 seconds the sensor also scans the native integration's event-updated
cache, with no additional network requests. It uses config-entry-scoped entity
registry UUIDs so renamed entities and multiple bridges are supported. Disabled
or unresolved scene entities and unsupported palettes are omitted. If all bridges
are offline, the provider becomes unavailable. The palette and playback maps are excluded from recorder history.

Gradients are representative UI colors, not exact rendered light output:
wide-spaced colors are selected from the scene palette or static actions and
the second stop is darkened. Color-temperature and gradient-point actions are
supported. On/off-only scenes use a neutral approximation. Smart scenes without
usable palette data are omitted.

## Compatibility

Review candidate tested against HA Core 2026.12.0 and aiohue 4.9.2. Earlier version 0.2.2 is running on a Bridge Pro; this candidate has automated verification only.
Both standard V2 and Pro bridges are intended to work; only the Pro has been
verified on real hardware. Multiple bridges, disconnects and renames are covered
by mocked tests. The integration accesses Hue runtime objects, which are internal
HA APIs and may change in future releases.

## Tests

With the repository root on PYTHONPATH and HA dependencies installed:
python3 -m unittest discover -s tests -v

Hue Room Cards discovers the companion automatically using the versioned provider
attributes. Explicitly configured providers and manual gradients remain supported.

## Status

Local development and verification only. License selection, code review, HACS
validation and publication are pending.

## Dynamic scene playback (0.2.0)

The provider exposes playback_schema: 1 and scene_playback, mapping regular
scene entity IDs to dynamic capability, auto_dynamic preference and actual
cached active status (inactive, static, dynamic_palette or unknown), effect identifiers and saved autoplay preference.
It also exposes counts for diagnostics.

The optional recall_scene action accepts one Hue scene entity ID and a mode:
follow, static or dynamic. It checks the calling user's scene control permission,
resolves the native Hue registry entry, and sends only a recall action through
the existing authenticated connection. Static recalls the saved static colors;
it does not freeze the current animation frame or change auto_dynamic.
Smart scenes are not controlled by this action. No direct bridge writes occur
except when a user or automation explicitly invokes this action.

### Effect-based scene colors (0.2.1)

When a normal color palette is absent, the companion reads explicit Hue V2
effect parameters from the scene palette or individual light actions, including
XY chromaticity and color temperature. Effect names are not used to invent
colors; unsupported effects without color parameters retain the normal fallback.

Version 0.2.2 adds an optional effects list to each scene_playback entry.
It contains explicit effect identifiers from the saved palette and enabled actions;
no_effect and unknown values are omitted. The playback schema remains backward compatible.
