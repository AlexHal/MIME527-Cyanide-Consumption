"""3D placement of the vein long section and of the drillholes, for visualisation.

The simulation itself is 2D: Ref04 represents a narrow vein by its plane, so the SGS runs in
the long section (x along strike, z depth). In 3D the vein is a thin sheet dipping
``vein_dip_deg`` toward +y with gentle undulations:

    y_vein(x, z) = z / tan(dip) + A * (sum of a few incommensurate sine waves in x and z)

Each hard datum is a point on that sheet:
  * exploration intercepts come from holes drilled from surface on the hanging-wall side,
    inclined at ``surface_hole_dip_deg``
  * infill intercepts come from fans drilled from a hanging-wall drill drive
  * drift samples are channel samples on the drift wall, so they have no drillhole

Coordinates: x along strike, y across strike (horizontal), elevation = -depth (0 = surface).
"""

from __future__ import annotations

from dataclasses import dataclass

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


@dataclass
class DrillData3D:
    """Hard data in 3D: one row per sample, with the hole collar where there is a hole."""

    table: pd.DataFrame   # columns: x, y, elev, nacn, campaign, collar_x, collar_y, collar_elev


def place_hard_data(hard: pd.DataFrame, cfg: Geometry3DConfig) -> DrillData3D:
    """Pierce points on the vein and the collars of the holes that reached them."""
    df = hard.copy()
    df["y"] = vein_y(df.x, df.z, cfg)
    df["elev"] = -df.z
    cx = np.full(len(df), np.nan)
    cy = np.full(len(df), np.nan)
    cz = np.full(len(df), np.nan)

    # Exploration: surface collars on the hanging-wall side, one hole per intercept
    ex = (df.campaign == "exploration").to_numpy()
    run = df.z[ex] / np.tan(np.deg2rad(cfg.surface_hole_dip_deg))
    cx[ex], cy[ex], cz[ex] = df.x[ex], df.y[ex] + run, 0.0

    # Infill: fans from a hanging-wall drill drive above the infill window
    inf = (df.campaign == "infill").to_numpy()
    if inf.any():
        top = df.z[inf].min()
        station_depth = max(top - cfg.station_above_window, 0.0)
        y_station = vein_y(df.x[inf].mean(), station_depth, cfg) + cfg.station_offset
        # one drill station per 60 m of drive, each hole from the nearest station
        stations = np.arange(df.x[inf].min(), df.x[inf].max() + 60, 60.0)
        nearest = stations[np.argmin(np.abs(df.x[inf].to_numpy()[:, None] - stations[None, :]), axis=1)]
        cx[inf], cy[inf], cz[inf] = nearest, y_station, -station_depth

    df["collar_x"], df["collar_y"], df["collar_elev"] = cx, cy, cz
    return DrillData3D(df[["x", "y", "elev", "nacn", "campaign", "collar_x", "collar_y", "collar_elev"]])
