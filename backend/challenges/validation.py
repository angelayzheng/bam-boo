"""Compatibility alias for :mod:`challenges.adapters.validation`."""

import sys

from challenges.adapters import validation as _validation

sys.modules[__name__] = _validation
