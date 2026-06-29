# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------------
# Copyright © 2026, Lubomir Jagos
#
# Licensed under the terms of the MIT license
# ----------------------------------------------------------------------------
"""
Interactive dockable pyvista for Spyder Main Widget.
"""
# Third party imports
from qtpy.QtWidgets import QHBoxLayout, QLabel
from pyvistaqt import BackgroundPlotter


# Spyder imports
from spyder.api.config.decorators import on_conf_change
from spyder.api.translations import get_translation

from spyder.api.widgets.main_widget import PluginMainWidget


# Localization
_ = get_translation("interactive_dockable_pyvista_for_spyder.spyder")


class InteractivedockablepyvistaforSpyderActions:
    ExampleAction = "example_action"


class InteractivedockablepyvistaforSpyderToolBarSections:
    ExampleSection = "example_section"


class InteractivedockablepyvistaforSpyderOptionsMenuSections:
    ExampleSection = "example_section"


class InteractivedockablepyvistaforSpyderWidget(PluginMainWidget):

    # PluginMainWidget class constants

    # Signals

    def __init__(self, *args, **kwargs):
        # Forward arguments properly up to Spyder's internal PluginMainWidget initialization loop
        super().__init__(*args, **kwargs)

        # Create pyvista plotter
        self.plotter = BackgroundPlotter(show=False)

        # Add example label to layout
        layout = QHBoxLayout()
        layout.addWidget(self.plotter.app_window)
        self.setLayout(layout)

    # --- PluginMainWidget API
    # ------------------------------------------------------------------------
    def get_title(self):
        return _("pyVISTA")

    def get_focus_widget(self):
        pass

    def setup(self):
        # Create an example action
        example_action = self.create_action(
            name=InteractivedockablepyvistaforSpyderActions.ExampleAction,
            text="Example action",
            tip="Example hover hint",
            icon=self.create_icon("spyder"),
            triggered=lambda: print("Example action triggered!"),
        )

        # Add an example action to the plugin options menu
        menu = self.get_options_menu()
        self.add_item_to_menu(
            example_action,
            menu,
            InteractivedockablepyvistaforSpyderOptionsMenuSections.ExampleSection,
        )

        # Add an example action to the plugin toolbar
        toolbar = self.get_main_toolbar()
        self.add_item_to_toolbar(
            example_action,
            toolbar,
            InteractivedockablepyvistaforSpyderOptionsMenuSections.ExampleSection,
        )

    def update_actions(self):
        pass

    @on_conf_change
    def on_section_conf_change(self, section):
        pass

    # --- Public API
    # ------------------------------------------------------------------------

    def update_plotter(self, mesh_blocks, **kwargs):
        """
        Reconstruct PyVista PolyData items from serialized array primitives
        and render them inside the embedded panel window.
        """
        print(f"--> update_plotter() triggered with {len(mesh_blocks)} objects")
        import pyvista as pv

        try:
            # Clear previous render buffers completely
            self.plotter.clear()

            # Rebuild and load each mesh component back into the live scene
            for block in mesh_blocks:
                points = block.get('points')
                faces = block.get('faces')

                if points:
                    # Instantiate a fresh, healthy PolyData object on the UI side
                    reconstructed_mesh = pv.PolyData(points, faces)
                    self.plotter.add_mesh(reconstructed_mesh, **kwargs)

            # Trigger camera recalculation and force a redraw
            self.plotter.reset_camera()
            self.plotter.update()

        except Exception as e:
            print(f"Error rendering mesh inside panel: {e}")


    def plot_in_pane(self, mesh, **kwargs):
        print("--> plot_in_pane() triggered")
        self.update_plotter(mesh, **kwargs)
