"""Live settings dialog for Silica Glass for Anki."""

from __future__ import annotations

from typing import Callable

from aqt.qt import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    Qt,
    QVBoxLayout,
    QWidget,
)

from .config import ACCENT_PALETTES, DEFAULT_CONFIG, GlassConfig
from .macos_glass import MACOS_MATERIALS, has_native_liquid_glass


class GlassSettingsDialog(QDialog):
    """Preferences window modeled after Silica's clean glass settings."""

    def __init__(
        self,
        parent: QWidget | None,
        config: GlassConfig,
        on_apply: Callable[[GlassConfig], None],
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Liquid Glass Settings")
        self.setMinimumWidth(440)
        self._initial = GlassConfig.from_dict(config.to_dict())
        self._on_apply = on_apply

        root = QVBoxLayout(self)
        root.setSpacing(12)

        # Appearance group
        appearance_box = QGroupBox("Glass & Window")
        form = QFormLayout(appearance_box)
        form.setSpacing(8)

        self.enabled_cb = QCheckBox("Enable Silica Liquid Glass")
        self.enabled_cb.setChecked(config.enabled)
        form.addRow(self.enabled_cb)

        self.glass_style_combo = QComboBox()
        self.glass_style_combo.addItem("Regular Liquid Glass", "regular")
        self.glass_style_combo.addItem("Clear Liquid Glass", "clear")
        self.glass_style_combo.addItem("Classic Frosted Blur", "frosted")
        self._select_data(self.glass_style_combo, config.glass_style)
        native_note = "macOS 26+ native Liquid Glass active" if has_native_liquid_glass() else "Using frosted CSS fallback"
        glass_row = QHBoxLayout()
        glass_row.addWidget(self.glass_style_combo)
        hint = QLabel(native_note)
        hint.setStyleSheet("opacity: 0.65; font-size: 11px;")
        glass_row.addWidget(hint)
        form.addRow("Card Surface:", glass_row)

        self.material_combo = QComboBox()
        for key in ("sidebar", "menu", "popover", "hud", "under_window"):
            if key in MACOS_MATERIALS:
                self.material_combo.addItem(key.replace("_", " ").title(), key)
        self._select_data(self.material_combo, config.window_material)
        form.addRow("Window Material:", self.material_combo)

        self.accent_combo = QComboBox()
        for key in ACCENT_PALETTES:
            self.accent_combo.addItem(key.title(), key)
        self._select_data(self.accent_combo, config.accent_color)
        form.addRow("Accent Color:", self.accent_combo)

        self.unified_cb = QCheckBox("Merge macOS titlebar into top toolbar")
        self.unified_cb.setChecked(config.unified_titlebar)
        form.addRow(self.unified_cb)

        self.pills_cb = QCheckBox("Floating pill toolbar & capsule dock")
        self.pills_cb.setChecked(config.floating_pills)
        form.addRow(self.pills_cb)

        self.dialogs_cb = QCheckBox("Style Browser, Add Cards, and dialogs")
        self.dialogs_cb.setChecked(config.style_dialogs)
        form.addRow(self.dialogs_cb)

        self.active_cb = QCheckBox("Keep backdrop frosted when window is inactive")
        self.active_cb.setChecked(config.stay_active)
        form.addRow(self.active_cb)

        self.reduce_transparency_cb = QCheckBox("Increase card opacity for higher contrast")
        self.reduce_transparency_cb.setChecked(config.reduce_transparency)
        form.addRow(self.reduce_transparency_cb)

        root.addWidget(appearance_box)

        # Geometry & Opacity group
        metrics_box = QGroupBox("Geometry & Opacity")
        metrics_form = QFormLayout(metrics_box)
        metrics_form.setSpacing(8)

        self.radius_spin = QSpinBox()
        self.radius_spin.setRange(0, 32)
        self.radius_spin.setSuffix(" px")
        self.radius_spin.setValue(config.card_corner_radius)
        metrics_form.addRow("Card Corner Radius:", self.radius_spin)

        self.inset_spin = QSpinBox()
        self.inset_spin.setRange(0, 40)
        self.inset_spin.setSuffix(" px")
        self.inset_spin.setValue(config.card_inset)
        metrics_form.addRow("Card Inset:", self.inset_spin)

        self.blur_slider, self.blur_label, blur_row = self._make_percent_row(config.blur_level)
        metrics_form.addRow("Glass Blur Level:", blur_row)

        self.light_opacity_slider, self.light_opacity_label, light_row = self._make_percent_row(
            config.light_card_opacity, max_pct=95
        )
        metrics_form.addRow("Light Card Opacity:", light_row)

        self.dark_opacity_slider, self.dark_opacity_label, dark_row = self._make_percent_row(
            config.dark_card_opacity, max_pct=95
        )
        metrics_form.addRow("Dark Card Opacity:", dark_row)

        root.addWidget(metrics_box)

        # Footer buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        reset_btn = QPushButton("Reset Defaults")
        buttons.addButton(reset_btn, QDialogButtonBox.ButtonRole.ResetRole)
        reset_btn.clicked.connect(self._reset_defaults)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        # Wire live preview on any control change
        for cb in (
            self.enabled_cb,
            self.unified_cb,
            self.pills_cb,
            self.dialogs_cb,
            self.active_cb,
            self.reduce_transparency_cb,
        ):
            cb.toggled.connect(self._emit_live)
        for combo in (self.glass_style_combo, self.material_combo, self.accent_combo):
            combo.currentIndexChanged.connect(self._emit_live)
        for spin in (self.radius_spin, self.inset_spin):
            spin.valueChanged.connect(self._emit_live)
        self.blur_slider.valueChanged.connect(self._emit_live)
        self.light_opacity_slider.valueChanged.connect(self._emit_live)
        self.dark_opacity_slider.valueChanged.connect(self._emit_live)

    @staticmethod
    def _select_data(combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _make_percent_row(self, value: float, *, max_pct: int = 100) -> tuple[QSlider, QLabel, QHBoxLayout]:
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, max_pct)
        slider.setValue(int(round(value * 100)))
        label = QLabel(f"{slider.value()}%")
        label.setFixedWidth(36)
        slider.valueChanged.connect(lambda v, lbl=label: lbl.setText(f"{v}%"))
        row = QHBoxLayout()
        row.addWidget(slider)
        row.addWidget(label)
        return slider, label, row

    def current_config(self) -> GlassConfig:
        return GlassConfig(
            enabled=self.enabled_cb.isChecked(),
            glass_style=str(self.glass_style_combo.currentData()),
            window_material=str(self.material_combo.currentData()),
            blur_level=self.blur_slider.value() / 100.0,
            unified_titlebar=self.unified_cb.isChecked(),
            floating_pills=self.pills_cb.isChecked(),
            style_dialogs=self.dialogs_cb.isChecked(),
            stay_active=self.active_cb.isChecked(),
            card_corner_radius=int(self.radius_spin.value()),
            card_inset=int(self.inset_spin.value()),
            light_card_opacity=self.light_opacity_slider.value() / 100.0,
            dark_card_opacity=self.dark_opacity_slider.value() / 100.0,
            accent_color=str(self.accent_combo.currentData()),
            reduce_transparency=self.reduce_transparency_cb.isChecked(),
        )

    def _emit_live(self) -> None:
        self._on_apply(self.current_config())

    def _reset_defaults(self) -> None:
        defaults = GlassConfig.from_dict(DEFAULT_CONFIG)
        self.enabled_cb.setChecked(defaults.enabled)
        self._select_data(self.glass_style_combo, defaults.glass_style)
        self._select_data(self.material_combo, defaults.window_material)
        self._select_data(self.accent_combo, defaults.accent_color)
        self.unified_cb.setChecked(defaults.unified_titlebar)
        self.pills_cb.setChecked(defaults.floating_pills)
        self.dialogs_cb.setChecked(defaults.style_dialogs)
        self.active_cb.setChecked(defaults.stay_active)
        self.reduce_transparency_cb.setChecked(defaults.reduce_transparency)
        self.radius_spin.setValue(defaults.card_corner_radius)
        self.inset_spin.setValue(defaults.card_inset)
        self.blur_slider.setValue(int(round(defaults.blur_level * 100)))
        self.light_opacity_slider.setValue(int(round(defaults.light_card_opacity * 100)))
        self.dark_opacity_slider.setValue(int(round(defaults.dark_card_opacity * 100)))
        self._on_apply(defaults)

    def reject(self) -> None:
        self._on_apply(self._initial)
        super().reject()
