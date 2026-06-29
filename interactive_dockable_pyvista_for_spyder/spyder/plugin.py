# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------------
# Copyright © 2026, Lubomir Jagos
#
# Licensed under the terms of the MIT license
# pylint: disable=C0103
# ----------------------------------------------------------------------------
"""
Interactive dockable pyvista for Spyder Plugin.
"""

# Third-party imports
from qtpy.QtGui import QIcon

# Spyder imports
from spyder.api.plugins import Plugins, SpyderDockablePlugin
from spyder.api.translations import get_translation

# Local imports
from interactive_dockable_pyvista_for_spyder.spyder.confpage import InteractivedockablepyvistaforSpyderConfigPage
from interactive_dockable_pyvista_for_spyder.spyder.widgets import InteractivedockablepyvistaforSpyderWidget

_ = get_translation("interactive_dockable_pyvista_for_spyder.spyder")


class InteractivedockablepyvistaforSpyder(SpyderDockablePlugin):
    """
    Interactive dockable pyvista for Spyder plugin.
    """

    NAME = "interactive_dockable_pyvista_for_spyder"
    REQUIRES = [Plugins.IPythonConsole]
    OPTIONAL = []
    WIDGET_CLASS = InteractivedockablepyvistaforSpyderWidget
    CONF_SECTION = NAME
    CONF_WIDGET_CLASS = InteractivedockablepyvistaforSpyderConfigPage

    # --- SpyderDockablePlugin API
    # ------------------------------------------------------------------------
    @staticmethod
    def get_name():
        return _("PyVISTA")

    @staticmethod
    def get_description():
        return _("A very simple pyvista dockable interactive plugin")

    @classmethod
    def get_icon(cls):
        return QIcon()

    def on_initialize(self):
        """
        Connect to the IPython Console's shell creation signal.
        """
        ipyconsole = self.get_plugin(Plugins.IPythonConsole)
        ipyconsole.sig_shellwidget_created.connect(self._connect_to_new_console)

    def check_compatibility(self):
        valid = True
        message = ""
        return valid, message

    def on_close(self, cancellable=True):
        return True

    def update_plot(self, mesh_blocks, **kwargs):
        """
        Receive serialized mesh data from the kernel and forward to the widget.
        mesh_blocks is a list of dicts with 'points' and 'faces' keys.
        """
        print(f"[ADDON-DEBUG] update_plot called with {len(mesh_blocks)} mesh(es)")
        self.get_widget().update_plotter(mesh_blocks, **kwargs)

    # --- Public API
    # ------------------------------------------------------------------------
    def get_plotter(self):
        return self.get_widget().plotter

    def _connect_to_new_console(self, shellwidget):
        """
        Called when Spyder 6 creates a new IPython shell widget.

        Two things must happen:
          1. Register a frontend handler so the kernel can call back into us.
          2. Inject the backend patch code into the kernel.

        The kernel calls back via:
            spyder_kernel.frontend_call(blocking=False).plot_in_pane(payload)

        The frontend (us) receives this via register_kernel_call_handler.
        """
        print("\n[ADDON-DEBUG] New IPython shell widget created. Registering handler...\n")

        if shellwidget is None:
            return

        # ------------------------------------------------------------------ #
        # Step 1 — Register the frontend handler.
        #
        # Spyder 6's SpyderKernel fires frontend_call(blocking=False).NAME(...)
        # which is received here when NAME matches what we registered.
        # ------------------------------------------------------------------ #
        try:
            if hasattr(shellwidget, 'register_kernel_call_handler'):
                shellwidget.register_kernel_call_handler(
                    'plot_in_pane',
                    self.update_plot
                )
                print("[ADDON-DEBUG] 'plot_in_pane' handler registered successfully.")
            else:
                print("[ADDON-WARN] shellwidget has no register_kernel_call_handler — "
                      "your Spyder version may differ.")
        except Exception as e:
            print(f"[ADDON-ERROR] Handler registration failed: {e}")

        # ------------------------------------------------------------------ #
        # Step 2 — Inject the patch.
        #
        # We must wait until the kernel is actually ready before executing.
        # Connecting to sig_shellwidget_changed or using a short-delay approach
        # is safer than executing immediately on creation.
        # ------------------------------------------------------------------ #
        self._inject_backend(shellwidget)

    def _inject_backend(self, shellwidget):
        """
        Inject the PyVista monkey-patch into the kernel.

        Uses the shellwidget's sig_kernel_state_changed (or equivalent) to
        wait for the kernel to be ready, then executes hidden code.
        """
        backend_code = self.get_pyvista_backend_code()

        # Try the most direct path first
        if hasattr(shellwidget, 'execute'):
            try:
                shellwidget.execute(backend_code, hidden=True)
                print("[ADDON-DEBUG] Backend patch injected via shellwidget.execute(hidden=True)")
                return
            except Exception as e:
                print(f"[ADDON-WARN] shellwidget.execute failed: {e}")

        # Fallback: connect to the kernel_ready signal if available
        if hasattr(shellwidget, 'sig_kernel_state_changed'):
            def _on_kernel_ready(state):
                if state == 'idle':
                    try:
                        shellwidget.execute(backend_code, hidden=True)
                        shellwidget.sig_kernel_state_changed.disconnect(_on_kernel_ready)
                    except Exception as e:
                        print(f"[ADDON-ERROR] Deferred inject failed: {e}")
            shellwidget.sig_kernel_state_changed.connect(_on_kernel_ready)

    def get_pyvista_backend_code(self):
        """
        Return Python code that will be executed inside the IPython kernel.

        This code monkey-patches pv.Plotter.show and pv.plot so that instead
        of opening a Qt window (which would conflict with Spyder's event loop),
        they serialize the mesh geometry and send it to the Spyder frontend
        via SpyderKernel's frontend_call mechanism.

        The frontend_call pathway:
            kernel: self.kernel.frontend_call(blocking=False).plot_in_pane(data)
            frontend: shellwidget.register_kernel_call_handler('plot_in_pane', cb)
        """
        return r'''
# ── PyVista → Spyder bridge ──────────────────────────────────────────────────

def _spyder_pv_patch(*_args, **_kwargs):
    """Patch pv.Plotter.show and pv.plot to route output into the Spyder pane."""
    try:
        import sys
        import pyvista as pv

        # Suppress any Jupyter/inline repr so PyVista doesn't try to render
        for _cls in [pv.Plotter, pv.MultiBlock, pv.PolyData, pv.UnstructuredGrid]:
            _cls._repr_png_  = lambda self: None
            _cls._repr_jpeg_ = lambda self: None

        def _serialize_meshes(mesh_list):
            """Convert a list of pyvista datasets to JSON-safe dicts."""
            blocks = []
            for mesh in mesh_list:
                try:
                    # Ensure we have a surface (PolyData) for serialization
                    if not isinstance(mesh, pv.PolyData):
                        mesh = mesh.extract_surface()
                    blocks.append({
                        'points': mesh.points.tolist(),
                        'faces':  mesh.faces.tolist(),
                    })
                except Exception as e:
                    print(f"[Spyder-PyVista] Could not serialize mesh: {e}")
            return blocks

        def _send(mesh_list):
            """Send serialized mesh data to the Spyder plugin pane."""
            payload = _serialize_meshes(mesh_list)
            if not payload:
                print("[Spyder-PyVista] No serializable meshes found.")
                return

            # SpyderKernel exposes self.frontend_call on the kernel object.
            # get_ipython().kernel is the SpyderKernel instance.
            ip = get_ipython()
            if ip is None:
                print("[Spyder-PyVista] No IPython kernel found.")
                return

            kernel = getattr(ip, 'kernel', None)
            if kernel is None:
                print("[Spyder-PyVista] ip.kernel is None.")
                return

            if not hasattr(kernel, 'frontend_call'):
                print("[Spyder-PyVista] kernel has no frontend_call — "
                      "are you running inside a SpyderKernel?")
                return

            try:
                # blocking=False is essential — we are inside a cell execution,
                # so we must not block waiting for a round-trip reply.
                kernel.frontend_call(blocking=False).plot_in_pane(payload)
                print("[Spyder-PyVista] Mesh sent to Spyder pane via frontend_call.")
            except Exception as e:
                print(f"[Spyder-PyVista] frontend_call failed: {e}")

        # ── Patch pv.Plotter.show ─────────────────────────────────────────
        def _patched_show(self, *args, **kwargs):
            """Replacement for Plotter.show() — extracts meshes and sends them."""
            mesh_list = []
            try:
                for actor in self.renderer.actors.values():
                    mapper = actor.GetMapper() if hasattr(actor, 'GetMapper') else None
                    if mapper:
                        dataset = mapper.GetInputAsDataSet()
                        if dataset is not None:
                            mesh_list.append(pv.wrap(dataset))
            except Exception as e:
                print(f"[Spyder-PyVista] Actor extraction error: {e}")

            # Last-resort fallback
            if not mesh_list and hasattr(self, 'mesh') and self.mesh is not None:
                mesh_list.append(self.mesh)

            _send(mesh_list)
            self.close()
            return None

        pv.Plotter.show = _patched_show

        # ── Patch pv.plot ─────────────────────────────────────────────────
        # pv.plot(*args) where each positional arg can be a mesh or list of meshes.
        # We replicate the real function's mesh-collection logic.
        def _patched_plot(*args, **kwargs):
            """Replacement for pv.plot() — collects all mesh args and sends them."""
            mesh_list = []
            for arg in args:
                if isinstance(arg, (list, tuple)):
                    mesh_list.extend(arg)
                elif hasattr(arg, 'points'):   # duck-type check for any pyvista dataset
                    mesh_list.append(arg)
                # silently skip non-mesh positional args (e.g. cpos strings)

            if not mesh_list:
                print("[Spyder-PyVista] pv.plot() called with no recognizable meshes.")
                return None

            _send(mesh_list)
            return None

        pv.plot = _patched_plot
        # Also patch the module reference so `import pyvista; pyvista.plot(...)` works
        sys.modules['pyvista'].plot = _patched_plot

        # Force off-screen / no-notebook so Plotter.__init__ doesn't try to
        # create a window before our patched show() is even called.
        pv.global_theme.jupyter_backend = 'none'
        pv.global_theme.notebook        = False
        pv.global_theme.off_screen      = True

    except Exception as e:
        print(f"[Spyder-PyVista] Patching failed: {e}")

# Register the patch to run before every cell so it survives pyvista re-imports
try:
    ip = get_ipython()
    if ip is not None:
        try:
            ip.events.unregister('pre_run_cell', _spyder_pv_patch)
        except Exception:
            pass
        ip.events.register('pre_run_cell', _spyder_pv_patch)
        _spyder_pv_patch()   # also run it right now for the current session
        print("[Spyder-PyVista] Backend patch installed successfully.")
except Exception as e:
    print(f"[Spyder-PyVista] Could not install patch: {e}")

# ─────────────────────────────────────────────────────────────────────────────
'''
