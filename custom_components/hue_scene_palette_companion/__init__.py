"""Expose cached Hue palettes without a second bridge connection."""
from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
import voluptuous as vol

from .const import DOMAIN
from .playback import register_services

# Optional YAML bootstrap, kept for existing installations that use it.
# Regular installations use the UI config flow.
CONFIG_SCHEMA = vol.Schema({DOMAIN: vol.Any(None, {})}, extra=vol.ALLOW_EXTRA)
PLATFORMS = [Platform.SENSOR]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register the scene action and import an explicitly configured singleton.

    The action is registered here, not per config entry, so automations that
    reference it validate even while the entry is not loaded. It resolves
    scenes through the native Hue integration and does not need this entry.
    """
    register_services(hass)
    if DOMAIN in config and not hass.config_entries.async_entries(DOMAIN):
        hass.async_create_task(
            hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_IMPORT}, data={})
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the palette provider sensor."""
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload without touching native Hue entries."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
