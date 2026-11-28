"""Parametrized question generators; importing this package registers them."""

from app.content.generators import fractions, ratio_algebra, whole_numbers

__all__ = ["fractions", "ratio_algebra", "whole_numbers"]
