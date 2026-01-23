"""Calibration support for hyperspectral images using reference frames."""

from pathlib import Path
import numpy as np

from .utils import find_calibration_file


class Calibrator:
    """
    Handles spectral calibration using PSI calibration frames.

    Calibration normalizes raw reflectance values using white reference frames.
    """

    def __init__(self, calib_hdr_path: Path | str | None = None):
        """
        Initialize calibrator with calibration frame file.

        Args:
            calib_hdr_path: Path to calibration HDR file, or None
        """
        self._calib_reader = None
        self._calib_path = None

        if calib_hdr_path:
            self._calib_path = Path(calib_hdr_path)

    @classmethod
    def from_data_file(cls, data_hdr_path: Path | str) -> 'Calibrator | None':
        """
        Create calibrator by auto-detecting calibration file.

        Args:
            data_hdr_path: Path to data HDR file

        Returns:
            Calibrator instance if calib file found, None otherwise
        """
        calib_path = find_calibration_file(Path(data_hdr_path))
        if calib_path:
            return cls(calib_path)
        return None

    @property
    def is_available(self) -> bool:
        """Check if calibration file is available."""
        return self._calib_path is not None and self._calib_path.exists()

    @property
    def calib_reader(self):
        """
        Lazy-load calibration frame reader.

        Imports HSIReader here to avoid circular dependency.
        """
        if self._calib_reader is None and self._calib_path:
            # Import here to avoid circular dependency
            from .reader import HSIReader
            self._calib_reader = HSIReader(self._calib_path)
        return self._calib_reader

    def calibrate_spectrum(
        self,
        raw_values: np.ndarray,
        x: int,
        y: int,
        epsilon: float = 1e-6
    ) -> np.ndarray:
        """
        Apply calibration to raw spectrum.

        Calibration formula: calibrated = raw / calib_reference
        Result is clipped to valid reflectance range [0.0, 1.0].

        Args:
            raw_values: Raw spectrum values (n_bands,)
            x: Column coordinate for calibration lookup
            y: Row coordinate for calibration lookup
            epsilon: Small value to prevent division by zero

        Returns:
            Calibrated reflectance values in [0.0, 1.0] range

        Raises:
            ValueError: If calibration file not available
        """
        if not self.is_available:
            raise ValueError("Calibration file not available")

        # Get calibration spectrum at same pixel
        calib_spectrum = self.calib_reader.get_spectrum(x, y)
        calib_values = calib_spectrum.values.astype(np.float64)

        # Prevent division by zero
        calib_values = np.where(
            calib_values < epsilon,
            epsilon,
            calib_values
        )

        # Simple division calibration
        calibrated = raw_values.astype(np.float64) / calib_values

        # Clip to valid reflectance range
        return np.clip(calibrated, 0.0, 1.0)

    def calibrate_batch(
        self,
        raw_spectra: list[tuple[np.ndarray, int, int]]
    ) -> list[np.ndarray]:
        """
        Calibrate multiple spectra.

        Args:
            raw_spectra: List of (values, x, y) tuples

        Returns:
            List of calibrated value arrays
        """
        return [
            self.calibrate_spectrum(values, x, y)
            for values, x, y in raw_spectra
        ]

    def __repr__(self) -> str:
        """String representation of calibrator."""
        if self.is_available:
            return f"Calibrator(file='{self._calib_path.name}')"
        return "Calibrator(unavailable)"
