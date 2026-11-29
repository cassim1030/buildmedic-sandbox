"""Pytest configuration for BuildMedic tests.

The repository's sandbox demo tests are deliberately excluded: they assert a
known-broken demo behavior and are not BuildMedic tests.
"""
collect_ignore = ["../sandbox/test_test_app.py"]
