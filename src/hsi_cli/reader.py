"""BIL/HDR hyperspectral image reader for PSI PlantScreen XY format."""

from pathlib import Path
from dataclasses import dataclass
import numpy as np

from .utils import validate_hdr_path, get_bil_path, CoordinateError, HSIError


@dataclass
class SpectrumResult:
    """Result of spectrum extraction."""
    x: int
    y: int
    values: np.ndarray  # Shape (n_bands,)
    wavelengths: list[float]
    calibrated: bool = False


class HSIReader:
    """
    Reader for PSI hyperspectral BIL/HDR file pairs.

    Uses memory-mapped access for efficient large file handling.
    PSI format is a custom format, not standard ENVI.
    """

    def __init__(self, hdr_path: str | Path):
        """
        Initialize reader with HDR file path.

        Args:
            hdr_path: Path to .hdr header file

        Raises:
            FileNotFoundError: If HDR or BIL file not found
            HSIError: If file format invalid
        """
        self.hdr_path = validate_hdr_path(Path(hdr_path))
        self.bil_path = get_bil_path(self.hdr_path)
        self._metadata = None
        self._img = None
        self._wavelengths = None

    def _parse_header(self) -> dict:
        """Parse PSI custom HDR format."""
        metadata = {}
        wavelengths = []
        in_wavelengths = False

        with open(self.hdr_path, 'r') as f:
            for line in f:
                line = line.strip()

                # Handle WAVELENGTHS section
                if line == 'WAVELENGTHS':
                    in_wavelengths = True
                    continue
                if line == 'WAVELENGTHS_END':
                    in_wavelengths = False
                    continue

                if in_wavelengths:
                    try:
                        wavelengths.append(float(line))
                    except ValueError:
                        pass
                else:
                    # Parse key-value pairs
                    if ' ' in line:
                        parts = line.split(None, 1)
                        if len(parts) == 2:
                            key, value = parts
                            metadata[key] = value

        metadata['wavelengths'] = wavelengths
        return metadata

    @property
    def metadata(self) -> dict:
        """Return parsed metadata from HDR file."""
        if self._metadata is None:
            self._metadata = self._parse_header()
        return self._metadata

    @property
    def shape(self) -> tuple[int, int, int]:
        """Return image shape as (rows, cols, bands)."""
        meta = self.metadata
        rows = int(meta.get('NROWS', 0))
        cols = int(meta.get('NCOLS', 0))
        bands = int(meta.get('NBANDS', 0))
        return (rows, cols, bands)

    @property
    def wavelengths(self) -> list[float]:
        """Return wavelength values from metadata."""
        if self._wavelengths is None:
            self._wavelengths = self.metadata.get('wavelengths', [])
        return self._wavelengths

    @property
    def img(self):
        """
        Lazy-load memory-mapped image data.

        Returns a memory-mapped numpy array with shape (rows, cols, bands).
        PSI uses 12-bit data stored in 16-bit (uint16).
        """
        if self._img is None:
            rows, cols, bands = self.shape
            nbits = int(self.metadata.get('NBITS', 16))

            # PSI uses 12-bit data stored in uint16
            dtype = np.uint16

            # BIL format: Band Interleaved by Line
            # Data layout: [row0_band0, row0_band1, ..., row0_band479, row1_band0, ...]
            # Shape should be (rows, bands, cols) for BIL, then we'll transpose
            mmap_shape = (rows, bands, cols)

            # Memory-map the BIL file
            data = np.memmap(
                str(self.bil_path),
                dtype=dtype,
                mode='r',
                shape=mmap_shape
            )

            # Transpose to (rows, cols, bands) for easier access
            self._img = np.transpose(data, (0, 2, 1))

        return self._img

    def get_spectrum(
        self,
        x: int,
        y: int,
        calibrate: bool = False,
        calibrator: 'Calibrator | None' = None
    ) -> SpectrumResult:
        """
        Extract spectral signature at pixel (x, y).

        Args:
            x: Column coordinate (0-indexed)
            y: Row coordinate (0-indexed)
            calibrate: Whether to apply calibration
            calibrator: Optional calibrator instance (auto-detected if None)

        Returns:
            SpectrumResult with coordinates, values, and wavelengths

        Raises:
            CoordinateError: If coordinates out of bounds
        """
        rows, cols, bands = self.shape

        if not (0 <= x < cols and 0 <= y < rows):
            raise CoordinateError(
                f"Coordinates ({x}, {y}) out of bounds. "
                f"Image size: {cols}x{rows} (width x height)"
            )

        # Extract all bands at this pixel
        # img shape is (rows, cols, bands)
        values = np.array(self.img[y, x, :]).flatten()

        calibrated = False

        # Apply calibration if requested
        if calibrate:
            if calibrator is None:
                # Import here to avoid circular dependency
                from .calibration import Calibrator
                calibrator = Calibrator.from_data_file(self.hdr_path)

            if calibrator and calibrator.is_available:
                values = calibrator.calibrate_spectrum(values, x, y)
                calibrated = True
            else:
                import warnings
                warnings.warn(
                    "Calibration requested but no calibration file found. "
                    f"Expected: {self.hdr_path.stem}_calibFrame.hdr"
                )

        return SpectrumResult(
            x=x,
            y=y,
            values=values,
            wavelengths=self.wavelengths,
            calibrated=calibrated
        )

    def get_spectra_batch(
        self, coords: list[tuple[int, int]]
    ) -> list[SpectrumResult]:
        """
        Extract spectra for multiple pixels.

        Args:
            coords: List of (x, y) coordinate tuples

        Returns:
            List of SpectrumResult objects
        """
        return [self.get_spectrum(x, y) for x, y in coords]

    def get_band(
        self,
        band_index: int | None = None,
        wavelength: float | None = None,
        calibrate: bool = False,
        calibrator: 'Calibrator | None' = None
    ) -> tuple[np.ndarray, float, bool]:
        """
        Extract 2D spatial image for a single spectral band.

        Args:
            band_index: Band index (0-indexed). Mutually exclusive with wavelength.
            wavelength: Target wavelength in nm (finds closest match). Mutually exclusive with band_index.
            calibrate: Whether to apply calibration
            calibrator: Optional calibrator instance (auto-detected if None)

        Returns:
            Tuple of (band_data, actual_wavelength, calibrated)
            - band_data: 2D numpy array with shape (rows, cols)
            - actual_wavelength: Wavelength of the extracted band
            - calibrated: Whether calibration was applied

        Raises:
            ValueError: If neither or both band_index and wavelength are provided
            HSIError: If band index out of bounds
        """
        rows, cols, bands = self.shape

        # Validate exactly one parameter provided
        if (band_index is None) == (wavelength is None):
            raise ValueError(
                "Must specify exactly one of 'band_index' or 'wavelength'"
            )

        # Resolve wavelength to band index if needed
        if wavelength is not None:
            # Find closest wavelength
            wavelengths_array = np.array(self.wavelengths)
            idx = np.argmin(np.abs(wavelengths_array - wavelength))
            band_index = int(idx)

        # Validate band index bounds
        if not (0 <= band_index < bands):
            raise HSIError(
                f"Band index {band_index} out of bounds. "
                f"Valid range: 0-{bands-1}"
            )

        # Extract band data (all spatial pixels at this band)
        # img shape is (rows, cols, bands)
        band_data = np.array(self.img[:, :, band_index])

        actual_wavelength = self.wavelengths[band_index]
        calibrated = False

        # Apply calibration if requested
        if calibrate:
            if calibrator is None:
                # Import here to avoid circular dependency
                from .calibration import Calibrator
                calibrator = Calibrator.from_data_file(self.hdr_path)

            if calibrator and calibrator.is_available:
                # Calibrate entire band
                calib_band = np.array(calibrator.calib_img[:, :, band_index])
                # Avoid division by zero
                with np.errstate(divide='ignore', invalid='ignore'):
                    band_data = band_data.astype(np.float64) / calib_band
                    band_data = np.where(np.isfinite(band_data), band_data, 0)
                calibrated = True
            else:
                import warnings
                warnings.warn(
                    "Calibration requested but no calibration file found. "
                    f"Expected: {self.hdr_path.stem}_calibFrame.hdr"
                )

        return band_data, actual_wavelength, calibrated

    def __repr__(self) -> str:
        """String representation of reader."""
        rows, cols, bands = self.shape
        return (
            f"HSIReader(file='{self.hdr_path.name}', "
            f"shape=({rows}, {cols}, {bands}))"
        )
