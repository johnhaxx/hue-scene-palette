"""UI setup for a single installation-wide palette provider."""
from homeassistant import config_entries
import voluptuous as vol

from .const import DOMAIN


class PaletteConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure the companion; no credentials needed."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Hue Scene Palette", data={})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    async def async_step_import(self, user_input):
        return await self.async_step_user({})
