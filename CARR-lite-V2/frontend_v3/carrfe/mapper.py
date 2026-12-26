"""Tangram mapping with per-gene loss weights.

With unit weights and ``lambda_g2 = 0`` this is Tangram 1.0.3 ``Mapper`` in
cells mode (same initialisation, optimiser and density term); the unit test
checks the equality against the installed package.

    L = -lambda_g1 * sum_g w_g cos(G_g, Ghat_g) / sum_g w_g
        -lambda_g2 * mean_i cos(G_i, Ghat_i)
        + lambda_d * KL(d || dhat)

The weights multiply the per-gene cosine itself.  Multiplying the expression
columns instead would have no effect, because the cosine is scale-free.
"""
from __future__ import annotations

import numpy as np


def pick_device(name: str = "auto") -> str:
    import torch

    if name == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if name.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available")
    return name


def map_cells(S, G, weights=None, source_density=None, lambda_g1=1.0, lambda_g2=0.0, lambda_d=1.0,
              epochs=500, learning_rate=0.1, seed=0, device="auto"):
    """Return the (cell or type)-by-spot mapping matrix and the loss history.

    ``source_density`` switches to Tangram's clusters mode: each row of S is a
    type profile and its share of the reference replaces the 1/n_cells weight.
    """
    import torch
    from torch.nn.functional import cosine_similarity, softmax

    device = pick_device(device)
    S, G = np.asarray(S, np.float32), np.asarray(G, np.float32)
    if S.shape[1] != G.shape[1]:
        raise ValueError("S and G need the same genes")
    if not S.any(axis=0).all() or not G.any(axis=0).all():
        raise ValueError("All-zero training genes must be removed first")
    w = np.ones(S.shape[1]) if weights is None else np.asarray(weights, np.float64)
    if w.shape != (S.shape[1],) or not np.isfinite(w).all() or w.min() < 0 or w.sum() <= 0:
        raise ValueError("Invalid gene weights")
    unit = weights is None or np.allclose(w, w[0])

    def tensor(x):
        return torch.tensor(np.asarray(x), device=device, dtype=torch.float32)

    density = tensor(np.asarray(G, np.float64).sum(axis=1) / np.asarray(G, np.float64).sum())
    init = np.random.RandomState(seed).normal(0, 1, (S.shape[0], G.shape[0]))
    source = None
    if source_density is not None:
        source = np.asarray(source_density, np.float64)
        if source.shape != (S.shape[0],) or source.min() < 0 or not np.isclose(source.sum(), 1):
            raise ValueError("source_density must be a distribution over the rows of S")
        source = tensor(source)
    S_t, G_t, w_t = tensor(S), tensor(G), tensor(w / w.sum())
    M = torch.tensor(init, device=device, dtype=torch.float32, requires_grad=True)
    divergence = torch.nn.KLDivLoss(reduction="sum")
    optimizer = torch.optim.Adam([M], lr=learning_rate)
    history = []
    for epoch in range(epochs):
        p = softmax(M, dim=1)
        moved = p if source is None else p * source[:, None]
        predicted = torch.matmul(moved.t(), S_t)
        per_gene = cosine_similarity(predicted, G_t, dim=0)
        gene_term = per_gene.mean() if unit else (w_t * per_gene).sum()
        mass = p.sum(dim=0) / M.shape[0] if source is None else source @ p
        loss = -lambda_g1 * gene_term + lambda_d * divergence(torch.log(mass), density)
        if lambda_g2:
            loss = loss - lambda_g2 * cosine_similarity(predicted, G_t, dim=1).mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if epoch % 50 == 0 or epoch == epochs - 1:
            history.append((epoch, float(loss.detach()), float(gene_term.detach())))
    with torch.no_grad():
        mapping = softmax(M, dim=1).cpu().numpy()
    return mapping, history


def cell_type_proportions(mapping, cell_labels, cell_types) -> np.ndarray:
    labels = np.asarray(cell_labels)
    mass = np.stack([mapping[labels == t].sum(axis=0) for t in cell_types], axis=1)
    return mass / mass.sum(axis=1, keepdims=True)
