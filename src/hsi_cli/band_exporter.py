"""Band image export with optional coordinate grid overlay."""

from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Headless backend for non-GUI rendering
import matplotlib.pyplot as plt


class BandExporter:
    """
    Export single hyperspectral band as greyscale image with optional grid overlay.

    Provides professional visualization with:
    - Auto-detected grid spacing and color based on image characteristics
    - Percentile normalization for optimal contrast
    - Colorbar showing intensity scale
    - Support for calibrated reflectance data
    """

    def __init__(
        self,
        band_data: np.ndarray,
        wavelength: float,
        band_index: int,
        calibrated: bool = False
    ):
        """
        Initialize band exporter.

        Args:
            band_data: 2D numpy array with shape (rows, cols)
            wavelength: Wavelength of this band in nm
            band_index: Index of this band (0-indexed)
            calibrated: Whether data represents calibrated reflectance

        Raises:
            ValueError: If band_data is not 2D
        """
        if band_data.ndim != 2:
            raise ValueError(
                f"Expected 2D band data, got shape {band_data.shape}"
            )

        self.band_data = band_data
        self.wavelength = wavelength
        self.band_index = band_index
        self.calibrated = calibrated
        self.rows, self.cols = band_data.shape

    def _auto_grid_spacing(self) -> int:
        """
        Calculate optimal grid spacing based on image dimensions.

        Targets ~8-10 grid divisions on the image.

        Returns:
            Grid spacing in pixels (25, 50, 100, or 150)
        """
        # Target ~10 divisions on shortest dimension
        min_dim = min(self.rows, self.cols)
        ideal_spacing = min_dim / 10

        # Round to nice values
        if ideal_spacing <= 35:
            return 25
        elif ideal_spacing <= 75:
            return 50
        elif ideal_spacing <= 125:
            return 100
        else:
            return 150

    def _auto_grid_color(self, normalized_data: np.ndarray) -> str:
        """
        Auto-detect optimal grid color based on image brightness.

        Args:
            normalized_data: Normalized band data (0-1 range)

        Returns:
            Grid color name ('cyan', 'yellow', or 'black')
        """
        mean_brightness = np.mean(normalized_data)

        if mean_brightness < 0.3:
            return 'cyan'  # Bright color for dark images
        elif mean_brightness > 0.7:
            return 'black'  # Dark color for bright images
        else:
            return 'yellow'  # High contrast for medium brightness

    def _normalize(
        self,
        data: np.ndarray,
        method: str = 'percentile',
        percentile_low: float = 2.0,
        percentile_high: float = 98.0
    ) -> np.ndarray:
        """
        Normalize band data to 0-1 range for visualization.

        Args:
            data: Input band data
            method: Normalization method ('percentile', 'minmax', or 'none')
            percentile_low: Lower percentile for clipping (percentile method)
            percentile_high: Upper percentile for clipping (percentile method)

        Returns:
            Normalized data in 0-1 range (or original for 'none')
        """
        if method == 'none':
            return data.astype(np.float64)

        elif method == 'percentile':
            # Clip to percentile range for robust normalization
            low = np.percentile(data, percentile_low)
            high = np.percentile(data, percentile_high)

            # Handle edge case: all values the same
            if high == low:
                return np.zeros_like(data, dtype=np.float64)

            clipped = np.clip(data, low, high)
            normalized = (clipped - low) / (high - low)
            return normalized

        elif method == 'minmax':
            # Scale full range to 0-1
            min_val = np.min(data)
            max_val = np.max(data)

            # Handle edge case: all values the same
            if max_val == min_val:
                return np.zeros_like(data, dtype=np.float64)

            normalized = (data - min_val) / (max_val - min_val)
            return normalized

        else:
            raise ValueError(f"Unknown normalization method: {method}")

    def export(
        self,
        output_path: str | Path,
        grid: bool = True,
        grid_spacing: int | None = None,
        grid_color: str = 'auto',
        grid_alpha: float = 0.7,
        normalize: str = 'percentile',
        colorbar: bool = True,
        dpi: int = 150
    ) -> None:
        """
        Export band as PNG/SVG/PDF with optional grid overlay.

        Args:
            output_path: Output file path (extension determines format)
            grid: Whether to show coordinate grid overlay
            grid_spacing: Grid line spacing in pixels (None = auto-detect)
            grid_color: Grid color ('auto', 'cyan', 'yellow', 'white', 'black')
            grid_alpha: Grid line transparency (0.0-1.0)
            normalize: Normalization method ('percentile', 'minmax', 'none')
            colorbar: Whether to show intensity colorbar
            dpi: Dots per inch for raster formats

        Returns:
            None (saves file to output_path)
        """
        output_path = Path(output_path)

        # Normalize data for visualization
        normalized_data = self._normalize(self.band_data, method=normalize)

        # Auto-detect grid parameters if needed
        if grid:
            if grid_spacing is None:
                grid_spacing = self._auto_grid_spacing()

            if grid_color == 'auto':
                grid_color = self._auto_grid_color(normalized_data)

        # Create figure with appropriate aspect ratio
        aspect_ratio = self.cols / self.rows
        fig_height = 10
        fig_width = fig_height * aspect_ratio

        fig, ax = plt.subplots(figsize=(fig_width, fig_height), dpi=dpi)

        # Display band as greyscale image
        im = ax.imshow(
            normalized_data,
            cmap='gray',
            origin='upper',
            extent=[0, self.cols, self.rows, 0],
            aspect='equal'
        )

        # Add grid overlay if requested
        if grid:
            # Set tick positions
            x_ticks = np.arange(0, self.cols, grid_spacing)
            y_ticks = np.arange(0, self.rows, grid_spacing)

            ax.set_xticks(x_ticks)
            ax.set_yticks(y_ticks)

            # Enable grid with styling
            ax.grid(
                True,
                color=grid_color,
                linewidth=0.5,
                alpha=grid_alpha,
                linestyle='-'
            )

        # Labels and title
        ax.set_xlabel('X (Column)', fontsize=12, fontweight='bold')
        ax.set_ylabel('Y (Row)', fontsize=12, fontweight='bold')

        # Title with band info
        title = f'Band {self.band_index} @ {self.wavelength:.2f} nm'
        if self.calibrated:
            title += ' (Calibrated)'
        ax.set_title(title, fontsize=14, fontweight='bold', pad=15)

        # Add colorbar if requested
        if colorbar:
            cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

            if self.calibrated:
                cbar.set_label('Reflectance', fontsize=11)
            else:
                cbar.set_label('Normalized Intensity', fontsize=11)

        # Styling
        ax.tick_params(labelsize=10)

        # Save figure
        plt.tight_layout()
        plt.savefig(str(output_path), dpi=dpi, bbox_inches='tight')
        plt.close(fig)
