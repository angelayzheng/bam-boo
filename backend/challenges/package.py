"""Compatibility alias for :mod:`challenges.adapters.package`."""

import sys

from challenges.adapters import package as _package

sys.modules[__name__] = _package
