"""End-to-end tests inside a real Home Assistant instance.

Requires pytest-homeassistant-custom-component (see requirements_test.txt).
The native Hue integration is present, but its bridge setup is patched out
and replaced by an in-memory bridge, so no network access occurs.
"""
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock, patch

import pytest

pytest.importorskip("pytest_homeassistant_custom_component")

from aiohue.v2.models.feature import RecallAction  # noqa: E402
from aiohue.v2.models.scene import Scene, SceneActiveStatus, SceneStatus  # noqa: E402
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState  # noqa: E402
from homeassistant.const import EntityCategory  # noqa: E402
from homeassistant.core import Context  # noqa: E402
from homeassistant.data_entry_flow import FlowResultType  # noqa: E402
from homeassistant.exceptions import Unauthorized  # noqa: E402
from homeassistant.helpers import entity_registry as er  # noqa: E402
from homeassistant.setup import async_setup_component  # noqa: E402
from homeassistant.util import dt as dt_util  # noqa: E402
from pytest_homeassistant_custom_component.common import (  # noqa: E402
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.hue_scene_palette_companion.const import DOMAIN  # noqa: E402

SENSOR = "sensor.hue_scene_palette_companion"
SCENE = "scene.renamed_scene"


@pytest.fixture
def no_real_bridge():
    """Replace the native bridge setup; must outlive the hass fixture's teardown."""
    with patch("homeassistant.components.hue.async_setup_entry", return_value=True), patch(
        "homeassistant.components.hue.async_unload_entry", return_value=True
    ):
        yield


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(no_real_bridge, enable_custom_integrations):
    yield


def make_scene(active=SceneActiveStatus.STATIC):
    xy = lambda x, y: NS(color=NS(xy=NS(x=x, y=y)))  # noqa: E731
    return Scene(id="scene-uuid", metadata=NS(name="Example"), group=NS(rid="room"), actions=[],
                 speed=.5, auto_dynamic=False, status=SceneStatus(active=active),
                 palette=NS(color=[xy(.64, .33), xy(.15, .06)], color_temperature=[]))


class FakeScenes(list):
    """Iterable like aiohue's ScenesController, with its .scene controller."""

    def __init__(self, items, controller):
        super().__init__(items)
        self.scene = controller


def make_bridge(scene):
    controller = NS(subscribe=Mock(return_value=Mock()), get=lambda uid: scene if uid == scene.id else None,
                    update=AsyncMock())
    return NS(api_version=2, api=NS(scenes=FakeScenes([scene], controller), events=NS(connected=True)),
              async_request_call=AsyncMock())


@pytest.fixture
async def hue_entry(hass):
    entry = MockConfigEntry(domain="hue", unique_id="bridge-1",
                            data={"host": "127.0.0.1", "api_key": "test", "api_version": 2})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.LOADED
    entry.runtime_data = make_bridge(make_scene())
    er.async_get(hass).async_get_or_create("scene", "hue", "scene-uuid", config_entry=entry,
                                           suggested_object_id="renamed_scene")
    return entry


async def setup_companion(hass):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, title="Hue Scene Palette")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_user_flow_creates_one_entry(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert again["type"] is FlowResultType.ABORT
    assert again["reason"] == "single_instance_allowed"


async def test_yaml_bootstrap_still_imports(hass):
    assert await async_setup_component(hass, DOMAIN, {DOMAIN: {}})
    await hass.async_block_till_done()
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_sensor_publishes_palettes_and_playback(hass, hue_entry):
    await setup_companion(hass)
    state = hass.states.get(SENSOR)
    assert state.state == "1"
    assert state.attributes["palette_provider"] == DOMAIN
    assert state.attributes["palette_schema"] == 1
    assert set(state.attributes["palettes"]) == {SCENE}
    assert state.attributes["scene_playback"][SCENE]["active"] == "static"
    assert state.attributes["connected_bridges"] == 1
    entry = er.async_get(hass).async_get(SENSOR)
    assert entry.unique_id == DOMAIN
    assert entry.entity_category is EntityCategory.DIAGNOSTIC
    assert hue_entry.runtime_data.api.scenes.scene.subscribe.call_count == 1


async def test_existing_entity_id_and_unique_id_are_preserved(hass, hue_entry):
    registry = er.async_get(hass)
    registry.async_get_or_create("sensor", DOMAIN, DOMAIN, suggested_object_id="my_palette_provider")
    await setup_companion(hass)
    assert hass.states.get("sensor.my_palette_provider").attributes["palette_provider"] == DOMAIN
    assert hass.states.get(SENSOR) is None


async def test_scene_events_are_coalesced_into_one_refresh(hass, hue_entry):
    await setup_companion(hass)
    bridge = hue_entry.runtime_data
    notify = bridge.api.scenes.scene.subscribe.call_args.args[0]
    bridge.api.scenes[0] = make_scene(SceneActiveStatus.INACTIVE)
    with patch("custom_components.hue_scene_palette_companion.sensor.HueScenePaletteSensor.async_update",
               autospec=True, side_effect=lambda self: None) as update:
        for _ in range(5):
            notify("update", bridge.api.scenes[0])
        async_fire_time_changed(hass, dt_util.utcnow() + dt_util.dt.timedelta(seconds=1))
        await hass.async_block_till_done()
        assert update.call_count == 1
    async_fire_time_changed(hass, dt_util.utcnow() + dt_util.dt.timedelta(seconds=2))
    notify("update", bridge.api.scenes[0])
    async_fire_time_changed(hass, dt_util.utcnow() + dt_util.dt.timedelta(seconds=3))
    await hass.async_block_till_done()
    assert hass.states.get(SENSOR).attributes["scene_playback"][SCENE]["active"] == "inactive"


async def test_hue_reload_resubscribes_without_waiting_for_poll(hass, hue_entry):
    await setup_companion(hass)
    old = hue_entry.runtime_data.api.scenes.scene
    await hass.config_entries.async_reload(hue_entry.entry_id)
    hue_entry.runtime_data = make_bridge(make_scene())
    new = hue_entry.runtime_data.api.scenes.scene
    async_fire_time_changed(hass, dt_util.utcnow() + dt_util.dt.timedelta(seconds=1))
    await hass.async_block_till_done()
    old.subscribe.return_value.assert_called_once()
    new.subscribe.assert_called_once()


async def test_bridge_offline_makes_provider_unavailable(hass, hue_entry):
    hue_entry.runtime_data.api.events.connected = False
    await setup_companion(hass)
    assert hass.states.get(SENSOR).state == "unavailable"


async def test_unload_unsubscribes_and_keeps_action(hass, hue_entry):
    entry = await setup_companion(hass)
    unsubscribe = hue_entry.runtime_data.api.scenes.scene.subscribe.return_value
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    unsubscribe.assert_called_once()
    assert hass.services.has_service(DOMAIN, "recall_scene")


async def test_recall_honors_user_permissions(hass, hue_entry, hass_admin_user, hass_read_only_user):
    await setup_companion(hass)
    bridge = hue_entry.runtime_data
    data = {"entity_id": SCENE, "mode": "static"}
    with pytest.raises(Unauthorized):
        await hass.services.async_call(DOMAIN, "recall_scene", data, blocking=True,
                                       context=Context(user_id=hass_read_only_user.id))
    bridge.async_request_call.assert_not_awaited()
    await hass.services.async_call(DOMAIN, "recall_scene", data, blocking=True,
                                   context=Context(user_id=hass_admin_user.id))
    args = bridge.async_request_call.await_args.args
    assert args[1] == "scene-uuid"
    assert args[2].recall.action is RecallAction.STATIC
    assert args[2].auto_dynamic is None
