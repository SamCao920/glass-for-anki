"""Unit tests for Silica Glass for Anki."""

from __future__ import annotations

import gc
import importlib.util
import json
import pathlib
import sys
import types
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load_package_module(name: str):
    """Import package modules without triggering Anki's top-level __init__.py."""
    pkg_name = "glass_for_anki"
    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(ROOT)]
        sys.modules[pkg_name] = pkg

    full_name = f"{pkg_name}.{name}"
    if full_name in sys.modules:
        return sys.modules[full_name]

    spec = importlib.util.spec_from_file_location(full_name, ROOT / f"{name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = mod
    spec.loader.exec_module(mod)
    return mod


config_mod = _load_package_module("config")
macos_mod = _load_package_module("macos_glass")
qt_mod = _load_package_module("qt_theme")
web_mod = _load_package_module("web_hooks")


class TestGlassConfig(unittest.TestCase):
    def test_defaults_and_clamping(self) -> None:
        cfg = config_mod.GlassConfig.from_dict(
            {
                "glass_style": "invalid",
                "window_material": "bogus",
                "blur_level": 1.8,
                "accent_color": "neon",
                "card_corner_radius": 99,
                "card_inset": -5,
                "light_card_opacity": 2.0,
                "dark_card_opacity": 0.0,
            }
        )
        self.assertEqual(cfg.glass_style, "regular")
        self.assertEqual(cfg.window_material, "menu")
        self.assertAlmostEqual(cfg.blur_level, 1.0)
        self.assertEqual(cfg.accent_color, "system")
        self.assertEqual(cfg.card_corner_radius, 32)
        self.assertEqual(cfg.card_inset, 0)
        self.assertAlmostEqual(cfg.light_card_opacity, 0.95)
        self.assertAlmostEqual(cfg.dark_card_opacity, 0.0)
        self.assertEqual(cfg.accent_rgb(False), (10, 132, 255))

    def test_default_inset_and_radius(self) -> None:
        cfg = config_mod.GlassConfig.from_dict({})
        self.assertEqual(cfg.card_inset, 24)
        self.assertEqual(cfg.card_corner_radius, 18)

    def test_migrate_v1_config_upgrades_default_inset_and_preserves_custom(self) -> None:
        migrated_cfg, did_migrate = config_mod.migrate_raw_config(
            {"card_inset": 8, "card_corner_radius": 12}
        )
        self.assertTrue(did_migrate)
        self.assertEqual(migrated_cfg.config_version, 2)
        self.assertEqual(migrated_cfg.card_inset, 24)
        self.assertEqual(migrated_cfg.card_corner_radius, 18)

        custom_cfg, did_migrate_custom = config_mod.migrate_raw_config(
            {"card_inset": 14, "card_corner_radius": 10}
        )
        self.assertTrue(did_migrate_custom)
        self.assertEqual(custom_cfg.card_inset, 14)
        self.assertEqual(custom_cfg.card_corner_radius, 10)

        already_v2, did_migrate_v2 = config_mod.migrate_raw_config(
            {"config_version": 2, "card_inset": 8, "card_corner_radius": 12}
        )
        self.assertFalse(did_migrate_v2)
        self.assertEqual(already_v2.card_inset, 8)

        # Simulate Anki's addonManager.getConfig() merging config.json + old meta.json
        cfg_json = json.loads((ROOT / "config.json").read_text())
        old_meta = {"card_inset": 8, "card_corner_radius": 12}
        merged_by_anki = {**cfg_json, **old_meta}
        anki_migrated, did_anki_migrate = config_mod.migrate_raw_config(merged_by_anki)
        self.assertTrue(did_anki_migrate)
        self.assertEqual(anki_migrated.config_version, 2)
        self.assertEqual(anki_migrated.card_inset, 24)
        self.assertEqual(anki_migrated.card_corner_radius, 18)

    def test_reduce_transparency_raises_opacity(self) -> None:
        cfg = config_mod.GlassConfig(light_card_opacity=0.35, dark_card_opacity=0.30, reduce_transparency=True)
        self.assertGreaterEqual(cfg.card_opacity(False), 0.88)
        self.assertGreaterEqual(cfg.card_opacity(True), 0.88)


class TestQtStylesheet(unittest.TestCase):
    def test_disabled_returns_empty(self) -> None:
        cfg = config_mod.GlassConfig(enabled=False)
        self.assertEqual(qt_mod.build_qt_stylesheet(cfg, dark_mode=False), "")

    def test_light_and_dark_qss(self) -> None:
        cfg = config_mod.GlassConfig(enabled=True, style_dialogs=True, accent_color="indigo")
        light_qss = qt_mod.build_qt_stylesheet(cfg, dark_mode=False)
        dark_qss = qt_mod.build_qt_stylesheet(cfg, dark_mode=True)
        self.assertIn('QMainWindow[silicaGlassMain="true"]', light_qss)
        self.assertIn('QDialog[silicaGlassGlass="true"]', light_qss)
        self.assertIn('QMainWindow[silicaGlassMain="false"]', light_qss)
        self.assertNotIn(":not(", light_qss)
        if sys.platform == "darwin":
            self.assertIn(".AppleSystemUIFont", light_qss)
        self.assertIn("#5856D6", light_qss)
        self.assertIn("#5E5CE6", dark_qss)
        self.assertIn("QPushButton", dark_qss)
        self.assertIn("qlineargradient", dark_qss)
        self.assertIn("QProgressBar", dark_qss)
        self.assertIn("QToolTip", dark_qss)

    def test_qss_parses_without_qt_warnings(self) -> None:
        from PyQt6.QtCore import Qt, qInstallMessageHandler
        from PyQt6.QtWidgets import QApplication, QWidget

        app = QApplication.instance()
        if app is None:
            QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
            app = QApplication([])

        errors: list[str] = []

        def _handler(_mode, _ctx, msg: str) -> None:
            if "parse" in msg.lower():
                errors.append(msg)

        prev = qInstallMessageHandler(_handler)
        try:
            cfg = config_mod.GlassConfig()
            for dark in (False, True):
                app.setStyleSheet(qt_mod.build_qt_stylesheet(cfg, dark_mode=dark))
                w = QWidget()
                w.ensurePolished()
        finally:
            qInstallMessageHandler(prev)
            app.setStyleSheet("")

        self.assertEqual(errors, [])


class TestWebHooks(unittest.TestCase):
    def test_apply_web_content_toolbar_and_deckbrowser(self) -> None:
        class TopToolbar:
            pass

        class DeckBrowser:
            pass

        class FakeWebContent:
            def __init__(self) -> None:
                self.css: list[str] = []
                self.js: list[str] = []
                self.head = ""
                self.body = ""

        cfg = config_mod.GlassConfig()
        tb_wc = FakeWebContent()
        web_mod.apply_web_content(
            tb_wc,
            TopToolbar(),
            addon_package="glass_for_anki",
            cfg=cfg,
            dark_mode=False,
            uses_native_card=True,
            mw_state="deckBrowser",
        )
        self.assertIn("/_addons/glass_for_anki/web/glass.css", tb_wc.css)
        self.assertIn("/_addons/glass_for_anki/web/glass.js", tb_wc.js)
        self.assertIn("silica-toolbar", tb_wc.head)
        self.assertIn('"activeTabId": "decks"', tb_wc.head)

        db_wc = FakeWebContent()
        web_mod.apply_web_content(
            db_wc,
            DeckBrowser(),
            addon_package="glass_for_anki",
            cfg=cfg,
            dark_mode=True,
            uses_native_card=False,
            mw_state="deckBrowser",
        )
        self.assertIn("silica-deckbrowser", db_wc.head)
        self.assertIn("--silica-blur: 25px;", db_wc.head)
        self.assertIn("html.silica-css-card body.silica-main-view", db_wc.head)

    def test_embedded_editor_context_is_untouched(self) -> None:
        class NewEditor:
            pass

        class FakeWebContent:
            def __init__(self) -> None:
                self.css: list[str] = []
                self.js: list[str] = []
                self.head = ""
                self.body = ""

        ed_wc = FakeWebContent()
        web_mod.apply_web_content(
            ed_wc,
            NewEditor(),
            addon_package="glass_for_anki",
            cfg=config_mod.GlassConfig(),
            dark_mode=True,
            uses_native_card=True,
            mw_state="deckBrowser",
        )
        self.assertEqual(ed_wc.css, [])
        self.assertEqual(ed_wc.js, [])
        self.assertEqual(ed_wc.head, "")

    def test_live_eval_uses_webview_eval(self) -> None:
        captured: list[str] = []

        class FakeWebView:
            def eval(self, js: str) -> None:
                captured.append(js)

        web_mod.inject_live_into_webview(
            FakeWebView(),
            cfg=config_mod.GlassConfig(),
            dark_mode=True,
            uses_native_card=True,
            mw_state="overview",
            is_toolbar=True,
        )
        self.assertEqual(len(captured), 1)
        self.assertIn("silica-glass-vars", captured[0])
        self.assertIn('"decks"', captured[0])

        web_mod.inject_live_into_webview(
            FakeWebView(),
            cfg=config_mod.GlassConfig(enabled=False),
            dark_mode=True,
            uses_native_card=False,
            mw_state="deckBrowser",
            is_toolbar=True,
        )
        self.assertEqual(len(captured), 2)
        self.assertIn('"enabled": false', captured[1])
        self.assertIn("el.remove()", captured[1])

    def test_inject_sveltekit_glass(self) -> None:
        captured: list[str] = []

        class FakeWebView:
            def eval(self, js: str) -> None:
                captured.append(js)

        web_mod.inject_sveltekit_glass(
            FakeWebView(),
            addon_package="glass_for_anki",
            cfg=config_mod.GlassConfig(),
            dark_mode=True,
        )
        web_mod.inject_sveltekit_glass(
            FakeWebView(),
            addon_package="glass_for_anki",
            cfg=config_mod.GlassConfig(enabled=False),
            dark_mode=True,
        )
        self.assertEqual(len(captured), 2)
        self.assertIn("/_addons/glass_for_anki/web/sveltekit_glass.css", captured[0])
        self.assertIn("link.disabled = true", captured[1])

    def test_inject_sveltekit_glass_if_needed_for_main_sveltekit_pages(self) -> None:
        captured: list[str] = []

        class FakeWebView:
            def eval(self, js: str) -> None:
                captured.append(js)

        web_mod.inject_sveltekit_glass_if_needed(
            FakeWebView(),
            addon_package="glass_for_anki",
            cfg=config_mod.GlassConfig(),
            dark_mode=True,
        )
        self.assertEqual(len(captured), 1)
        self.assertIn('/web/glass.css', captured[0])
        self.assertIn('/_addons/glass_for_anki/web/sveltekit_glass.css', captured[0])
        self.assertIn('--canvas: transparent !important;', captured[0])


class TestMacOSBridge(unittest.TestCase):
    def test_bridge_class_lookup_on_macos(self) -> None:
        if sys.platform != "darwin":
            self.skipTest("macOS-only check")
        b = macos_mod._bridge()
        self.assertIsNotNone(b)
        assert b is not None
        self.assertGreater(b.cls(b"NSVisualEffectView"), 0)
        # Verify real NSView allocation, get_rect(b"bounds"), and hitTest: passthrough
        ve_cls = b.passthrough_class(b"NSVisualEffectView", b"SilicaAnkiVisualEffectView")
        init_rect = macos_mod._NSRect(
            macos_mod._NSPoint(0.0, 0.0), macos_mod._NSSize(320.0, 200.0)
        )
        ve = b._msg_id_rect(b._msg_id(ve_cls, b.sel(b"alloc")), b.sel(b"initWithFrame:"), init_rect)
        self.assertGreater(ve, 0)
        bounds = b.get_rect(ve, b"bounds")
        self.assertEqual(bounds.size.width, 320.0)
        self.assertEqual(bounds.size.height, 200.0)
        b._msg_void(ve, b.sel(b"release"))
        # Ensure appearance query does not raise
        _ = macos_mod.is_macos_dark_mode()


class TestSecondaryWindowLifecycle(unittest.TestCase):
    def test_dialog_and_mainwindow_close_esc_lifecycle(self) -> None:
        if sys.platform != "darwin":
            self.skipTest("macOS-only check")
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication, QDialog, QMainWindow, QTableView, QTreeView, QVBoxLayout, QWidget

        class SidebarTreeView(QTreeView):
            pass

        class Switch(QWidget):
            def _current_knob_rectangle(self):
                return self.rect()

        app = QApplication.instance()
        if app is None:
            QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True)
            app = QApplication([])

        cfg = config_mod.GlassConfig(enabled=True, style_dialogs=True, glass_style="regular")
        fake_mw = QMainWindow()
        controller = qt_mod.GlassWindowController()
        controller.install_secondary_glass_filter(app, fake_mw, lambda: cfg, lambda: True)

        try:
            # 1. Dialog (AddCards-like) show -> hide/close -> deleteLater -> gc
            dlg = QDialog()
            dlg.resize(320, 220)
            layout = QVBoxLayout(dlg)
            card = QWidget(dlg)
            sw = Switch(dlg)
            layout.addWidget(card)
            layout.addWidget(sw)
            controller.attach_secondary_window(dlg, cfg, dark_mode=True, card_widget=card)
            dlg.show()
            app.processEvents()

            self.assertEqual(len(controller._secondary_handles), 1)
            dlg.hide()
            app.processEvents()
            self.assertEqual(len(controller._secondary_handles), 0)

            # Re-show (reusable dialog), then close + deleteLater + GC
            dlg.show()
            app.processEvents()
            self.assertEqual(len(controller._secondary_handles), 1)
            dlg.close()
            dlg.deleteLater()
            del dlg
            app.processEvents()
            gc.collect()
            self.assertEqual(len(controller._secondary_handles), 0)
            self.assertEqual(len(controller._secondary_widgets), 0)

            # 2. QMainWindow (Browser-like) with SidebarTreeView + QTableView
            win = QMainWindow()
            win.resize(400, 260)
            central = QWidget(win)
            win.setCentralWidget(central)
            w_layout = QVBoxLayout(central)
            sidebar = SidebarTreeView(central)
            table = QTableView(central)
            w_layout.addWidget(sidebar)
            w_layout.addWidget(table)
            controller.attach_secondary_window(win, cfg, dark_mode=True, card_widget=table)
            win.show()
            app.processEvents()

            self.assertEqual(len(controller._secondary_handles), 1)
            wid = next(iter(controller._secondary_handles.keys()))
            controller.update_secondary_windows(cfg, dark_mode=False)
            controller._sync_secondary_card_geometry(wid)

            win.close()
            win.deleteLater()
            del win
            app.processEvents()
            gc.collect()
            self.assertEqual(len(controller._secondary_handles), 0)
            self.assertEqual(len(controller._secondary_sync_filters), 0)
        finally:
            if controller._app_filter is not None:
                app.removeEventFilter(controller._app_filter)
                controller._app_filter = None
            fake_mw.deleteLater()
            app.processEvents()


