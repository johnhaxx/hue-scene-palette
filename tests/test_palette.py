"""Tests use Home Assistant's installed color helpers and mock Hue caches."""
import asyncio
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from custom_components.hue_scene_palette_companion.colors import scene_gradient
from custom_components.hue_scene_palette_companion.sensor import HueScenePaletteSensor
from homeassistant.config_entries import ConfigEntryState


def xy(x=.5, y=.4):
    return NS(color=NS(xy=NS(x=x, y=y)))


def temp(mirek=370):
    return NS(color_temperature=NS(mirek=mirek))


def scene(*colors, actions=(), id="scene-id"):
    return NS(id=id, palette=NS(color=list(colors), color_temperature=[]),
              actions=[NS(action=action) for action in actions])


def entry(id, scenes, connected=True, version=2, loaded=True):
    return NS(entry_id=id, data={"api_version": version},
              state=ConfigEntryState.LOADED if loaded else ConfigEntryState.NOT_LOADED,
              runtime_data=NS(api_version=version, api=NS(scenes=scenes, events=NS(connected=connected))))


def registry_item(uid, entity, disabled=None, platform="hue"):
    return NS(unique_id=uid, entity_id=entity, platform=platform, disabled_by=disabled)


class ColorsTests(unittest.TestCase):
    def test_xy_colors(self):
        result = scene_gradient(scene(xy(.64,.33),xy(.15,.06)))
        self.assertEqual(len(result), 2)
        self.assertTrue(all(len(c)==7 and c.startswith("#") for c in result))
        self.assertNotEqual(*result)

    def test_single_color(self):
        result = scene_gradient(scene(xy()))
        self.assertEqual(len(result),2)
        self.assertNotEqual(*result)

    def test_color_temperature(self):
        result = scene_gradient(scene(actions=[temp()]))
        self.assertTrue(result[0].startswith("#ff"))

    def test_static_gradient_points(self):
        result = scene_gradient(scene(actions=[NS(gradient=NS(points=[xy(.64,.33),xy(.15,.06)]))]))
        self.assertIsNotNone(result)

    def test_effect_palette_color(self):
        # Representative candle-effect coordinates, not a scene-name lookup.
        resource = scene()
        resource.palette.effects_v2 = [
            NS(action=NS(effect="candle", parameters=xy(.5797991, .3921988)))
        ]
        self.assertEqual(scene_gradient(resource), ["#ff9521", "#915513"])

    def test_effect_action_color(self):
        resource = scene(actions=[
            NS(effects_v2=NS(action=NS(effect="fire", parameters=xy(.5797991, .3921988))))
        ])
        self.assertEqual(scene_gradient(resource), ["#ff9521", "#915513"])

    def test_effect_temperature_and_missing_parameters(self):
        effect = NS(action=NS(effect="candle", parameters=temp(370)))
        resource = scene()
        resource.palette.effects_v2 = [NS(action=NS(effect="unknown", parameters=None)), effect]
        self.assertEqual(scene_gradient(resource), scene_gradient(scene(actions=[temp(370)])))
        resource.palette.effects_v2 = [NS(action=NS(effect="unknown", parameters=None))]
        self.assertIsNone(scene_gradient(resource))

    def test_regular_palette_keeps_precedence(self):
        resource = scene(xy(.15, .06))
        resource.palette.effects_v2 = [NS(action=NS(effect="candle", parameters=xy(.5797991, .3921988)))]
        self.assertEqual(scene_gradient(resource), scene_gradient(scene(xy(.15, .06))))

    def test_off_effect_action_does_not_supply_color(self):
        resource = scene(actions=[
            NS(on=NS(on=False), effects_v2=NS(action=NS(effect="candle", parameters=xy(.5797991, .3921988))))
        ])
        self.assertEqual(scene_gradient(resource), ["#303038", "#17171c"])

    def test_invalid_color_and_smart_scene(self):
        self.assertIsNone(scene_gradient(scene(xy(float("nan"),0))))
        self.assertIsNone(scene_gradient(NS(id="smart-scene")))

    def test_off_only_scene(self):
        self.assertEqual(scene_gradient(scene(actions=[NS(on=NS(on=False))])),["#303038","#17171c"])


class SensorTests(unittest.IsolatedAsyncioTestCase):
    async def test_maps_uuid_to_entity_id_and_handles_unavailable_bridges(self):
        entries = [
            entry("one",[scene(xy(),id="same"),scene(xy(),id="disabled"),scene(xy(),id="orphan")]),
            entry("two",[scene(xy(.15,.06),id="same")]),
            entry("offline",[scene(xy(),id="same")],connected=False),
            entry("legacy",[],version=1),
        ]
        mappings = {
            "one":[registry_item("same","scene.renamed"),registry_item("disabled","scene.disabled","user")],
            "two":[registry_item("same","scene.second_bridge")],
            "offline":[registry_item("same","scene.offline")],
        }
        sensor = HueScenePaletteSensor()
        sensor.hass = NS(config_entries=NS(async_entries=lambda domain: entries))
        with patch("custom_components.hue_scene_palette_companion.sensor.er.async_get",return_value=None), patch(
            "custom_components.hue_scene_palette_companion.sensor.er.async_entries_for_config_entry",
            side_effect=lambda reg,id:mappings.get(id,[]),
        ):
            await sensor.async_update()
            self.assertEqual(sensor.native_value,2)
            self.assertEqual(set(sensor.extra_state_attributes["palettes"]),{"scene.renamed","scene.second_bridge"})
            self.assertEqual(sensor.extra_state_attributes["connected_bridges"],2)
            self.assertEqual(sensor.extra_state_attributes["configured_bridges"],3)
            self.assertEqual(sensor.extra_state_attributes["unsupported_bridges"],1)
            self.assertTrue(sensor.available)
            entries[0].runtime_data.api.events.connected=False
            entries[1].runtime_data.api.events.connected=False
            await sensor.async_update()
            self.assertFalse(sensor.available)
            self.assertEqual(sensor.native_value,0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
