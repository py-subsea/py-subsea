VIV Cross-Flow Calculations
===========================

.. currentmodule:: pysubsea.viv_cf_tools

VIVCF Class
-------------

.. autoclass:: VIVCF
   :show-inheritance:

Input Parameters
~~~~~~~~~~~~~~~~

.. attribute:: VIVCF.outer_diameter

   Pipe outer diameter.

.. attribute:: VIVCF.gap

   Span gap, in the same length units as diameter and trench depth.

.. attribute:: VIVCF.trench_depth

   Trench depth.

.. attribute:: VIVCF.onset_safety_factor

   Positive cross-flow onset safety factor.

Correction Factors and Onset Velocity
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. automethod:: VIVCF.seabed_proximity_correction_factor

.. automethod:: VIVCF.trench_onset_correction_factor

.. automethod:: VIVCF.onset_reduced_velocity

.. rubric:: Usage

Methods support NumPy broadcasting. The constructor accepts keyword-only
scalar or array-like inputs and stores them as floating-point NumPy attributes.
``outer_diameter`` can be supplied from a ``Pipe`` object's geometry output;
no ``Pipe`` object is required.

.. code-block:: python

   from pysubsea import VIVCF

   response = VIVCF(
       outer_diameter=[0.2731, 0.3239],
       gap=[0.6, 0.8],
       trench_depth=[0.3, 0.5],
   )
   onset = response.onset_reduced_velocity()

Onset calculations can be used independently with only the required geometry:

.. code-block:: python

   onset = VIVCF(outer_diameter=1.0, gap=0.0).onset_reduced_velocity()
