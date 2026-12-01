"""Regular 2D grid over the vein long section, split into SGS panels and mining levels."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import GridConfig


@dataclass
class Grid:
    """Node-centred grid. Node (i, k) sits at x = (i + 0.5) * dx, z = (k + 0.5) * dx.

    ``z`` is depth below the top of the modelled vein (it grows downward). Nodes are stored
    in a flat array with index ``k * nx + i`` (row = depth, column = strike).
    """

    cfg: GridConfig

    def __post_init__(self) -> None:
        c = self.cfg
        if c.nx % c.panel_nx or c.nz % c.panel_nz:
            raise ValueError("Grid size must be a whole number of panels.")
        nodes_per_level = c.level_spacing / c.node_spacing
        if abs(nodes_per_level - round(nodes_per_level)) > 1e-9:
            raise ValueError("Level spacing must be a whole number of nodes.")
        self.nodes_per_level = int(round(nodes_per_level))
        ii, kk = np.meshgrid(np.arange(c.nx), np.arange(c.nz))
        self.i = ii.ravel()
        self.k = kk.ravel()
        self.x = (self.i + 0.5) * c.node_spacing
        self.z = (self.k + 0.5) * c.node_spacing
        self.xy = np.column_stack([self.x, self.z])
        self.n_panels_x = c.nx // c.panel_nx
        self.n_panels_z = c.nz // c.panel_nz
        self.panel_id = (self.k // c.panel_nz) * self.n_panels_x + (self.i // c.panel_nx)
        self.level = self.k // self.nodes_per_level

    @property
    def n_nodes(self) -> int:
        return self.cfg.nx * self.cfg.nz

    @property
    def n_panels(self) -> int:
        return self.n_panels_x * self.n_panels_z

    @property
    def n_levels(self) -> int:
        return self.cfg.nz // self.nodes_per_level

    def panel_nodes(self, panel: int) -> np.ndarray:
        """Flat indices of the nodes in one panel."""
        return np.flatnonzero(self.panel_id == panel)

    def panel_bounds(self, panel: int) -> tuple[float, float, float, float]:
        """(xmin, xmax, zmin, zmax) of a panel's extent in metres."""
        c = self.cfg
        px, pz = panel % self.n_panels_x, panel // self.n_panels_x
        dx = c.node_spacing
        return (px * c.panel_nx * dx, (px + 1) * c.panel_nx * dx,
                pz * c.panel_nz * dx, (pz + 1) * c.panel_nz * dx)

    def node_at(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Flat index of the node containing each point."""
        c = self.cfg
        i = np.clip((np.asarray(x) / c.node_spacing).astype(int), 0, c.nx - 1)
        k = np.clip((np.asarray(z) / c.node_spacing).astype(int), 0, c.nz - 1)
        return k * c.nx + i

    def to_image(self, values: np.ndarray) -> np.ndarray:
        """Reshape a flat node array to (nz, nx) for plotting."""
        return np.asarray(values).reshape(self.cfg.nz, self.cfg.nx)
