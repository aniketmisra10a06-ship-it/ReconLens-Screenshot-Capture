"""Groups near-identical screenshots with OpenCV so an analyst reviews one default/error page once, not
fifty times. Uses a classic difference hash (dHash): robust to the minor rendering noise (fonts, timestamps,
ads) that would make exact file hashing useless, cheap enough to run on hundreds of screenshots.
"""

from __future__ import annotations

from pathlib import Path

import cv2

from .models import Result

HASH_SIZE = 8  # -> a HASH_SIZE x HASH_SIZE grid -> HASH_SIZE*HASH_SIZE-bit hash


def compute_phash(image_path: Path, hash_size: int = HASH_SIZE) -> str:
    """A dHash: resize to (hash_size+1) x hash_size, grayscale, compare each pixel to its right neighbour."""
    img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return ""
    resized = cv2.resize(img, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = "".join("1" if v else "0" for v in diff.flatten())
    return f"{int(bits, 2):0{len(bits) // 4}x}"


def hamming_distance(hash_a: str, hash_b: str) -> int:
    if not hash_a or not hash_b or len(hash_a) != len(hash_b):
        return HASH_SIZE * HASH_SIZE  # treat as maximally different
    return bin(int(hash_a, 16) ^ int(hash_b, 16)).count("1")


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def cluster(results: list[Result], screenshots_dir: Path, *, threshold: int = 6) -> int:
    """Computes each result's perceptual hash and groups near-duplicates (Hamming distance <= threshold).

    Mutates each Result in place (`phash`, `duplicate_group`, `is_duplicate_of_group_leader`) and returns
    the number of groups that contain more than one member. O(n^2) comparisons - fine for the hundreds-of-
    screenshots scale this tool targets; see docs/ARCHITECTURE.md for the trade-off at larger scale.
    """
    hashes: list[str] = []
    for r in results:
        if r.screenshot:
            r.phash = compute_phash(screenshots_dir / r.screenshot)
        hashes.append(r.phash)

    uf = _UnionFind(len(results))
    for i in range(len(results)):
        if not hashes[i]:
            continue
        for j in range(i + 1, len(results)):
            if hashes[j] and hamming_distance(hashes[i], hashes[j]) <= threshold:
                uf.union(i, j)

    members: dict[int, list[int]] = {}
    for i in range(len(results)):
        if hashes[i]:
            members.setdefault(uf.find(i), []).append(i)

    group_id = 0
    multi_groups = 0
    for indices in members.values():
        if len(indices) < 2:
            continue
        multi_groups += 1
        for pos, idx in enumerate(sorted(indices, key=lambda i: results[i].url)):
            results[idx].duplicate_group = group_id
            results[idx].is_duplicate_of_group_leader = pos > 0
        group_id += 1
    return multi_groups
