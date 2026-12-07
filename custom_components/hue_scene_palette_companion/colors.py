"""Convert Hue scene resources into representative, validated gradients."""
from math import isfinite
from homeassistant.util.color import color_xy_to_RGB, color_temperature_to_rgb


def _rgb(item):
    """Convert a supported color feature; reject invalid coordinates."""
    xy = getattr(getattr(item, "color", None), "xy", None)
    if xy is not None:
        x, y = xy.x, xy.y
        if isfinite(x) and isfinite(y) and 0 <= x <= 1 and 0 < y <= 1 and x + y <= 1.0001:
            return tuple(color_xy_to_RGB(x, y))
    mirek = getattr(getattr(item, "color_temperature", None), "mirek", None)
    if mirek is not None and isfinite(mirek) and 100 <= mirek <= 1000:
        return tuple(color_temperature_to_rgb(1_000_000 / mirek))
    return None


def _effect_rgb(effect):
    """Read explicitly provided color parameters, not the effect's name."""
    action = getattr(effect, "action", None)
    if action is None:
        return None
    return _rgb(getattr(action, "parameters", None))


def _hex(rgb, scale=1):
    return "#" + "".join(f"{max(0, min(255, round(c * scale))):02x}" for c in rgb)


def scene_gradient(scene):
    """Return a two-stop display gradient, or None without usable scene data."""
    palette = getattr(scene, "palette", None)
    actions = [
        item.action for item in (getattr(scene, "actions", None) or ())
        if getattr(item.action, "on", None) is None or item.action.on.on
    ]
    colors = []
    if palette is not None:
        colors = [_rgb(item) for item in (getattr(palette, "color", None) or ())]
        colors = [color for color in colors if color is not None]
    if not colors and palette is not None:
        colors = [
            color for item in (getattr(palette, "effects_v2", None) or ())
            if (color := _effect_rgb(item)) is not None
        ]
    if not colors:
        for action in actions:
            gradient = getattr(action, "gradient", None)
            for point in getattr(gradient, "points", None) or ():
                if (color := _rgb(point)) is not None:
                    colors.append(color)
            if (color := _effect_rgb(getattr(action, "effects_v2", None))) is not None:
                colors.append(color)
            elif (color := _rgb(action)) is not None:
                colors.append(color)
    if not colors and palette is not None:
        colors = [
            color for item in (getattr(palette, "color_temperature", None) or ())
            if (color := _rgb(item)) is not None
        ]
    colors = list(dict.fromkeys(colors))
    if not colors:
        # Do not invent a palette for smart scenes or unsupported effects.
        if getattr(scene, "actions", None) and not actions:
            return ["#303038", "#17171c"]
        if actions and any(getattr(a, "on", None) or getattr(a, "dimming", None) for a in actions):
            # On/off-only and brightness-only lights have no chromaticity.
            return ["#b9b9b9", "#686868"]
        return None
    if len(colors) == 1:
        return [_hex(colors[0]), _hex(colors[0], .57)]
    first, second = max(
        ((a, b) for i, a in enumerate(colors) for b in colors[i + 1:]),
        key=lambda pair: sum((a - b) ** 2 for a, b in zip(*pair, strict=True)),
    )
    return [_hex(first), _hex(second, .84)]
