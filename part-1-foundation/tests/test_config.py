"""
PHASE 3 tests: the app must refuse to start in production with a
placeholder SECRET_KEY / JWT_SECRET_KEY still in place.
"""

import pytest

from backend.core.config import DevelopmentConfig, TestingConfig, ProductionConfig, validate_config


def test_validate_config_raises_for_production_with_default_secret():
    with pytest.raises(RuntimeError):
        validate_config(ProductionConfig)


def test_validate_config_allows_development():
    validate_config(DevelopmentConfig)  # should not raise


def test_validate_config_allows_testing():
    validate_config(TestingConfig)  # should not raise
