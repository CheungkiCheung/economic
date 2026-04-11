"""Service package.

Keep this module import-light so unit tests can import individual services
without requiring every optional runtime dependency to be installed.
"""

__all__ = [
    "ab_test",
    "big_market",
    "feature_store",
    "metrics",
    "recommendation_tracking",
]
