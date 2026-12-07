"""Contract tests: fail loudly when HA or aiohue change the internals this
integration reads, instead of the integration silently publishing nothing.

These use the real classes from the installed homeassistant and aiohue
packages. Run them against every Home Assistant release you support.
"""
import inspect
from types import SimpleNamespace as NS

from aiohue.v2 import HueBridgeV2
from aiohue.v2.models.feature import RecallAction, RecallFeature
from aiohue.v2.models.scene import Scene, ScenePut
from homeassistant.components.hue.bridge import HueBridge
from homeassistant.components.hue.scene import HueSceneEntity
from homeassistant.components.hue.v2.entity import HueBaseEntity
from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED

from custom_components.hue_scene_palette_companion.playback import playback_metadata


def test_hue_bridge_is_config_entry_runtime_data_with_api():
    init = inspect.getsource(HueBridge.__init__)
    assert "runtime_data = self" in init
    assert "self.api" in init
    assert isinstance(inspect.getattr_static(HueBridge, "api_version"), property)
    assert inspect.iscoroutinefunction(HueBridge.async_request_call)


def test_hue_entities_use_resource_ids_as_unique_ids():
    # Registry unique IDs are how the companion maps bridge scenes to entity IDs.
    assert "self._attr_unique_id = resource.id" in inspect.getsource(HueBaseEntity.__init__)


def test_aiohue_scene_controller_surface():
    bridge = HueBridgeV2("127.0.0.1", "test-key")  # no I/O until initialize()
    for name in ("get", "update", "subscribe"):
        assert callable(getattr(bridge.scenes.scene, name)), name
    assert isinstance(inspect.getattr_static(type(bridge.events), "connected"), property)
    assert iter(bridge.scenes) is not None


def test_aiohue_scene_models():
    for field in ("id", "palette", "actions", "status", "auto_dynamic"):
        assert field in Scene.__dataclass_fields__, field
    assert "recall" in ScenePut.__dataclass_fields__
    assert {RecallAction.ACTIVE.value, RecallAction.STATIC.value, RecallAction.DYNAMIC_PALETTE.value} == {
        "active", "static", "dynamic_palette",
    }
    assert RecallFeature(action=RecallAction.STATIC).action is RecallAction.STATIC


def test_dynamic_capability_matches_home_assistant():
    # The cards fall back to HA's is_dynamic attribute without the companion;
    # both must agree so play controls do not change when it is installed.
    for colors, temperatures in [(0, 0), (1, 0), (2, 0), (0, 1), (0, 2), (1, 1)]:
        scene = NS(palette=NS(color=[object()] * colors, color_temperature=[object()] * temperatures),
                   actions=[], status=None, auto_dynamic=None)
        assert playback_metadata(scene)["dynamic"] == HueSceneEntity.is_dynamic.fget(NS(resource=scene)), (colors, temperatures)


def test_config_entry_change_signal_exists():
    assert SIGNAL_CONFIG_ENTRY_CHANGED is not None
