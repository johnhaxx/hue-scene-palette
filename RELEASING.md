# Releasing

## One-time setup (open publication gates)

- [x] Adopt Apache-2.0; include the full license in the repository and distribution.
- [x] Assign the repository URL and update installation instructions.
- [ ] Make the repository public after privacy review and hardware verification.
- [x] Add documentation, issue tracker and codeowner metadata.
- [x] Include original square brand images (256px and 512px).
- [x] Add screenshots showing the installed 0.2.3 integration and its palette count.
- [x] Add a repository description and topics (HACS default-repository requirement).
- [ ] Verify on real hardware: a standard V2 bridge, multiple bridges, bridge outage and recovery, a restricted user calling `recall_scene`, and install and uninstall through HACS.

- [x] Pass private-stage GitHub automated tests and validation.
- [ ] Run full HACS validation after changing repository visibility to public; the private-repository job is intentionally skipped.

## Each release

1. Update `version` in `manifest.json` and move the `CHANGELOG.md` entries under it.
2. Run the test commands from `README.md` (full harness and at least one specific Home Assistant release).
3. Commit, tag `vX.Y.Z` matching the manifest version, and publish a GitHub release. HACS installs the tagged source.
4. If Hue Room Cards depends on new attributes, update the companion version it documents.
