Linepipe Tools
==============

.. currentmodule:: pysubsea.linepipe_tools

Overview
--------

The ``linepipe_tools`` module provides the :class:`Pipe` class for calculating
pipe geometry, cross-sectional properties, stiffness, weight and mass. These
properties can support subsea pipeline and riser engineering studies, including
comparisons of pipe sizes, coating configurations and contents.

API Reference
-------------

See the :doc:`linepipe_tools` for input parameters, methods and equations.

Quick Start
-----------

Install PySubsea as described in :doc:`getting_started`, then calculate a pipe
property:

.. code-block:: python

   from pysubsea import Pipe

   pipe = Pipe(outer_diameter=0.2731, wall_thickness=0.0127)
   print(pipe.inner_diameter())
   print(pipe.steel_area())

Example Application – Pipeline Studio
-------------------------------------

`Pipeline Studio <https://www.subseaenergies.com/pipeline-studio.html>`_,
developed by Subsea Energies, demonstrates how PySubsea can be
integrated into web-based engineering applications.

The calculator provides an online interface for calculating pipe
properties using the PySubsea ``Pipe`` class, supporting both
individual and batch calculations in SI units.

PySubsea remains a fully open-source and unit-system-independent
Python library. Users are free to use, extend and integrate its
functionality into their own engineering tools, workflows and
applications, in accordance with its open-source licence.

Units and Notation
------------------

Most calculations in the ``linepipe_tools`` module are independent of any
particular system of units. Users may adopt a consistent system of units
appropriate to their engineering application.

All input parameters must be dimensionally consistent. Calculated properties
are returned in the corresponding derived units.

Weight calculations use a fixed numerical gravitational acceleration of
9.807. The chosen units must be consistent with this value for the calculated
weights to be correct.

The module does not perform automatic unit conversions or verify the
consistency of the units provided. It is the user's responsibility to ensure
dimensional consistency throughout the calculations.

Equation symbols are defined alongside the equations in the API reference;
the input symbols are also listed under :ref:`linepipe-input-parameters`.

Assumptions and Limitations
---------------------------

* The cross-section is circular, with concentric steel and coating layers.
* Corrosion allowance is used solely to calculate the corroded wall thickness.
  All other properties are calculated using the specified input wall thickness,
  which may be either nominal or corroded, depending on the intended assessment.
* Steel stiffness and moments of inertia neglect coating contributions. The
  section modulus uses the steel mid-wall radius.
* The shear modulus assumes isotropic material behaviour. Mass excludes
  hydrodynamic added mass.
* Inputs default to zero unless specified; users must provide suitable geometry,
  material and environmental properties for each calculation. The module does
  not comprehensively validate physical inputs.
* Results should be independently checked before use in engineering design.

Verification and validation
---------------------------

The method docstrings contain executable examples. From a repository checkout,
run the Linepipe Tools doctests with:

.. code-block:: console

   python -m doctest -o NORMALIZE_WHITESPACE -o ELLIPSIS src/pysubsea/linepipe_tools.py

Passing these checks does not replace independent verification or validation
against the requirements of a particular engineering application.

Cross-section Schematic
-----------------------

.. image:: _static/linepipe_cross_section.png
   :alt: Pipe cross-section showing contents, steel wall, two coating layers and diameters.
   :width: 450px

The schematic is illustrative and not to scale. Coating layers are ordered
from the steel outward.
