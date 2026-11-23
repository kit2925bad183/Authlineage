"""Release sequence management and ordering verification (Phase 7 §2)."""
from __future__ import annotations

from typing import Dict, List, Optional
from authlineage.localization.exceptions import InvalidSequenceError


class ReleaseSequenceItem:
    """Represents a single release node in an ordered application sequence."""

    def __init__(
        self,
        release_id: str,
        version: Optional[str] = None,
        buildable: bool = True,
        build_error: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
    ) -> None:
        self.release_id = release_id
        self.version = version or release_id
        self.buildable = buildable
        self.build_error = build_error
        self.metadata = metadata or {}

    def __repr__(self) -> str:
        return f"<ReleaseSequenceItem {self.release_id} (buildable={self.buildable})>"


class ReleaseSequence:
    """Ordered sequence of application releases for regression localization."""

    def __init__(self, items: List[ReleaseSequenceItem]) -> None:
        if not items:
            raise InvalidSequenceError("Release sequence cannot be empty.")

        self._items = list(items)
        self._id_to_index: Dict[str, int] = {}

        for idx, item in enumerate(self._items):
            if item.release_id in self._id_to_index:
                raise InvalidSequenceError(f"Duplicate release identifier found in sequence: {item.release_id}")
            self._id_to_index[item.release_id] = idx

    @classmethod
    def from_ids(
        cls,
        release_ids: List[str],
        unbuildable_map: Optional[Dict[str, str]] = None,
    ) -> ReleaseSequence:
        """Constructs a ReleaseSequence from a list of release IDs."""
        unbuildable_map = unbuildable_map or {}
        items = []
        for rid in release_ids:
            if not rid or not isinstance(rid, str):
                raise InvalidSequenceError(f"Invalid release identifier: {rid}")
            build_err = unbuildable_map.get(rid)
            items.append(
                ReleaseSequenceItem(
                    release_id=rid,
                    buildable=(build_err is None),
                    build_error=build_err,
                )
            )
        return cls(items)

    def __len__(self) -> int:
        return len(self._items)

    def __getitem__(self, index: int) -> ReleaseSequenceItem:
        return self._items[index]

    def release_ids(self) -> List[str]:
        return [item.release_id for item in self._items]

    def index_of(self, release_id: str) -> int:
        if release_id not in self._id_to_index:
            raise InvalidSequenceError(f"Release '{release_id}' is not in the sequence.")
        return self._id_to_index[release_id]

    def get(self, release_id: str) -> Optional[ReleaseSequenceItem]:
        idx = self._id_to_index.get(release_id)
        if idx is not None:
            return self._items[idx]
        return None

    def prev_release(self, release_id: str) -> Optional[ReleaseSequenceItem]:
        idx = self.index_of(release_id)
        if idx > 0:
            return self._items[idx - 1]
        return None

    def next_release(self, release_id: str) -> Optional[ReleaseSequenceItem]:
        idx = self.index_of(release_id)
        if idx < len(self._items) - 1:
            return self._items[idx + 1]
        return None

    def slice(self, start_idx: int, end_idx: int) -> List[ReleaseSequenceItem]:
        return self._items[start_idx:end_idx]

