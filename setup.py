# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------------
# Copyright © 2026, Lubomir Jagos
#
# Licensed under the terms of the MIT license
# ----------------------------------------------------------------------------
"""
Interactive dockable pyvista for Spyder setup.
"""
from setuptools import find_packages
from setuptools import setup

from interactive_dockable_pyvista_for_spyder import __version__


setup(
    # See: https://setuptools.readthedocs.io/en/latest/setuptools.html
    name="interactive-dockable-pyvista-for-spyder",
    version=__version__,
    author="Lubomir Jagos",
    author_email="lubomir.jagos@gmail.com",
    description="A very simple pyvista dockable interactive plugin",
    license="MIT license",
    url="https://github.com/LubomirJagos42/interactive-dockable-pyvista-for-spyder",
    python_requires='>= 3.7',
    install_requires=[
        "qtpy",
        "qtawesome",
        "spyder>=5.0.1",
        "pyvista",
        "pyvistaqt",
    ],
    packages=find_packages(),
    entry_points={
        "spyder.plugins": [
            "interactive_dockable_pyvista_for_spyder = interactive_dockable_pyvista_for_spyder.spyder.plugin:InteractivedockablepyvistaforSpyder"
        ],
    },
    classifiers=[
        "Operating System :: MacOS",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Education",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Developers",
        "Topic :: Scientific/Engineering",
    ],
)
