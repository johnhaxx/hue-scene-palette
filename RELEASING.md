# Releasing

## One-time setup (open publication gates)

- [x] Adopt Apache-2.0; include the full license in the repository and distribution.
- [ ] Create the public repository; replace `<REPOSITORY_URL>` in `README.md`.
- [ ] Add `documentation` and `issue_tracker` URLs and at least one GitHub handle in `codeowners` to `custom_components/hue_scene_palette_companion/manifest.json`. hassfest and HACS validation fail until these are set.
- [ ] Add brand images. Home Assistant serves `custom_components/hue_scene_palette_companion/brand/` (for example `icon.png`, `logo.png`) for custom integrations; check the current HACS and Home Assistant brand requirements.
- [ ] Add a repository description and topics (HACS default-repository requirement).
- [ ] Verify on real hardware: a standard V2 bridge, multiple bridges, bridge outage and recovery, a restricted user calling `recall_scene`, and install and uninstall through HACS.

## Each release

1. Update `version` in `manifest.json` and move the `CHANGELOG.md` entries under it.
2. Run the test commands from `README.md` (full harness and at least one specific Home Assistant release).
3. Commit, tag `vX.Y.Z` matching the manifest version, and publish a GitHub release. HACS installs the tagged source.
4. If Hue Room Cards depends on new attributes, update the companion version it documents.
