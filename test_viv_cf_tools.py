"""Regression tests for foundational VIV calculations."""

import unittest

import numpy as np

from pysubsea import Pipe, VIVCF


class VIVToolsTests(unittest.TestCase):
    def test_pipe_input_conventions(self):
        pipe = Pipe(outer_diameter=[[1], [2]])
        response = VIVCF(
            outer_diameter=pipe.outer_diameter, gap=[0, 0.2, 0.4],
        )
        for value in vars(response).values():
            self.assertIsInstance(value, np.ndarray)
            self.assertEqual(value.dtype, np.dtype(float))
        self.assertEqual(response.onset_reduced_velocity().shape, (2, 3))
        self.assertFalse(hasattr(response, "_inputs"))

    def test_reference_response(self):
        response = VIVCF(outer_diameter=1)
        np.testing.assert_allclose(response.onset_reduced_velocity(), 2.4)

    def test_seabed_proximity_correction_factor(self):
        response = VIVCF(outer_diameter=1, gap=[0, 0.4, 0.8, 1.6])
        np.testing.assert_allclose(
            response.seabed_proximity_correction_factor(), [0.8, 0.9, 1.0, 1.0],
        )

    def test_trench_onset_correction_factor(self):
        response = VIVCF(outer_diameter=1, gap=[0, 1, 3], trench_depth=0)
        np.testing.assert_allclose(
            response.trench_onset_correction_factor(), [1.0, 0.5, 0.0],
        )

    def test_multidimensional_broadcasting(self):
        response = VIVCF(outer_diameter=[[1], [2]], gap=[0, 0.2, 0.4])
        self.assertEqual(response.onset_reduced_velocity().shape, (2, 3))

    def test_no_orchestration_inputs(self):
        response = VIVCF()
        for name in (
            "natural_frequency", "wave_frequency", "mode_direction",
            "year", "span_id", "sea_state_id", "current_id",
            "reduced_velocity", "frequency_ratio", "kc_number",
            "current_velocity_ratio",
        ):
            self.assertFalse(hasattr(response, name))
            with self.assertRaises(TypeError):
                VIVCF(**{name: 1})
        self.assertFalse(hasattr(response, "calc_f_ratio"))
        self.assertFalse(hasattr(response, "_same_group"))
        public_methods = {
            name for name, value in vars(VIVCF).items()
            if callable(value) and not name.startswith("_")
        }
        self.assertEqual(public_methods, {
            "seabed_proximity_correction_factor", "trench_onset_correction_factor",
            "onset_reduced_velocity",
        })


if __name__ == "__main__":
    unittest.main()
