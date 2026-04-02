"""
SourceRegistry — singleton that holds all registered scraper plugins.
Routers and services import `registry` directly.
"""
import logging
from autohunt.services.scrapers.base import SourcePlugin

logger = logging.getLogger(__name__)


class SourceRegistry:
    def __init__(self):
        self._plugins: dict[str, SourcePlugin] = {}

    def register(self, plugin: SourcePlugin) -> None:
        if not isinstance(plugin, SourcePlugin):
            raise TypeError(f"{plugin!r} does not implement SourcePlugin protocol")
        self._plugins[plugin.source_id] = plugin
        logger.info("Registered scraper: %s (%s)", plugin.display_name, plugin.source_id)

    def get(self, source_id: str) -> SourcePlugin:
        plugin = self._plugins.get(source_id)
        if plugin is None:
            known = ", ".join(self._plugins.keys())
            raise KeyError(
                f"Unknown source '{source_id}'. Registered: {known}"
            )
        return plugin

    def list_sources(self) -> list[str]:
        return list(self._plugins.keys())

    def all_plugins(self) -> list[SourcePlugin]:
        return list(self._plugins.values())


# Global singleton used across the application
registry = SourceRegistry()
