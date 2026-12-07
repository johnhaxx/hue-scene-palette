"""Read-only sensor backed by the native Hue integration's scene cache."""
from datetime import timedelta
import logging

from aiohue.v2.models.scene import Scene
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntryState
from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_call_later

from .colors import scene_gradient
from .const import DOMAIN, PALETTE_SCHEMA
from .playback import playback_metadata

_LOGGER = logging.getLogger(__name__)
# Fallback only: scene events and Hue config entry changes trigger refreshes.
SCAN_INTERVAL = timedelta(seconds=30)
REFRESH_DELAY = 0.25


async def async_setup_entry(hass, entry, async_add_entities):
    """Add the single installation-wide palette provider."""
    async_add_entities([HueScenePaletteSensor()])


class HueScenePaletteSensor(SensorEntity):
    """Expose a map of HA scene IDs to representative two-stop gradients."""

    _attr_has_entity_name = True
    _attr_translation_key = "palette_provider"
    # Unchanged since 0.1: existing registry entries and entity IDs are kept.
    _attr_unique_id = DOMAIN
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = True
    _attr_available = False
    _unrecorded_attributes = frozenset({"palettes", "scene_playback"})

    def __init__(self):
        super().__init__()
        self._watching = False
        self._subscriptions = {}
        self._cancel_refresh = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._watching = True
        # Resubscribe promptly when a Hue bridge entry is reloaded or reconnects,
        # rather than waiting for the next poll.
        self.async_on_remove(async_dispatcher_connect(
            self.hass, SIGNAL_CONFIG_ENTRY_CHANGED, self._config_entry_changed
        ))
        # The entity platform writes the state once this returns.
        await self.async_update()

    async def async_will_remove_from_hass(self):
        self._watching = False
        if self._cancel_refresh:
            self._cancel_refresh()
            self._cancel_refresh = None
        for _, unsubscribe in self._subscriptions.values():
            unsubscribe()
        self._subscriptions.clear()
        await super().async_will_remove_from_hass()

    @callback
    def _config_entry_changed(self, _change, entry):
        if entry.domain == "hue":
            self._scene_event()

    @callback
    def _scene_event(self, *_args):
        # Coalesce bursts of scene events before reading the cache again.
        if not self._watching or self._cancel_refresh:
            return
        self._cancel_refresh = async_call_later(self.hass, REFRESH_DELAY, self._refresh_after_event)

    @callback
    def _refresh_after_event(self, _now):
        self._cancel_refresh = None
        if self._watching:
            self.async_schedule_update_ha_state(force_refresh=True)

    def _sync_subscriptions(self, controllers):
        if not self._watching:
            return
        for key, (controller, unsubscribe) in list(self._subscriptions.items()):
            if controllers.get(key) is not controller:
                unsubscribe()
                del self._subscriptions[key]
        for key, controller in controllers.items():
            if key not in self._subscriptions:
                self._subscriptions[key] = (controller, controller.subscribe(self._scene_event))

    async def async_update(self):
        """Read the existing in-memory cache; never call the bridge directly."""
        registry = er.async_get(self.hass)
        palettes = {}
        playback = {}
        controllers = {}
        connected = configured = unsupported = 0
        for entry in self.hass.config_entries.async_entries("hue"):
            if entry.data.get("api_version") == 1:
                unsupported += 1
                continue
            configured += 1
            if entry.state != ConfigEntryState.LOADED:
                continue
            bridge = getattr(entry, "runtime_data", None)
            if getattr(bridge, "api_version", None) != 2:
                continue
            api = getattr(bridge, "api", None)
            scenes = getattr(api, "scenes", None)
            if scenes is None:
                continue
            if self._watching:
                controller = getattr(scenes, "scene", None)
                if controller is not None and callable(getattr(controller, "subscribe", None)):
                    controllers[entry.entry_id] = controller
            if not getattr(getattr(api, "events", None), "connected", False):
                continue
            connected += 1
            ids = {
                item.unique_id: item.entity_id
                for item in er.async_entries_for_config_entry(registry, entry.entry_id)
                if item.platform == "hue" and item.entity_id.startswith("scene.")
                and not item.disabled_by
            }
            for scene in scenes:
                entity_id = ids.get(scene.id)
                if not entity_id:
                    continue
                if isinstance(scene, Scene):
                    try:
                        playback[entity_id] = playback_metadata(scene)
                    except (TypeError, ValueError, AttributeError):
                        _LOGGER.debug("Skipping malformed Hue scene playback metadata")
                try:
                    gradient = scene_gradient(scene)
                except (TypeError, ValueError, AttributeError, ArithmeticError):
                    _LOGGER.debug("Skipping malformed Hue scene palette")
                    continue
                if gradient is not None:
                    palettes[entity_id] = gradient

        self._sync_subscriptions(controllers)
        self._attr_available = connected > 0
        self._attr_native_value = len(palettes)
        self._attr_extra_state_attributes = {
            "palette_provider": DOMAIN,
            "palette_schema": PALETTE_SCHEMA,
            "palettes": palettes,
            "playback_schema": 1,
            "scene_playback": playback,
            "dynamic_scenes": sum(item["dynamic"] for item in playback.values()),
            "playing_scenes": sum(item["active"] == "dynamic_palette" for item in playback.values()),
            "playback_scenes": len(playback),
            "connected_bridges": connected,
            "configured_bridges": configured,
            "unsupported_bridges": unsupported,
        }
