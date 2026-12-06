"""Read-only sensor backed by the native Hue integration's scene cache."""
from datetime import timedelta
import logging

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from .colors import scene_gradient
from .const import DOMAIN, PALETTE_SCHEMA

_LOGGER = logging.getLogger(__name__)
SCAN_INTERVAL = timedelta(seconds=30)


async def async_setup_entry(hass, entry, async_add_entities):
    """Add the single installation-wide palette provider."""
    async_add_entities([HueScenePaletteSensor()], update_before_add=True)


class HueScenePaletteSensor(SensorEntity):
    """Expose a map of HA scene IDs to representative two-stop gradients."""

    _attr_name = "Hue Scene Palette Companion"
    _attr_unique_id = DOMAIN
    _attr_icon = "mdi:palette"
    _attr_should_poll = True
    _attr_available = False
    _unrecorded_attributes = frozenset({"palettes"})

    async def async_update(self):
        """Read the existing in-memory cache; never call the bridge directly."""
        registry = er.async_get(self.hass)
        palettes = {}
        connected = configured = unsupported = 0
        for entry in self.hass.config_entries.async_entries("hue"):
            if entry.data.get("api_version") == 1:
                unsupported += 1
                continue
            configured += 1
            if entry.state != ConfigEntryState.LOADED:
                continue
            bridge = getattr(entry, "runtime_data", None)
            if bridge is None or bridge.api_version != 2:
                continue
            api = bridge.api
            if not api.events.connected:
                continue
            connected += 1
            ids = {
                item.unique_id: item.entity_id
                for item in er.async_entries_for_config_entry(registry, entry.entry_id)
                if item.platform == "hue" and item.entity_id.startswith("scene.")
                and not item.disabled_by
            }
            for scene in api.scenes:
                entity_id = ids.get(scene.id)
                if not entity_id:
                    continue
                try:
                    gradient = scene_gradient(scene)
                except (TypeError, ValueError, AttributeError, ArithmeticError):
                    _LOGGER.debug("Skipping malformed Hue scene palette")
                    continue
                if gradient is not None:
                    palettes[entity_id] = gradient

        self._attr_available = connected > 0
        self._attr_native_value = len(palettes)
        self._attr_extra_state_attributes = {
            "palette_provider": DOMAIN,
            "palette_schema": PALETTE_SCHEMA,
            "palettes": palettes,
            "connected_bridges": connected,
            "configured_bridges": configured,
            "unsupported_bridges": unsupported,
        }
