"""Compatibility alias for :mod:`challenges.adapters.serialization`."""

import sys

from challenges.adapters import serialization as _serialization

sys.modules[__name__] = _serialization
