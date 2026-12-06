"""Synthetic scale benchmark using the actual HA palette sensor and color helpers."""
import asyncio
import gc
from time import perf_counter, process_time
import tracemalloc
from types import SimpleNamespace as NS
from unittest.mock import patch

from test_palette import entry, xy, registry_item
from aiohue.v2.models.scene import Scene, SceneActiveStatus, SceneStatus
from custom_components.hue_scene_palette_companion.sensor import HueScenePaletteSensor


async def main():
    entries = []
    mappings = {}
    for bridge in range(3):
        id = str(bridge)
        scenes = [
            Scene(id=str(i), metadata=NS(name="Example"), group=NS(rid="group"),
                  actions=[], speed=.5, auto_dynamic=True,
                  status=SceneStatus(active=SceneActiveStatus.INACTIVE),
                  palette=NS(color=[xy(.64,.33),xy(.15,.06)], color_temperature=[]))
            for i in range(200)
        ]
        entries.append(entry(id,scenes))
        mappings[id] = [registry_item(str(i),f"scene.bridge_{bridge}_{i}") for i in range(200)]
    sensor = HueScenePaletteSensor()
    sensor.hass = NS(config_entries=NS(async_entries=lambda domain: entries))
    with patch("custom_components.hue_scene_palette_companion.sensor.er.async_get",return_value=None), patch(
        "custom_components.hue_scene_palette_companion.sensor.er.async_entries_for_config_entry",
        side_effect=lambda reg,id:mappings.get(id,[]),
    ):
        for _ in range(5):
            await sensor.async_update()
        durations = []
        cpu = process_time()
        for _ in range(100):
            start=perf_counter()
            await sensor.async_update()
            durations.append((perf_counter()-start)*1000)
        cpu = process_time()-cpu
        assert sensor.native_value == 600
        assert sensor.extra_state_attributes["playback_scenes"] == 600
        durations.sort()
        gc.collect()
        tracemalloc.start()
        for _ in range(10):
            await sensor.async_update()
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print({"bridges":3,"scenes":600,"updates":100,"median_ms":round(durations[50],2),
               "p95_ms":round(durations[95],2),"mean_cpu_ms":round(cpu*10,2),
               "incremental_peak_python_kib":round(peak/1024,1)})
asyncio.run(main())
