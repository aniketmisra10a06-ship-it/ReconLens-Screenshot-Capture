from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from reconlens import dedupe
from reconlens.models import Result


def _write_gradient_png(path: Path, *, reverse: bool = False, noise: int = 0, size: int = 64) -> None:
    """A left-to-right brightness gradient, so the image actually has internal structure for a
    difference-hash to pick up on (a flat single-color image hashes identically regardless of its
    color, since dHash only encodes brightness *gradients* between neighbouring pixels).
    """
    row = np.linspace(0, 255, size, dtype=np.uint8)
    if reverse:
        row = row[::-1]
    if noise:
        row = np.clip(row.astype(int) + noise, 0, 255).astype(np.uint8)
    img = np.tile(row, (size, 1))
    img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    cv2.imwrite(str(path), img)


def test_compute_phash_identical_images_have_zero_distance(tmp_path):
    a = tmp_path / "a.png"
    b = tmp_path / "b.png"
    _write_gradient_png(a)
    _write_gradient_png(b)
    assert dedupe.compute_phash(a) == dedupe.compute_phash(b)


def test_compute_phash_very_different_images_differ(tmp_path):
    a = tmp_path / "a.png"
    b = tmp_path / "b.png"
    _write_gradient_png(a)
    _write_gradient_png(b, reverse=True)
    assert dedupe.hamming_distance(dedupe.compute_phash(a), dedupe.compute_phash(b)) > 0


def test_compute_phash_missing_file_returns_empty_string(tmp_path):
    assert dedupe.compute_phash(tmp_path / "does-not-exist.png") == ""


def test_hamming_distance_same_hash_is_zero():
    assert dedupe.hamming_distance("ff00ff00", "ff00ff00") == 0


def test_hamming_distance_mismatched_lengths_treated_as_max_distance():
    assert dedupe.hamming_distance("ff", "ffff") == dedupe.HASH_SIZE * dedupe.HASH_SIZE
    assert dedupe.hamming_distance("", "ff") == dedupe.HASH_SIZE * dedupe.HASH_SIZE


def test_hamming_distance_counts_differing_bits():
    assert dedupe.hamming_distance("00", "ff") == 8
    assert dedupe.hamming_distance("0f", "00") == 4


def test_union_find_groups_transitively():
    uf = dedupe._UnionFind(5)
    uf.union(0, 1)
    uf.union(1, 2)
    assert uf.find(0) == uf.find(2)
    assert uf.find(3) != uf.find(0)


def test_cluster_groups_near_duplicates_and_leaves_distinct_alone(tmp_path):
    shots = tmp_path / "screenshots"
    shots.mkdir()
    _write_gradient_png(shots / "a.png")
    _write_gradient_png(shots / "b.png", noise=3)  # near-identical to a, minor rendering noise
    _write_gradient_png(shots / "c.png", reverse=True)  # clearly different gradient direction

    results = [
        Result(url="http://x/a", screenshot="a.png"),
        Result(url="http://x/b", screenshot="b.png"),
        Result(url="http://x/c", screenshot="c.png"),
    ]
    group_count = dedupe.cluster(results, shots, threshold=6)

    a, b, c = results
    assert a.duplicate_group is not None
    assert a.duplicate_group == b.duplicate_group
    assert c.duplicate_group != a.duplicate_group
    assert group_count == 1
    # exactly one of the pair is marked as the group leader (not flagged as "duplicate of" itself)
    assert {a.is_duplicate_of_group_leader, b.is_duplicate_of_group_leader} == {True, False}


def test_cluster_handles_missing_screenshots_gracefully(tmp_path):
    shots = tmp_path / "screenshots"
    shots.mkdir()
    results = [Result(url="http://x/a", screenshot=""), Result(url="http://x/b", screenshot="missing.png")]
    group_count = dedupe.cluster(results, shots, threshold=6)
    assert group_count == 0
    assert all(r.duplicate_group is None for r in results)


def test_cluster_with_no_results_returns_zero(tmp_path):
    assert dedupe.cluster([], tmp_path, threshold=6) == 0
