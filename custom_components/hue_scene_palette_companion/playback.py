"""Recall regular Hue scenes without modifying their saved preferences."""
import voluptuous as vol

from aiohue.v2.models.feature import RecallAction, RecallFeature
from aiohue.v2.models.scene import Scene, ScenePut
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, Unauthorized
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .const import DOMAIN

SERVICE_RECALL = "recall_scene"
MODES = {
    "follow": RecallAction.ACTIVE,
    "static": RecallAction.STATIC,
    "dynamic": RecallAction.DYNAMIC_PALETTE,
}
SCHEMA = vol.Schema({
    vol.Required("entity_id"): cv.entity_id,
    vol.Required("mode"): vol.In(tuple(MODES)),
})


def playback_metadata(scene):
    """Return capability and authoritative cached state for a regular scene."""
    palette = getattr(scene, "palette", None)
    dynamic = any(len(getattr(palette, key, None) or ()) > 1
                  for key in ("color", "color_temperature"))
    status = getattr(getattr(scene, "status", None), "active", None)
    active = getattr(status, "value", status)
    return {
        "dynamic": dynamic,
        "auto_dynamic": getattr(scene, "auto_dynamic", None),
        "active": active if active in ("inactive", "static", "dynamic_palette") else "unknown",
    }


async def async_recall(hass, call):
    """Resolve one scene through its registry entry and honor HA control permissions."""
    entity_id = call.data["entity_id"]
    if not entity_id.startswith("scene."):
        raise HomeAssistantError("A Hue scene entity is required")
    if call.context.user_id:
        user = await hass.auth.async_get_user(call.context.user_id)
        if user is None or not user.permissions.check_entity(entity_id, POLICY_CONTROL):
            raise Unauthorized(context=call.context, entity_id=entity_id, permission=POLICY_CONTROL)

    item = er.async_get(hass).async_get(entity_id)
    if not item or item.platform != "hue" or item.disabled_by:
        raise HomeAssistantError("The Hue scene is not available")
    entry = hass.config_entries.async_get_entry(item.config_entry_id)
    if not entry or entry.domain != "hue" or entry.state != ConfigEntryState.LOADED:
        raise HomeAssistantError("The Hue bridge is not loaded")
    bridge = getattr(entry, "runtime_data", None)
    if not bridge or bridge.api_version != 2 or not bridge.api.events.connected:
        raise HomeAssistantError("The Hue V2 bridge is not connected")
    controller = bridge.api.scenes.scene
    scene = controller.get(item.unique_id)
    if not isinstance(scene, Scene):
        raise HomeAssistantError("Only regular Hue scenes support this recall action")
    mode = call.data["mode"]
    if mode == "dynamic" and not playback_metadata(scene)["dynamic"]:
        raise HomeAssistantError("This scene does not support dynamic playback")

    await bridge.async_request_call(
        controller.update, scene.id, ScenePut(recall=RecallFeature(action=MODES[mode]))
    )


def register_services(hass):
    """Register the narrow, permission-checked scene action."""
    async def handle(call):
        await async_recall(hass, call)

    hass.services.async_register(DOMAIN, SERVICE_RECALL, handle, schema=SCHEMA)