class TestManifestAndPackaging(unittest.TestCase):
    def test_manifest_and_config_json_valid(self) -> None:
        manifest = json.loads((ROOT / "manifest.json").read_text())
        cfg_json = json.loads((ROOT / "config.json").read_text())
        self.assertEqual(manifest["package"], "glass_for_anki")
        self.assertEqual(set(cfg_json.keys()), set(config_mod.DEFAULT_CONFIG.keys()))

    def test_package_ankiaddon(self) -> None:
        pkg_script = importlib.util.spec_from_file_location(
            "package_addon", ROOT / "scripts" / "package_addon.py"
        )
        assert pkg_script and pkg_script.loader
        mod = importlib.util.module_from_spec(pkg_script)
        pkg_script.loader.exec_module(mod)

        out = mod.build_ankiaddon()
        self.assertTrue(out.is_file())
        with zipfile.ZipFile(out, "r") as zf:
            names = set(zf.namelist())
            packaged_manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        self.assertIn("__init__.py", names)
        self.assertIn("manifest.json", names)
        self.assertIn("config.json", names)
        self.assertIn("web/glass.css", names)
        self.assertIn("web/glass.js", names)
        self.assertIn("web/sveltekit_glass.css", names)
        self.assertIsInstance(packaged_manifest.get("mod"), int)
        # AnkiWeb rejects archives with __pycache__ or top-level wrapper directories
        for name in names:
            self.assertNotIn("__pycache__", name)
            self.assertFalse(name.endswith(".pyc"))
            self.assertFalse(name.endswith(".DS_Store"))


if __name__ == "__main__":
    unittest.main()
