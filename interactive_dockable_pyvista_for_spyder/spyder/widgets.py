# -*- coding: utf-8 -*-
# Copyright © 2026, Lubomir Jagos — MIT License

import numpy as np
import pyvista as pv
from pyvistaqt import QtInteractor

from qtpy.QtWidgets import QVBoxLayout
from spyder.api.config.decorators import on_conf_change
from spyder.api.translations import get_translation
from spyder.api.widgets.main_widget import PluginMainWidget

_ = get_translation("interactive_dockable_pyvista_for_spyder.spyder")


class InteractivedockablepyvistaforSpyderOptionsMenuSections:
    ExampleSection = "example_section"


class InteractivedockablepyvistaforSpyderWidget(PluginMainWidget):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # QtInteractor embeds a VTK render window directly as a Qt widget —
        # much more reliable than BackgroundPlotter.app_window inside a layout.
        self.plotter = QtInteractor(self)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plotter)
        self.setLayout(layout)

    # --- PluginMainWidget API ------------------------------------------------

    def get_title(self):
        return _("PyVISTA")

    def get_focus_widget(self):
        return self.plotter

    def setup(self):
        example_action = self.create_action(
            name="example_action",
            text="Clear pane",
            tip="Clear the PyVista pane",
            icon=self.create_icon("spyder"),
            triggered=self.plotter.clear,
        )
        menu = self.get_options_menu()
        self.add_item_to_menu(
            example_action,
            menu,
            InteractivedockablepyvistaforSpyderOptionsMenuSections.ExampleSection,
        )

    def update_actions(self):
        pass

    @on_conf_change
    def on_section_conf_change(self, section):
        pass

    # --- Public API ---------------------------------------------------------

    def plot_in_pane(self, mesh_blocks, **kwargs):
        """
        Entry point called by the kernel via frontend_call().plot_in_pane().
        Delegates straight to update_plotter.
        """
        print(f"[PyVista pane] plot_in_pane() received {len(mesh_blocks)} block(s).")
        self.update_plotter(mesh_blocks, **kwargs)

    def update_plotter(self, mesh_blocks, **kwargs):
        """
        Reconstruct PolyData from serialized dicts and render in the docked pane.
        Runs on the Qt main thread (frontend_call delivers here via Qt signal).
        """
        try:
            self.plotter.clear()

            for block in mesh_blocks:
                points = block.get('points')
                faces  = block.get('faces')
                if points is None:
                    continue
                mesh = pv.PolyData(
                    np.array(points, dtype=float),
                    np.array(faces,  dtype=int) if faces else None,
                )
                self.plotter.add_mesh(mesh, **kwargs)

            self.plotter.reset_camera()
            self.plotter.update()
            print("[PyVista pane] render complete.")

        except Exception as e:
            print(f"[PyVista pane] render error: {e}")
