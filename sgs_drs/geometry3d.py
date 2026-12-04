"""3D placement of the vein long section and of the samples, for visualisation.

The simulation itself is 2D: Ref04 represents a narrow vein by its plane, so the SGS runs in
the long section (x along strike, z depth). In 3D the vein is a thin sheet dipping
``vein_dip_deg`` toward +y with gentle undulations:

    y_vein(x, z) = z / tan(dip) + A * (sum of a few incommensurate sine waves in x and z)

Each hard datum is a workface sample, so it is a point on that sheet (no long drillhole).

Coordinates: x along strike, y across strike (horizontal), elevation = -depth (0 = surface).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Geometry3DConfig


def vein_y(x: np.ndarray, z: np.ndarray, cfg: Geometry3DConfig) -> np.ndarray:
    """Horizontal across-strike position of the vein at strike x and depth z."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    lam, amp = cfg.undulation_wavelength, cfg.undulation_amplitude
    # Several incommensurate waves give an irregular, natural-looking undulation
    wave = (0.55 * np.sin(2 * np.pi * x / lam + 0.3) + 0.3 * np.sin(2 * np.pi * x / (0.41 * lam) + 1.7)
            + 0.15 * np.sin(2 * np.pi * x / (0.17 * lam) + 4.1)
            + 0.5 * np.sin(2 * np.pi * z / (1.3 * lam)) + 0.25 * np.sin(2 * np.pi * (x + z) / (0.63 * lam)))
    return z / np.tan(np.deg2rad(cfg.vein_dip_deg)) + amp * wave


def place_hard_data(hard: pd.DataFrame, cfg: Geometry3DConfig) -> pd.DataFrame:
    """The workface samples as points on the 3D vein sheet: columns x, y, elev, nacn."""
    df = hard.copy()
    df["y"] = vein_y(df.x, df.z, cfg)
    df["elev"] = -df.z
    return df[["x", "y", "elev", "nacn"]]
