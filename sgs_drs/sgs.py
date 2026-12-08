"""Sequential Gaussian Simulation of NaCN consumption on the vein, panel by panel.

One realization:
  1. Shuffle the panel order (Fisher-Yates).
  2. For each panel:
       a. Conditioning data = hard data within the search radius of the panel, plus the
          already simulated nodes of neighbouring panels inside a border strip.
       b. Shuffle the panel's unsampled nodes (Fisher-Yates): the random path.
       c. Add the conditioning data to an ExpandingCholeskySK, then walk the path: krige
          (SK, mean 0), draw from N(mu, sigma^2), append the node to the factor.
  3. Back-transform the normal scores to kg/t.

Simple Kriging works on residuals from a known mean. With ``SGSConfig.zone_means`` the mean
is context-supported: each geological zone (oxide, supergene band, primary sulphide, split
by the interpreted paleo water table) gets its own declustered mean, so the simulated field
keeps the zoning instead of drifting to one global mean away from the data.

Only nodes inside the vein outline are simulated; nodes outside it stay NaN.

Hard data are moved to the centre of the node that contains them (data falling in the same
node are averaged). Those nodes keep the data value and are not simulated, so every
realization honours the hard data exactly.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import SGSConfig
from .grid import Grid
from .kriging import ExpandingCholeskySK
from .normal_score import NormalScoreTransform
from .random_utils import fisher_yates_shuffle, make_rng
from .variogram import NodeCovarianceTable, VariogramModel


@dataclass
class SGSInputs:
    """Everything a realization needs (built once and shared by all realizations)."""

    grid: Grid
    hard_nodes: np.ndarray          # node index of each (averaged) hard datum
    hard_scores: np.ndarray         # normal score of each hard datum
    transform: NormalScoreTransform
    vario: VariogramModel
    cfg: SGSConfig
    cov_table: NodeCovarianceTable
    active: np.ndarray              # bool per node: inside the vein (the simulation domain)
    node_mean: np.ndarray           # SK mean of each node in normal-score units
    stream: int = 0                 # random stream of a domain (0: the single-domain streams)


def prepare_inputs(grid: Grid, x: np.ndarray, z: np.ndarray, nacn: np.ndarray,
                   transform: NormalScoreTransform, vario: VariogramModel, cfg: SGSConfig,
                   active: np.ndarray | None = None, node_mean: np.ndarray | None = None) -> SGSInputs:
    """Move the hard data to node centres, averaging data that share a node.

    ``active`` marks the nodes inside the vein; only those are simulated (default: all).
    ``node_mean`` is the SK mean at each node (default: ``cfg.sk_mean`` everywhere). With
    zone means, ``vario`` should be the residual variogram (see ``zone_sk_means``).
    """
    nodes = grid.node_at(x, z)
    scores = transform.forward(nacn)
    uniq, inv = np.unique(nodes, return_inverse=True)
    avg = np.bincount(inv, weights=scores) / np.bincount(inv)
    table = NodeCovarianceTable(vario, grid.cfg.nx, grid.cfg.nz, grid.cfg.node_spacing)
    if active is None:
        active = np.ones(grid.n_nodes, bool)
    if node_mean is None:
        node_mean = np.full(grid.n_nodes, cfg.sk_mean)
    return SGSInputs(grid, uniq, avg, transform, vario, cfg, table, np.asarray(active, bool),
                     np.asarray(node_mean, float))


def zone_sk_means(zone_of_data: np.ndarray, scores: np.ndarray, weights: np.ndarray,
                  n_zones: int) -> tuple[np.ndarray, float]:
    """Context-supported SK means: the declustered mean normal score of each geological zone.

    Returns (mean per zone, residual variance). The residual variance is the variance left
    after removing the zone means; the variogram sill is rescaled to it, because SK then
    works on residuals y - m(zone).
    """
    w = np.asarray(weights, float) / np.sum(weights)
    means = np.zeros(n_zones)
    for zone in range(n_zones):
        sel = zone_of_data == zone
        means[zone] = np.sum(w[sel] * scores[sel]) / np.sum(w[sel]) if sel.any() else 0.0
    resid = scores - means[zone_of_data]
    return means, float(np.sum(w * resid ** 2))


def _distance_to_box(xy: np.ndarray, box: tuple[float, float, float, float]) -> np.ndarray:
    x0, x1, z0, z1 = box
    dx = np.maximum(np.maximum(x0 - xy[:, 0], 0), xy[:, 0] - x1)
    dz = np.maximum(np.maximum(z0 - xy[:, 1], 0), xy[:, 1] - z1)
    return np.hypot(dx, dz)


def simulate_panel(inp: SGSInputs, panel: int, scores: np.ndarray, is_hard: np.ndarray,
                   rng: np.random.Generator) -> int:
    """Simulate one panel in place in ``scores`` (normal scores). Returns the matrix size."""
    grid, cfg = inp.grid, inp.cfg
    box = grid.panel_bounds(panel)
    cx, cz = (box[0] + box[1]) / 2, (box[2] + box[3]) / 2

    # (a) hard data within the search radius, nearest to the panel centre first
    hard_xy = grid.xy[inp.hard_nodes]
    near = np.flatnonzero(_distance_to_box(hard_xy, box) <= cfg.search_radius)
    order = np.argsort(np.hypot(hard_xy[near, 0] - cx, hard_xy[near, 1] - cz))
    near = near[order][:cfg.max_hard_data]
    cond_nodes = [inp.hard_nodes[near]]

    #     neighbouring-panel nodes already simulated, inside the border strip
    outside = grid.panel_id != panel
    done = ~np.isnan(scores) & outside & ~is_hard
    border = np.flatnonzero(done & (_distance_to_box(grid.xy, box) <= cfg.border_width))
    if len(border) > cfg.max_border_nodes:
        border = fisher_yates_shuffle(border, rng)[:cfg.max_border_nodes]
    cond_nodes.append(border)
    cond_nodes = np.concatenate(cond_nodes)

    # (b) random path through the panel's unsampled nodes
    targets = grid.panel_nodes(panel)
    targets = targets[~is_hard[targets] & inp.active[targets]]
    if len(targets) == 0:
        return 0                     # panel lies entirely outside the vein
    path = fisher_yates_shuffle(targets, rng)

    # (c) expanding-Cholesky SK along the path (residuals from the SK mean)
    all_nodes = np.concatenate([cond_nodes, path])
    ii, kk = grid.i[all_nodes], grid.k[all_nodes]
    table = inp.cov_table
    sk = ExpandingCholeskySK(grid.xy[all_nodes], inp.vario,
                             covariance_row=lambda m: table.row(ii[m], kk[m], ii[m + 1:], kk[m + 1:]))
    mean = inp.node_mean
    for node in cond_nodes:
        sk.add_data(scores[node] - mean[node])
    for node in path:
        scores[node] = mean[node] + sk.add_simulated(rng)
    return len(all_nodes)


def simulate_realization(inp: SGSInputs, realization: int) -> np.ndarray:
    """One SGS realization of NaCN consumption (kg/t) at every grid node."""
    grid = inp.grid
    scores = np.full(grid.n_nodes, np.nan)
    is_hard = np.zeros(grid.n_nodes, bool)
    scores[inp.hard_nodes] = inp.hard_scores
    is_hard[inp.hard_nodes] = True

    extra = (inp.stream,) if inp.stream else ()          # independent streams per domain
    order_rng = make_rng(inp.cfg.master_seed, realization, 0, *extra)
    panel_order = fisher_yates_shuffle(np.arange(grid.n_panels), order_rng)
    for panel in panel_order:
        rng = make_rng(inp.cfg.master_seed, realization, 1 + int(panel), *extra)
        simulate_panel(inp, int(panel), scores, is_hard, rng)
    return inp.transform.back(scores)


def simulate_domains(inputs: list[SGSInputs], realization: int) -> np.ndarray:
    """One realization over several domains with hard boundaries: each domain is simulated
    with its own data, transform and random streams on its own nodes (``active``), then the
    domains are merged. Nodes in no domain stay NaN."""
    out = np.full(inputs[0].grid.n_nodes, np.nan)
    for inp in inputs:
        v = simulate_realization(inp, realization)
        out[inp.active] = v[inp.active]
    return out
