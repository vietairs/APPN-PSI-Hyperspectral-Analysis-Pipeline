"""Hyperspectral Image Analysis CLI for PSI PlantScreen XY BIL format."""

from .reader import HSIReader, SpectrumResult
from .utils import HSIError, CoordinateError, FileNotFoundError
from .calibration import Calibrator
from .plotter import plot_spectrum, plot_spectra
from .band_exporter import BandExporter

__version__ = "0.1.0"
__all__ = [
    'HSIReader',
    'SpectrumResult',
    'Calibrator',
    'BandExporter',
    'HSIError',
    'CoordinateError',
    'FileNotFoundError',
    'plot_spectrum',
    'plot_spectra'
]
