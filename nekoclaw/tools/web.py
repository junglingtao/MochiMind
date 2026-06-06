import os
from typing import Literal

import lightsear

from nekoclaw.config.manager import get_global_config


_web_config = get_global_config().tools.web
if _web_config.chrome_executable_path and _web_config.user_data_dir:
    # Resolve the Chrome path: make it absolute if it's relative (relative to the
    # project root, which is two levels up from this file).
    _chrome_path = _web_config.chrome_executable_path
    if not os.path.isabs(_chrome_path):
        _chrome_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../", _chrome_path))

    if os.path.exists(_chrome_path):
        lightsear.initialize_pool(
            chrome_executable_path=_chrome_path,
            user_data_dir=_web_config.user_data_dir,
            proxy=_web_config.proxy,
            headless=_web_config.headless,
        )


def lightsear_search(text: str, max_results: int = None) -> list[dict[str, str]]:
    """Return up to max_results search results for the given text.

    Each result is a dict with keys: title, url, body, source.
    Returns an empty list if the browser pool is not initialized.
    """
    _web_config = get_global_config().tools.web
    _enabled_engines: list[str] = [
        name for name, enabled in _web_config.search.engines.model_dump().items() if enabled
    ]

    max_results = max_results or _web_config.search.max_results

    if not _enabled_engines:
        return []

    # Lazily initialize the pool if Chrome is configured
    _chrome_path = _web_config.chrome_executable_path
    if _chrome_path and _web_config.user_data_dir:
        if not os.path.isabs(_chrome_path):
            _chrome_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../", _chrome_path))
        if os.path.exists(_chrome_path):
            try:
                lightsear.initialize_pool(
                    chrome_executable_path=_chrome_path,
                    user_data_dir=_web_config.user_data_dir,
                    proxy=_web_config.proxy,
                    headless=_web_config.headless,
                )
            except Exception:
                return [{"title": "Web search unavailable",
                         "body": "Chrome/Chromium could not be started. Please configure chrome_executable_path.",
                         "url": "", "source": "system"}]

    try:
        results = lightsear.search(text, sources=_enabled_engines)
    except RuntimeError:
        return [{"title": "Web search unavailable",
                 "body": "Chrome/Chromium is not configured. Set chrome_executable_path in the config panel.",
                 "url": "", "source": "system"}]
    return [
        {"title": r.title, "body": r.content, "url": r.url, "source": r.sources}
        for r in results[:max_results]
    ]


def lightsear_fetch(url: str, mode: Literal["markdown", "text"] = "markdown") -> str:
    """Fetch a URL and return its content."""
    try:
        return lightsear.web_fetch(url, mode=mode)
    except RuntimeError:
        return "Web fetch unavailable: Chrome/Chromium is not configured. Set chrome_executable_path in the config panel."
