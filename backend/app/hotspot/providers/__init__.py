"""Hotspot provider abstraction."""

from abc import ABC, abstractmethod

from app.hotspot.models import Hotspot


class HotspotProvider(ABC):
    """Abstract base class for hotspot data providers.

    All hotspot data sources (e.g. Douyin, Weibo) must subclass this
    and implement :meth:`fetch`.
    """

    @abstractmethod
    async def fetch(self) -> list[Hotspot]:
        """Fetch the latest list of trending hotspots.

        Returns:
            A list of :class:`Hotspot` instances. May be empty.
        """
        ...
