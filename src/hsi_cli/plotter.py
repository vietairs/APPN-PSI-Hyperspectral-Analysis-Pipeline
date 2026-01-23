"""Matplotlib-based spectral signature plotting."""

from pathlib import Path
from typing import Sequence
import matplotlib
matplotlib.use('Agg')  # Headless backend
import matplotlib.pyplot as plt
import numpy as np

from .reader import SpectrumResult


def plot_spectra(
    spectra: Sequence[SpectrumResult],
    output_path: str | Path,
    title: str | None = None,
    figsize: tuple[float, float] = (10, 6),
    dpi: int = 300
) -> None:
    """
    Plot spectral signatures and save to file.

    Args:
        spectra: List of SpectrumResult objects to plot
        output_path: Output file path (PNG, SVG, or PDF)
        title: Optional plot title
        figsize: Figure size in inches (width, height)
        dpi: Dots per inch for raster formats
    """
    fig, ax = plt.subplots(figsize=figsize, dpi=dpi if Path(output_path).suffix == '.png' else 100)

    # Plot each spectrum
    for i, spectrum in enumerate(spectra):
        label = f"({spectrum.x}, {spectrum.y})"
        if spectrum.calibrated:
            label += " [calib]"

        ax.plot(
            spectrum.wavelengths,
            spectrum.values,
            label=label,
            linewidth=1.5,
            alpha=0.8
        )

    # Styling
    ax.set_xlabel('Wavelength (nm)', fontsize=12)

    if spectra and spectra[0].calibrated:
        ax.set_ylabel('Reflectance', fontsize=12)
    else:
        ax.set_ylabel('Intensity (DN)', fontsize=12)

    if title:
        ax.set_title(title, fontsize=14, fontweight='bold')
    else:
        calib_str = " (Calibrated)" if spectra and spectra[0].calibrated else ""
        ax.set_title(f'Spectral Signature{calib_str}', fontsize=14, fontweight='bold')

    ax.grid(True, alpha=0.3, linestyle='--')
    ax.legend(loc='best', fontsize=10)

    # Tight layout
    fig.tight_layout()

    # Save
    output_path = Path(output_path)
    fig.savefig(str(output_path), dpi=dpi, bbox_inches='tight')
    plt.close(fig)


def plot_spectrum(
    spectrum: SpectrumResult,
    output_path: str | Path,
    title: str | None = None,
    figsize: tuple[float, float] = (10, 6),
    dpi: int = 300
) -> None:
    """
    Plot single spectral signature.

    Convenience wrapper around plot_spectra for single spectrum.
    """
    plot_spectra([spectrum], output_path, title, figsize, dpi)
