import numpy as np
import pytest

from roadprofile.errors import InvalidLengthError, InvalidParameterError
from roadprofile.grid import sample_grid


def test_grid_starts_at_zero_and_excludes_the_end():
    x, n = sample_grid(1.0, 0.25, 2)
    assert n == 4
    np.testing.assert_allclose(x, [0.0, 0.25, 0.5, 0.75])


def test_half_sample_rounds_up_like_matlab():
    assert sample_grid(2.5, 1.0, 2)[1] == 3  # Python round(2.5) would give 2


def test_too_short():
    with pytest.raises(InvalidLengthError):
        sample_grid(1.0, 0.5, 4)


@pytest.mark.parametrize("length, dx", [(0, 0.1), (-1, 0.1), (1, 0), (np.inf, 0.1), (1, np.nan)])
def test_invalid_arguments(length, dx):
    with pytest.raises(InvalidParameterError):
        sample_grid(length, dx, 2)