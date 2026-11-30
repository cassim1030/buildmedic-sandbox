"""Unittest discovery entry point for the BuildMedic-only suite."""
try:
    from .run_unittest import BuildMedicTests
except ImportError:  # `python -m unittest discover -s tests` without `-t .`
    from run_unittest import BuildMedicTests

__all__ = ["BuildMedicTests"]
