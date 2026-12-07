"""Configuration model and palette helpers for Silica Glass for Anki."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

CURRENT_CONFIG_VERSION = 2

DEFAULT_CONFIG: dict[str, Any] = {
    "config_version": CURRENT_CONFIG_VERSION,
    "enabled": True,
    "glass_style": "regular",          # "regular", "clear", or "frosted"
    "window_material": "menu",         # "menu", "sidebar", "popover", "hud", "under_window"
    "blur_level": 0.65,                # Glass & backdrop blur intensity (0.0 - 1.0)
    "unified_titlebar": True,          # Merge macOS titlebar with top toolbar
    "floating_pills": True,            # Silica-style pill tabs & floating bottom capsule
    "style_dialogs": True,             # Apply glass QSS & vibrancy to Browser, Add, Dialogs
    "stay_active": True,               # Keep behind-window vibrancy frosted when unfocused
    "card_corner_radius": 18,          # Concentric card radius in px (0 - 32)
    "card_inset": 24,                  # Gap around the floating workspace card in px (0 - 40)
    "light_card_opacity": 0.14,        # Card tint opacity in light mode (0.0 - 0.95)
    "dark_card_opacity": 0.0,          # Card tint opacity in dark mode (0.0 - 0.95)
    "accent_color": "system",          # "system", "blue", "indigo", "teal", "graphite"
    "reduce_transparency": False,      # Higher contrast fallback when desired
}

ACCENT_PALETTES: dict[str, tuple[str, str]] = {
    # (light_hex, dark_hex)
    "system": ("#0A84FF", "#3B99FC"),
    "blue": ("#007AFF", "#0A84FF"),
    "indigo": ("#5856D6", "#5E5CE6"),
    "teal": ("#0D9488", "#2DD4BF"),
    "graphite": ("#636366", "#8E8E93"),
}


@dataclass
class GlassConfig:
    config_version: int = CURRENT_CONFIG_VERSION
    enabled: bool = True
    glass_style: str = "regular"
    window_material: str = "menu"
    blur_level: float = 0.65
    unified_titlebar: bool = True
    floating_pills: bool = True
    style_dialogs: bool = True
    stay_active: bool = True
    card_corner_radius: int = 18
    card_inset: int = 24
    light_card_opacity: float = 0.14
    dark_card_opacity: float = 0.0
    accent_color: str = "system"
    reduce_transparency: bool = False

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> "GlassConfig":
        merged = dict(DEFAULT_CONFIG)
        if isinstance(raw, dict):
            for key, val in raw.items():
                if key in merged:
                    merged[key] = val

        glass_style = str(merged["glass_style"])
        if glass_style not in {"regular", "clear", "frosted"}:
            glass_style = "regular"

        window_material = str(merged["window_material"])
        if window_material not in {"sidebar", "menu", "popover", "hud", "under_window"}:
            window_material = "menu"

        accent_color = str(merged["accent_color"])
        if accent_color not in ACCENT_PALETTES:
            accent_color = "system"

        return cls(
            config_version=int(merged.get("config_version", CURRENT_CONFIG_VERSION)),
            enabled=bool(merged["enabled"]),
            glass_style=glass_style,
            window_material=window_material,
            blur_level=max(0.0, min(1.0, float(merged["blur_level"]))),
            unified_titlebar=bool(merged["unified_titlebar"]),
            floating_pills=bool(merged["floating_pills"]),
            style_dialogs=bool(merged["style_dialogs"]),
            stay_active=bool(merged["stay_active"]),
            card_corner_radius=max(0, min(32, int(merged["card_corner_radius"]))),
            card_inset=max(0, min(40, int(merged["card_inset"]))),
            light_card_opacity=max(0.0, min(0.95, float(merged["light_card_opacity"]))),
            dark_card_opacity=max(0.0, min(0.95, float(merged["dark_card_opacity"]))),
            accent_color=accent_color,
            reduce_transparency=bool(merged["reduce_transparency"]),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def card_opacity(self, dark_mode: bool) -> float:
        if self.reduce_transparency:
            return 0.90 if not dark_mode else 0.88
        return self.dark_card_opacity if dark_mode else self.light_card_opacity

    def accent_hex(self, dark_mode: bool) -> str:
        light_hex, dark_hex = ACCENT_PALETTES.get(self.accent_color, ACCENT_PALETTES["system"])
        return dark_hex if dark_mode else light_hex

    def accent_rgb(self, dark_mode: bool) -> tuple[int, int, int]:
        hex_str = self.accent_hex(dark_mode).lstrip("#")
        return int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16)


def migrate_raw_config(raw: dict[str, Any] | None) -> tuple[GlassConfig, bool]:
    """Migrate older saved user configs so v1 defaults pick up improved spacing."""
    if not isinstance(raw, dict):
        return GlassConfig.from_dict(None), False

    data = dict(raw)
    version = int(data.get("config_version", 1))
    migrated = False
    if version < CURRENT_CONFIG_VERSION:
        if data.get("card_inset") in (8, 18):
            data["card_inset"] = DEFAULT_CONFIG["card_inset"]
        if data.get("card_corner_radius") in (12, 16):
            data["card_corner_radius"] = DEFAULT_CONFIG["card_corner_radius"]
        data["config_version"] = CURRENT_CONFIG_VERSION
        migrated = True

    return GlassConfig.from_dict(data), migrated
