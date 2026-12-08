# -*- coding: utf-8 -*-
"""2D affine matrices used by the SVG scene graph."""
from __future__ import annotations

import math
from typing import Iterable, Sequence

Matrix = tuple[float, float, float, float, float, float]
Point = tuple[float, float]

IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _clean(values: Iterable[float]) -> Matrix:
    return tuple(float(x) for x in values)  # type: ignore[return-value]


def identity() -> Matrix:
    return IDENTITY


def translate(tx: float, ty: float) -> Matrix:
    return (1.0, 0.0, 0.0, 1.0, float(tx), float(ty))


def scale(sx: float, sy: float | None = None) -> Matrix:
    return (float(sx), 0.0, 0.0, float(sx if sy is None else sy), 0.0, 0.0)


def rotate(theta: float) -> Matrix:
    """Rotate by radians."""
    c = math.cos(float(theta))
    s = math.sin(float(theta))
    return (c, s, -s, c, 0.0, 0.0)


def _multiply(left: Matrix, right: Matrix) -> Matrix:
    """Return ``left @ right`` (right applies first, then left)."""
    a, b, c, d, e, f = left
    g, h, i, j, k, l = right
    return (
        a * g + c * h,
        b * g + d * h,
        a * i + c * j,
        b * i + d * j,
        a * k + c * l + e,
        b * k + d * l + f,
    )


def compose(*matrices: Matrix) -> Matrix:
    """Compose affine matrices in application order.

    ``compose(A, B)`` applies A first, then B (``B @ A`` in column-vector
    notation). Parent-to-child composition is ``compose(local, parent)``.
    """
    out = IDENTITY
    for mat in matrices:
        out = _multiply(mat, out)
    return out


def around(origin: Point, mat: Matrix) -> Matrix:
    """Apply a transform around a pivot point."""
    ox, oy = origin
    return compose(translate(-ox, -oy), mat, translate(ox, oy))


def apply(mat: Matrix, point: Point) -> Point:
    a, b, c, d, e, f = mat
    x, y = point
    return (a * x + c * y + e, b * x + d * y + f)


def invert(mat: Matrix) -> Matrix:
    a, b, c, d, e, f = mat
    det = a * d - b * c
    if abs(det) < 1e-12:
        raise ValueError("matrix is singular")
    ia = d / det
    ib = -b / det
    ic = -c / det
    id_ = a / det
    ie = -(ia * e + ic * f)
    if_ = -(ib * e + id_ * f)
    return (ia, ib, ic, id_, ie, if_)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def interpolate(a: Matrix, b: Matrix, t: float) -> Matrix:
    t = max(0.0, min(1.0, float(t)))
    return tuple(lerp(x, y, t) for x, y in zip(a, b))  # type: ignore[return-value]


def finite(mat: Matrix) -> bool:
    return all(math.isfinite(x) for x in mat)


def svg(mat: Matrix) -> str:
    return "matrix({:.6f} {:.6f} {:.6f} {:.6f} {:.6f} {:.6f})".format(*mat)


def is_identity(mat: Matrix, eps: float = 1e-9) -> bool:
    return all(abs(x - y) <= eps for x, y in zip(mat, IDENTITY))


def translate_path(mat: Matrix, path: Sequence[Point]) -> list[Point]:
    return [apply(mat, p) for p in path]
