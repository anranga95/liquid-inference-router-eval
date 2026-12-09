# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to/from ITRS and the observed
frames AltAz and HADec. These transformations stay entirely within the ITRS and
do not include aberration corrections.
"""

import numpy as np

from astropy import units as u
from astropy.coordinates.baseframe import frame_transform_graph
from astropy.coordinates.matrix_utilities import (
    matrix_transpose,
    rotation_matrix,
)
from astropy.coordinates.transformations import (
    FunctionTransformWithFiniteDifference,
)

from .altaz import AltAz
from .hadec import HADec
from .itrs import ITRS
from .utils import PIOVER2


def itrs_to_observed_mat(observed_frame):
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix.
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed.
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))
    else:
        # Form ITRS to HADec matrix. HADec frame is left handed.
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        mat = minus_y @ rotation_matrix(elong, 'z', unit=u.radian)

    return mat


@frame_transform_graph.transform(
    FunctionTransformWithFiniteDifference, ITRS, AltAz
)
@frame_transform_graph.transform(
    FunctionTransformWithFiniteDifference, ITRS, HADec
)
def itrs_to_observed(itrs_coo, observed_frame):
    # Trying to synchronize the obstimes here makes no sense. In fact, it is a
    # real gotcha as doing an ITRS->ITRS transform references ITRS coordinates,
    # which should be tied to the Earth, to the SSB. Instead, we treat ITRS
    # coordinates as time invariant here.

    itrs_repr = itrs_coo.cartesian
    if itrs_repr.xyz.unit.is_equivalent(u.m):
        # Form the topocentric ITRS position. Direction-only coordinates are
        # left as dimensionless vectors and only need to be rotated.
        itrs_repr = (
            itrs_repr - observed_frame.location.get_itrs().cartesian
        )
    rep = itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(
    FunctionTransformWithFiniteDifference, AltAz, ITRS
)
@frame_transform_graph.transform(
    FunctionTransformWithFiniteDifference, HADec, ITRS
)
def observed_to_itrs(observed_coo, itrs_frame):
    # Form the topocentric ITRS position or direction.
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo))
    )
    if topocentric_itrs_repr.xyz.unit.is_equivalent(u.m):
        # Form the geocentric ITRS position. Direction-only coordinates are
        # left as dimensionless vectors without an observer-location offset.
        rep = (
            topocentric_itrs_repr
            + observed_coo.location.get_itrs().cartesian
        )
    else:
        rep = topocentric_itrs_repr
    return itrs_frame.realize_frame(rep)
