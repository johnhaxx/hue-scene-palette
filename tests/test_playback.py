"""Playback mapping, authorization and recall tests using installed aiohue models."""
from types import SimpleNamespace as NS
import unittest
from unittest.mock import AsyncMock, Mock, patch

from aiohue.v2.models.feature import RecallAction
from aiohue.v2.models.scene import Scene, SceneActiveStatus, SceneStatus
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, Unauthorized

from custom_components.hue_scene_palette_companion.playback import (
    async_recall, playback_metadata, scene_effects, SCHEMA,
)
from custom_components.hue_scene_palette_companion.sensor import HueScenePaletteSensor


def make_scene(status=SceneActiveStatus.DYNAMIC_PALETTE, dynamic=True):
    return Scene(id="test-uuid", metadata=NS(name="Example"), group=NS(rid="group"),
                 actions=[], speed=.5, auto_dynamic=True, status=SceneStatus(active=status),
                 palette=NS(color=[1, 2] if dynamic else [1], color_temperature=[]))


class PlaybackTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.scene = make_scene()
        self.controller = NS(get=lambda uid: self.scene if uid == "test-uuid" else None,
                             update=AsyncMock())
        self.bridge = NS(api_version=2, api=NS(events=NS(connected=True),
                         scenes=NS(scene=self.controller)), async_request_call=AsyncMock())
        self.entry = NS(domain="hue", state=ConfigEntryState.LOADED, runtime_data=self.bridge)
        self.registry = NS(async_get=lambda id: NS(platform="hue", disabled_by=None,
                           config_entry_id="entry", unique_id="test-uuid"))
        self.check = Mock(return_value=True)
        self.hass = NS(auth=NS(async_get_user=AsyncMock(return_value=NS(permissions=NS(check_entity=self.check)))),
                       config_entries=NS(async_get_entry=lambda id: self.entry))
        self.call = NS(data={"entity_id":"scene.example","mode":"static"},context=NS(user_id="test-user"))

    def test_metadata(self):
        self.assertEqual(playback_metadata(self.scene),
                         {"active":"dynamic_palette","dynamic":True,"auto_dynamic":True,"effects":[]})
        self.assertFalse(playback_metadata(make_scene(dynamic=False))["dynamic"])
        self.assertEqual(playback_metadata(make_scene(SceneActiveStatus.UNKNOWN))["active"],"unknown")

    def test_effects_from_palette_and_enabled_actions(self):
        from aiohue.v2.models.feature import EffectStatus
        scene = make_scene(dynamic=False)
        scene.palette.effects = [NS(effect=EffectStatus.CANDLE)]
        scene.palette.effects_v2 = [NS(action=NS(effect=EffectStatus.CANDLE))]
        scene.actions = [
            NS(action=NS(effects_v2=NS(action=NS(effect=EffectStatus.SPARKLE)))),
            NS(action=NS(on=NS(on=False), effects=NS(effect=EffectStatus.FIRE))),
            NS(action=NS(effects=NS(effect=EffectStatus.NO_EFFECT))),
        ]
        self.assertEqual(scene_effects(scene), ["candle", "sparkle"])
        self.assertFalse(playback_metadata(scene)["dynamic"])

    async def test_static_and_dynamic_recall_only(self):
        with patch("custom_components.hue_scene_palette_companion.playback.er.async_get",return_value=self.registry):
            for mode,expected in [("static",RecallAction.STATIC),("dynamic",RecallAction.DYNAMIC_PALETTE),("follow",RecallAction.ACTIVE)]:
                self.call.data["mode"]=mode
                await async_recall(self.hass,self.call)
                args=self.bridge.async_request_call.await_args.args
                self.assertEqual(args[:2],(self.controller.update,"test-uuid"))
                self.assertEqual(args[2].recall.action,expected)
                self.assertIsNone(args[2].auto_dynamic)
                self.assertIsNone(args[2].speed)
            self.check.assert_called_with("scene.example","control")

    async def test_denied_user_never_calls_bridge(self):
        self.check.return_value=False
        with patch("custom_components.hue_scene_palette_companion.playback.er.async_get",return_value=self.registry):
            with self.assertRaises(Unauthorized):
                await async_recall(self.hass,self.call)
        self.bridge.async_request_call.assert_not_awaited()

    async def test_offline_and_non_dynamic_rejected(self):
        with patch("custom_components.hue_scene_palette_companion.playback.er.async_get",return_value=self.registry):
            self.bridge.api.events.connected=False
            with self.assertRaises(HomeAssistantError):
                await async_recall(self.hass,self.call)
            self.bridge.api.events.connected=True
            self.scene=make_scene(dynamic=False)
            self.call.data["mode"]="dynamic"
            with self.assertRaises(HomeAssistantError):
                await async_recall(self.hass,self.call)
        self.bridge.async_request_call.assert_not_awaited()

    async def test_missing_native_controller_fails_closed(self):
        self.bridge.api.scenes = None
        with patch("custom_components.hue_scene_palette_companion.playback.er.async_get",return_value=self.registry):
            with self.assertRaises(HomeAssistantError):
                await async_recall(self.hass,self.call)
        self.bridge.async_request_call.assert_not_awaited()

    async def test_non_hue_or_non_scene_rejected(self):
        with patch("custom_components.hue_scene_palette_companion.playback.er.async_get",return_value=NS(async_get=lambda id:NS(platform="other"))):
            with self.assertRaises(HomeAssistantError):
                await async_recall(self.hass,self.call)
        self.call.data["entity_id"]="light.example"
        with self.assertRaises(HomeAssistantError):
            await async_recall(self.hass,self.call)
        self.bridge.async_request_call.assert_not_awaited()

    def test_subscription_replaced_and_unsubscribed(self):
        sensor=HueScenePaletteSensor()
        sensor._watching=True
        sensor._subscriptions={}
        unsub=Mock()
        controller=NS(subscribe=Mock(return_value=unsub))
        sensor._sync_subscriptions({"one":controller})
        sensor._sync_subscriptions({"one":controller})
        controller.subscribe.assert_called_once()
        sensor._sync_subscriptions({})
        unsub.assert_called_once()
        self.assertFalse(sensor._subscriptions)
