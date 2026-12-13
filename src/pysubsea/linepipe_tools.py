'''
This module provides the core class and functions for representing and calculating the main
geometric and material properties of pipeline sections.

**Features:**

- The `Pipe` class encapsulates the geometry and material characteristics of a pipeline section,
  supporting both scalar and array-based calculations for batch processing.
- Methods for computing inner/outer diameters, areas, steel and coating cross-sections, stiffness,
  and moments of inertia.
- Designed for use in subsea pipeline and riser engineering, but general enough for any pipeline
  property calculations.

All calculations are vectorized using NumPy for efficiency and flexibility.

.. raw:: html

   <hr style="height:6px; background-color:#888; border:none; margin:1.5em 0;" />
'''

import numpy as np

class Pipe: # pylint: disable=too-many-arguments
    """
    Class representing a pipeline section with geometric and material properties.
    Supports both scalar and array inputs for calculations.

    Parameters
    ----------
    outer_diameter : float or array-like, optional
        Outer diameter of the pipe. Default is 0.
    wall_thickness : float or array-like, optional
        Wall thickness of the pipe. Default is 0.
    corrosion_allowance : float or array-like, optional
        Corrosion allowance. Default is 0.
    coating_thicknesses : array-like, optional
        Radial thicknesses, either one value per pipe with shape (n_pipes,)
        or layer values with shape (n_pipes, n_layers), ordered from steel
        outward. Requires a scalar or one-dimensional outer diameter and one
        row per pipe for multi-layer input. Use zero thickness for absent layers.
        Omitted thicknesses represent an uncoated pipe.
    youngs_modulus : float or array-like, optional
        Young's modulus of the material. Default is 0.
    poisson_ratio : float or array-like, optional
        Poisson's ratio of the material. Default is 0.
    water_density : float or array-like, optional
        Density of water. Default is 0.
    steel_density : float or array-like, optional
        Density of steel. Default is 0.
    content_density : float or array-like, optional
        Density of the pipe content. Default is 0.
    coating_densities : array-like, optional
        Density per pipe with shape (n_pipes,), applied to every coating
        layer, or layer densities with shape (n_pipes, n_layers). A scalar
        applies to all pipes and layers; a column (n_pipes, 1) is also accepted.
        May be omitted for geometry-only calculations or zero-thickness
        coatings; required for weights when any coating thickness is positive.
    """
    def __init__(
            self,
            *,
            outer_diameter=0.0,
            wall_thickness=0.0,
            corrosion_allowance=0.0,
            coating_thicknesses=None,
            youngs_modulus=0.0,
            poisson_ratio=0.0,
            water_density=0.0,
            content_density=0.0,
            steel_density=0.0,
            coating_densities=None,
        ):
        """
        Initialize a Pipe object with geometric and material properties.
        """
        self.outer_diameter = np.asarray(outer_diameter, dtype = float)
        self.wall_thickness = np.asarray(wall_thickness, dtype = float)
        self.corrosion_allowance = np.asarray(corrosion_allowance, dtype = float)
        self.coating_thicknesses = (
            np.zeros_like(self.outer_diameter) if coating_thicknesses is None
            else np.asarray(coating_thicknesses, dtype = float)
        )
        if (np.any(~np.isfinite(self.coating_thicknesses))
                or np.any(self.coating_thicknesses < 0)):
            raise ValueError("Coating thicknesses must be finite and non-negative.")
        self.youngs_modulus = np.asarray(youngs_modulus, dtype = float)
        self.poisson_ratio = np.asarray(poisson_ratio, dtype = float)
        self.water_density = np.asarray(water_density, dtype = float)
        self.content_density = np.asarray(content_density, dtype = float)
        self.steel_density = np.asarray(steel_density, dtype = float)
        self.coating_densities = (
            None if coating_densities is None
            else np.asarray(coating_densities, dtype = float)
        )

    def _coating_thickness_layers(self):
        """Return coating thicknesses with an explicit final layer axis."""
        if self.coating_thicknesses.ndim == 0:
            return self.coating_thicknesses.reshape(1)
        if self.coating_thicknesses.ndim == 1:
            return self.coating_thicknesses[..., np.newaxis]
        return self.coating_thicknesses

    def _coating_density_layers(self):
        """Return coating densities broadcast to the coating-area shape."""
        if self.coating_densities is None:
            if np.any(self.coating_thicknesses > 0):
                raise ValueError("Coating densities are required for coated-pipe weights.")
            return np.zeros_like(self.coating_areas())

        densities = self.coating_densities
        if np.any(~np.isfinite(densities)) or np.any(densities < 0):
            raise ValueError("Coating densities must be finite and non-negative.")
        if self.coating_thicknesses.ndim <= 1:
            if densities.ndim == 2 and densities.shape[-1] == 1:
                densities = np.squeeze(densities, axis=-1)
            return np.broadcast_to(
                densities,
                self.total_coating_area().shape,
            )

        if densities.ndim == 1:
            densities = densities[..., np.newaxis]
        return np.broadcast_to(densities, self.coating_thicknesses.shape)

    def wall_thickness_corroded(self):
        """
        Calculate the corroded wall thickness.

        Returns
        -------
        corroded_wall_thickness : np.ndarray
            Corroded wall thickness of the pipe.

        Equation
        --------
        .. math::

           t_{\\mathrm{corr}} = t - c

        where :math:`t` is the steel wall thickness and :math:`c` is the
        corrosion allowance.

        Examples
        --------
        >>> wall_thickness = [0.0127, 0.0159]
        >>> corrosion_allowance = [0.003, 0.003]
        >>> pipe = Pipe(
        ...     wall_thickness=wall_thickness,
        ...     corrosion_allowance=corrosion_allowance
        ... )
        >>> pipe.wall_thickness_corroded()
        array([0.0097, 0.0129])
        """
        return self.wall_thickness - self.corrosion_allowance

    def total_coating_thickness(self):
        """
        Calculate the combined radial coating thickness.

        Returns
        -------
        total_coating_thickness : np.ndarray
            Sum of the layer thicknesses per pipe.

        Equation
        --------
        .. math::

           t_c = \\sum_{i=1}^{n} t_i

        where :math:`t_i` is the thickness of coating layer :math:`i` and
        :math:`n` is the number of layers.

        Examples
        --------
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> pipe = Pipe(
        ...     coating_thicknesses=coating_thicknesses
        ... )
        >>> pipe.total_coating_thickness()
        array([0.0245, 0.074 ])
        >>> Pipe(coating_thicknesses=[0.0032, 0.0032]).total_coating_thickness()
        array([0.0032, 0.0032])
        """
        return np.sum(self._coating_thickness_layers(), axis=-1)

    def outer_diameter_to_wall_thickness_ratio(self):
        """
        Calculate the outer-diameter-to-wall-thickness ratio (D/t).

        Returns
        -------
        outer_diameter_to_wall_thickness_ratio : np.ndarray
            Outer diameter divided by wall thickness.

        Equation
        --------
        .. math::

           D_o / t

        where :math:`D_o` is the steel outer diameter and :math:`t` is the
        steel wall thickness.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.outer_diameter_to_wall_thickness_ratio()
        array([21.50393701, 20.37106918])
        """
        return self.outer_diameter / self.wall_thickness

    def mid_diameter(self):
        """
        Calculate the pipe mid diameter.

        Returns
        -------
        mid_diameter : np.ndarray
            Mid diameter of the pipe.

        Equation
        --------
        .. math::

           D_m = D_o - t

        where :math:`D_o` is the steel outer diameter and :math:`t` is the
        steel wall thickness.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.mid_diameter()
        array([0.2604, 0.308 ])
        """
        return self.outer_diameter - self.wall_thickness

    def inner_diameter(self):
        """
        Calculate the pipe inner diameter.

        Returns
        -------
        inner_diameter : np.ndarray
            Inner diameter of the pipe.

        Equation
        --------
        .. math::

           D_i = D_o - 2t

        where :math:`D_o` is the steel outer diameter and :math:`t` is the
        steel wall thickness.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.inner_diameter()
        array([0.2477, 0.2921])
        """
        return self.outer_diameter - 2.0 * self.wall_thickness

    def outer_radius(self):
        """
        Calculate the radius at the outer surface of the steel pipe wall.

        Returns
        -------
        outer_radius : np.ndarray
            Outer radius of the steel pipe.

        Equation
        --------
        .. math::

           r_o = D_o / 2

        where :math:`D_o` is the steel outer diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> pipe = Pipe(outer_diameter=outer_diameter)
        >>> pipe.outer_radius()
        array([0.13655, 0.16195])
        """
        return self.outer_diameter / 2.0

    def mid_radius(self):
        """
        Calculate the radius at the middle of the pipe wall.

        Returns
        -------
        mid_radius : np.ndarray
            Radius at the middle of the pipe wall.

        Equation
        --------
        .. math::

           r_m = D_m / 2

        where :math:`D_m` is the steel mid-wall diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.mid_radius()
        array([0.1302, 0.154 ])
        """
        return self.mid_diameter() / 2.0

    def inner_radius(self):
        """
        Calculate the radius at the inner surface of the pipe wall.

        Returns
        -------
        inner_radius : np.ndarray
            Inner radius of the pipe.

        Equation
        --------
        .. math::

           r_i = D_i / 2

        where :math:`D_i` is the steel inner diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.inner_radius()
        array([0.12385, 0.14605])
        """
        return self.inner_diameter() / 2.0

    def total_outer_diameter(self):
        """
        Calculate the total outer diameter of steel and coating.

        Returns
        -------
        total_outer_diameter : np.ndarray
            Total outer diameter of steel and coating.

        Equation
        --------
        .. math::

           D_{\\mathrm{tot}} = D_o + 2t_c

        where :math:`D_o` is the steel outer diameter and :math:`t_c` is the
        total radial coating thickness.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses
        ... )
        >>> pipe.total_outer_diameter()
        array([0.3221, 0.4719])
        """
        return self.outer_diameter + 2.0 * self.total_coating_thickness()

    def inner_area(self):
        """
        Calculate the pipe inner area.

        Returns
        -------
        inner_area : np.ndarray
            Inner area of the pipe.

        Equation
        --------
        .. math::

           A_i = \\frac{\\pi}{4} D_i^2

        where :math:`D_i` is the steel inner diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.inner_area()
        array([0.04818833, 0.06701206])
        """
        return np.pi / 4.0 * self.inner_diameter() ** 2

    def outer_area(self):
        """
        Calculate the pipe outer area.

        Returns
        -------
        outer_area : np.ndarray
            Outer area of the pipe.

        Equation
        --------
        .. math::

           A_o = \\frac{\\pi}{4} D_o^2

        where :math:`D_o` is the steel outer diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter
        ... )
        >>> pipe.outer_area()
        array([0.05857783, 0.08239707])
        """
        return np.pi / 4.0 * self.outer_diameter ** 2

    def steel_area(self):
        """
        Calculate the steel cross-sectional area.

        Returns
        -------
        steel_area : np.ndarray
            Steel cross-sectional area.

        Equation
        --------
        .. math::

           A_s = A_o - A_i

        where :math:`A_o` and :math:`A_i` are the areas enclosed by the steel
        outer and inner diameters, respectively.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.steel_area()
        array([0.0103895 , 0.01538501])
        """
        return self.outer_area() - self.inner_area()

    def coating_areas(self):
        """
        Calculate the annular area of each coating layer.

        Returns
        -------
        coating_areas : np.ndarray
            Areas ordered from steel outward, with a final layer axis.

        Equation
        --------
        For coating layers ordered from steel outward:

        .. math::

           D_{c,i} = D_o + 2\\sum_{j=1}^{i} t_j

           A_{c,i} = \\frac{\\pi}{4}
           \\left(D_{c,i}^2 - (D_{c,i} - 2t_i)^2\\right)

        where :math:`D_o` is the steel outer diameter, :math:`t_i` is the
        thickness of layer :math:`i`, and :math:`D_{c,i}` is its outer diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses
        ... )
        >>> pipe.coating_areas()
        array([[0.00025767, 0.0001721 , 0.00527976, 0.01123811, 0.00595834],
               [0.00030555, 0.00020402, 0.00623732, 0.07697405, 0.00878201]])
        >>> Pipe(outer_diameter=[1.0, 2.0], coating_thicknesses=[0.1, 0.2]).coating_areas().shape
        (2,)
        """
        coating_thickness_layers = self._coating_thickness_layers()
        outer_diameters = (
            self.outer_diameter[..., np.newaxis]
            + 2.0 * np.cumsum(coating_thickness_layers, axis=-1)
        )
        inner_diameters = outer_diameters - 2.0 * coating_thickness_layers
        areas = np.pi / 4.0 * (outer_diameters ** 2 - inner_diameters ** 2)
        if self.coating_thicknesses.ndim <= 1:
            return np.squeeze(areas, axis=-1)
        return areas

    def total_coating_area(self):
        """
        Calculate the combined cross-sectional area of all coating layers.

        Returns
        -------
        total_coating_area : np.ndarray
            Area between the coated and steel outer diameters per pipe.

        Equation
        --------
        .. math::

           A_c = \\frac{\\pi}{4}\\left(D_{\\mathrm{tot}}^2 - D_o^2\\right)

        where :math:`D_{\\mathrm{tot}}` is the coated outer diameter and
        :math:`D_o` is the steel outer diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses
        ... )
        >>> pipe.total_coating_area()
        array([0.02290598, 0.09250294])
        """
        return np.pi / 4.0 * (self.total_outer_diameter() ** 2 - self.outer_diameter ** 2)

    def total_outer_area(self):
        """
        Calculate the outer area of steel and coating.

        Returns
        -------
        total_outer_area : np.ndarray
            Outer area of steel and coating.

        Equation
        --------
        .. math::

           A_{\\mathrm{tot}} = \\frac{\\pi}{4} D_{\\mathrm{tot}}^2

        where :math:`D_{\\mathrm{tot}}` is the coated outer diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses
        ... )
        >>> pipe.total_outer_area()
        array([0.08148381, 0.17490001])
        """
        return np.pi / 4.0 * self.total_outer_diameter() ** 2

    def area_moment_inertia(self):
        """
        Calculate the second moment of area of the steel
        pipe cross-section.

        Returns
        -------
        area_moment_inertia : np.ndarray
            Area moment inertia.

        Equation
        --------
        .. math::

           I = \\frac{\\pi}{64} \\left(D_o^4 - D_i^4\\right)

        where :math:`D_o` and :math:`D_i` are the steel outer and inner
        diameters, respectively. The moment is about either centroidal axis;
        coating layers are neglected.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.area_moment_inertia()
        array([8.82710601e-05, 1.82921605e-04])
        """
        return np.pi / 64.0 * (self.outer_diameter ** 4 - self.inner_diameter() ** 4)

    def polar_moment_inertia(self):
        """
        Calculate the polar moment of inertia of the pipe cross-section.

        Returns
        -------
        polar_moment_inertia : np.ndarray
            Polar moment of inertia of the pipe cross-section.

        Equation
        --------
        .. math::

           J = 2I

        where :math:`I` is the steel area moment of inertia about a centroidal
        axis. Coating layers are neglected.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.polar_moment_inertia()
        array([0.00017654, 0.00036584])
        """
        return 2.0 * self.area_moment_inertia()

    def axial_stiffness(self):
        """
        Calculate the axial stiffness.

        Returns
        -------
        axial_stiffness : np.ndarray
            Axial stiffness of the pipe.

        Equation
        --------
        .. math::

           K_a = E A_s

        where :math:`E` is Young's modulus and :math:`A_s` is the steel
        cross-sectional area. Coating layers are neglected.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> youngs_modulus = [207.0e+09, 207.0e+09]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     youngs_modulus=youngs_modulus
        ... )
        >>> pipe.axial_stiffness()
        array([2.15062613e+09, 3.18469656e+09])
        """
        return self.youngs_modulus * self.steel_area()

    def bending_stiffness(self):
        """
        Calculate the bending stiffness.

        Returns
        -------
        bending_stiffness : np.ndarray
            Bending stiffness.

        Equation
        --------
        .. math::

           K_b = E I

        where :math:`E` is Young's modulus and :math:`I` is the steel area
        moment of inertia. Coating layers are neglected.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> youngs_modulus = [207.0e+09, 207.0e+09]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     youngs_modulus=youngs_modulus
        ... )
        >>> pipe.bending_stiffness()
        array([18272109.437121..., 37864772.21769765])
        """
        return self.youngs_modulus * self.area_moment_inertia()

    def shear_modulus(self):
        """
        Calculate the shear modulus assuming an isotropic material.

        Returns
        -------
        shear_modulus : np.ndarray
            Shear modulus of the material.

        Equation
        --------
        .. math::

           G = \\frac{E}{2(1 + \\nu)}

        where :math:`E` is Young's modulus and :math:`\\nu` is Poisson's ratio.

        Examples
        --------
        >>> youngs_modulus = [207.0e+09, 207.0e+09]
        >>> poisson_ratio = [0.3, 0.3]
        >>> pipe = Pipe(
        ...     youngs_modulus=youngs_modulus,
        ...     poisson_ratio=poisson_ratio
        ... )
        >>> pipe.shear_modulus()
        array([7.96153846e+10, 7.96153846e+10])
        """
        return self.youngs_modulus / (2.0 * (1.0 + self.poisson_ratio))

    def torsional_stiffness(self):
        """
        Calculate the torsional stiffness of the pipe.

        Returns
        -------
        torsional_stiffness : np.ndarray
            Torsional stiffness of the pipe.

        Equation
        --------
        .. math::

           K_t = G J

        where :math:`G` is the shear modulus and :math:`J` is the steel polar
        moment of inertia. Coating layers are neglected.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> youngs_modulus = [207.0e+09, 207.0e+09]
        >>> poisson_ratio = [0.3, 0.3]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     youngs_modulus=youngs_modulus,
        ...     poisson_ratio=poisson_ratio
        ... )
        >>> pipe.torsional_stiffness()
        array([14055468.79778538, 29126747.85976743])
        """
        return self.shear_modulus() * self.polar_moment_inertia()

    def section_modulus(self):
        """
        Calculate the section modulus of the steel pipe about its mid-wall diameter.

        Returns
        -------
        section_modulus : np.ndarray
            Elastic section modulus of the pipe.

        Equation
        --------
        .. math::

           Z = \\frac{I}{r_m}

        where :math:`I` is the steel area moment of inertia and :math:`r_m` is
        the steel mid-wall radius.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness
        ... )
        >>> pipe.section_modulus()
        array([0.000677..., 0.001187...])
        """
        return self.area_moment_inertia() / self.mid_radius()

    def equivalent_coating_density(self):
        """
        Calculate the area-weighted equivalent density of the coating.

        Returns
        -------
        equivalent_coating_density : np.ndarray or np.float64
            Sum of density times layer area divided by total coating area.
            A scalar pipe returns a scalar; pipe arrays return one value per pipe.

        Raises
        ------
        ValueError
            If any pipe has zero coating area, or densities are missing,
            non-finite, negative, or incompatible with the coating shape.

        Equation
        --------
        .. math::

           \\rho_{c,\\mathrm{eq}} =
           \\frac{\\sum_{i=1}^{n} \\rho_{c,i} A_{c,i}}{A_c}

        where :math:`\\rho_{c,i}` and :math:`A_{c,i}` are the density and
        cross-sectional area of coating layer :math:`i`, :math:`n` is the
        number of layers, and :math:`A_c` is the total coating area.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> coating_densities = [
        ...     [1500, 900, 900, 650, 900],
        ...     [1500, 900, 900, 650, 900]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses,
        ...     coating_densities=coating_densities
        ... )
        >>> pipe.equivalent_coating_density()
        array([784.09479921, 693.95053762])
        >>> Pipe(
        ...     outer_diameter=[1.0, 2.0],
        ...     coating_thicknesses=[[0.1, 0.2], [0.2, 0.3]],
        ...     coating_densities=[1000.0, 1200.0],
        ... ).equivalent_coating_density()
        array([1000., 1200.])
        """
        total_area = self.total_coating_area()
        if np.any(total_area <= 0):
            raise ValueError("Equivalent coating density requires positive coating area.")
        if self.coating_thicknesses.ndim <= 1:
            return self._coating_density_layers().copy()

        areas = self.coating_areas()
        densities = self._coating_density_layers()
        weighted_area = np.sum(densities * areas, axis=-1)
        return weighted_area / total_area

    def steel_weight(self):
        """
        Calculate the steel weight per unit length.

        Returns
        -------
        steel_weight : np.ndarray
            Steel weight per unit length.

        Equation
        --------
        .. math::

           w_s = g \\rho_s A_s

        where :math:`\\rho_s` is the steel density, :math:`A_s` is the steel
        cross-sectional area, and :math:`g = 9.807` is gravitational acceleration.

        Examples
        --------
        >>> pipe = Pipe(
        ...     outer_diameter=[0.2731, 0.3239],
        ...     wall_thickness=[0.0127, 0.0159],
        ...     steel_density=[7850.0, 7850.0]
        ... )
        >>> pipe.steel_weight()
        array([ 799.83500198, 1184.41403646])
        """
        return 9.807 * self.steel_density * self.steel_area()

    def coating_weights(self):
        """
        Calculate each coating layer's weight per unit length.

        Returns
        -------
        coating_weights : np.ndarray
            Weights with the same shape as coating_areas().

        Raises
        ------
        ValueError
            If positive coating thicknesses were supplied without densities,
            or densities are non-finite, negative, or incompatible.

        Equation
        --------
        .. math::

           w_{c,i} = g \\rho_{c,i} A_{c,i}

        where :math:`\\rho_{c,i}` and :math:`A_{c,i}` are the density and
        cross-sectional area of coating layer :math:`i`, and :math:`g = 9.807`
        is gravitational acceleration.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> coating_densities = [
        ...     [1500, 900, 900, 650, 900],
        ...     [1500, 900, 900, 650, 900]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses,
        ...     coating_densities=coating_densities
        ... )
        >>> pipe.coating_weights()
        array([[  3.79050498,   1.51897486,  46.6007511 ,  71.63786376,
                 52.59013718],
               [  4.49481242,   1.80069783,  55.05244034, 490.67490851,
                 77.51263813]])
        >>> Pipe(
        ...     outer_diameter=[1.0, 2.0],
        ...     coating_thicknesses=[[0.1, 0.2], [0.2, 0.3]],
        ...     coating_densities=[1000.0, 1200.0],
        ... ).coating_weights().shape
        (2, 2)
        """
        areas = self.coating_areas()
        return 9.807 * self._coating_density_layers() * areas

    def total_coating_weight(self):
        """
        Calculate the coating weight per unit length.

        Returns
        -------
        total_coating_weight : np.ndarray
            Coating weight per unit length.

        Raises
        ------
        ValueError
            If positive coating thicknesses were supplied without densities,
            or densities are non-finite, negative, or incompatible.

        Equation
        --------
        .. math::

           w_c = \\sum_{i=1}^{n} w_{c,i}

        where :math:`w_{c,i}` is the weight per unit length of coating layer
        :math:`i` and :math:`n` is the number of layers.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> coating_densities = [
        ...     [1500, 900, 900, 650, 900],
        ...     [1500, 900, 900, 650, 900]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses,
        ...     coating_densities=coating_densities
        ... )
        >>> pipe.total_coating_weight()
        array([176.13823189, 629.53549723])
        """
        weights = self.coating_weights()
        if self.coating_thicknesses.ndim <= 1:
            return weights
        return np.sum(weights, axis=-1)

    def content_weight(self):
        """
        Calculate the pipe-content weight per unit length.

        Returns
        -------
        content_weight : np.ndarray
            Pipe-content weight per unit length.

        Equation
        --------
        .. math::

           w_f = g \\rho_f A_i

        where :math:`\\rho_f` is the content density, :math:`A_i` is the area
        enclosed by the steel inner diameter, and :math:`g = 9.807` is
        gravitational acceleration.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> content_density = [1025.0, 1025.0]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     content_density=content_density
        ... )
        >>> pipe.content_weight()
        array([484.39754703, 673.61699555])
        """
        return 9.807 * self.content_density * self.inner_area()

    def water_displaced_weight(self):
        """
        Calculate the weight of displaced water per unit length.

        Returns
        -------
        water_displaced_weight : np.ndarray
            Displaced-water weight per unit length.

        Equation
        --------
        .. math::

           w_d = g \\rho_w A_{\\mathrm{tot}}

        where :math:`\\rho_w` is the water density, :math:`A_{\\mathrm{tot}}`
        is the area enclosed by the coated outer diameter, and :math:`g = 9.807`
        is gravitational acceleration.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> water_density = [1025.0, 1025.0]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     coating_thicknesses=coating_thicknesses,
        ...     water_density=water_density
        ... )
        >>> pipe.water_displaced_weight()
        array([ 819.08952452, 1758.12551508])
        """
        return 9.807 * self.water_density * self.total_outer_area()

    def submerged_weight(self):
        """
        Calculate the submerged weight per unit length.

        Returns
        -------
        submerged_weight : np.ndarray
            Submerged weight per unit length.

        Equation
        --------
        .. math::

           w_{\\mathrm{sub}} = w_s + w_c + w_f - w_d

        where :math:`w_s`, :math:`w_c`, :math:`w_f`, and :math:`w_d` are the
        weights per unit length of steel, coating, contents, and displaced water,
        respectively.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> water_density = [1025.0, 1025.0]
        >>> steel_density = [7850.0, 7850.0]
        >>> content_density = [1025.0, 1025.0]
        >>> coating_densities = [
        ...     [1500, 900, 900, 650, 900],
        ...     [1500, 900, 900, 650, 900]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     coating_thicknesses=coating_thicknesses,
        ...     water_density=water_density,
        ...     steel_density=steel_density,
        ...     content_density=content_density,
        ...     coating_densities=coating_densities,
        ... )
        >>> pipe.submerged_weight()
        array([641.28125638, 729.44101417])
        """
        return (
            self.steel_weight()
            + self.total_coating_weight()
            + self.content_weight()
            - self.water_displaced_weight()
        )

    def mass(self):
        """
        Calculate total mass per unit length.

        Includes steel, coatings, and contents, but not hydrodynamic added mass.

        Returns
        -------
        mass : np.ndarray or np.float64
            Mass per unit length.

        Equation
        --------
        .. math::

           m = \\frac{w_s + w_c + w_f}{g}

        where :math:`w_s`, :math:`w_c`, and :math:`w_f` are the weights per
        unit length of steel, coating, and contents, respectively, and
        :math:`g = 9.807` is gravitational acceleration.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> steel_density = [7850.0, 7850.0]
        >>> content_density = [1025.0, 1025.0]
        >>> coating_densities = [
        ...     [1500, 900, 900, 650, 900],
        ...     [1500, 900, 900, 650, 900]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     coating_thicknesses=coating_thicknesses,
        ...     steel_density=steel_density,
        ...     content_density=content_density,
        ...     coating_densities=coating_densities,
        ... )
        >>> pipe.mass()
        array([148.91106158, 253.65213921])
        """
        mass = (
            self.steel_weight() + self.total_coating_weight() + self.content_weight()
        ) / 9.807
        return mass

    def specific_mass(self):
        """
        Calculate total mass per unit length divided by total outer area.

        Includes steel, coatings, and contents, but not hydrodynamic added mass.

        Returns
        -------
        specific_mass : np.ndarray or np.float64
            Equivalent density.

        Equation
        --------
        .. math::

           \\rho_{\\mathrm{specific}} = \\frac{m}{A_{\\mathrm{tot}}}

        where :math:`m` is the total mass per unit length and
        :math:`A_{\\mathrm{tot}}` is the area enclosed by the coated outer
        diameter.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> steel_density = [7850.0, 7850.0]
        >>> content_density = [1025.0, 1025.0]
        >>> coating_densities = [
        ...     [1500, 900, 900, 650, 900],
        ...     [1500, 900, 900, 650, 900]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     coating_thicknesses=coating_thicknesses,
        ...     steel_density=steel_density,
        ...     content_density=content_density,
        ...     coating_densities=coating_densities,
        ... )
        >>> pipe.specific_mass()
        array([1827.49260687, 1450.26943219])
        """
        return self.mass() / self.total_outer_area()

    def specific_mass_ratio(self):
        """
        Calculate specific mass divided by water density.

        Includes steel, coatings, and contents, but not hydrodynamic added mass.
        Equivalent to pipe mass divided by displaced-water mass per unit length.

        Returns
        -------
        specific_mass_ratio : np.ndarray or np.float64
            Dimensionless mass ratio, one value per pipe.

        Equation
        --------
        .. math::

           R_m = \\frac{\\rho_{\\mathrm{specific}}}{\\rho_w}

        where :math:`\\rho_{\\mathrm{specific}}` is the specific mass and
        :math:`\\rho_w` is the water density.

        Examples
        --------
        >>> outer_diameter = [0.2731, 0.3239]
        >>> wall_thickness = [0.0127, 0.0159]
        >>> coating_thicknesses = [
        ...     [0.0003, 0.0002, 0.006, 0.0120, 0.006],
        ...     [0.0003, 0.0002, 0.006, 0.0615, 0.006]
        ... ]
        >>> water_density = [1025.0, 1025.0]
        >>> steel_density = [7850.0, 7850.0]
        >>> content_density = [1025.0, 1025.0]
        >>> coating_densities = [
        ...     [1500, 900, 900, 650, 900],
        ...     [1500, 900, 900, 650, 900]
        ... ]
        >>> pipe = Pipe(
        ...     outer_diameter=outer_diameter,
        ...     wall_thickness=wall_thickness,
        ...     coating_thicknesses=coating_thicknesses,
        ...     water_density=water_density,
        ...     steel_density=steel_density,
        ...     content_density=content_density,
        ...     coating_densities=coating_densities,
        ... )
        >>> pipe.specific_mass_ratio()
        array([1.78291962, 1.41489701])
        """
        return self.specific_mass() / self.water_density
