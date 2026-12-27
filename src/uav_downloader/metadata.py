"""Single source of truth for public product and release identity."""

from __future__ import annotations


PRODUCT_NAME = "UAV Downloader"
VERSION = "4.0.0"
COMPANY_NAME = "ALOS (Alos21750)"
GITHUB_REPOSITORY = "Alos21750/UAV-Downloader"
RELEASE_REPOSITORY = "fdvecbtwdh/UAV-Downloader"
LEGACY_GITHUB_REPOSITORIES = (
    "Alos21750/ALOS-Unified-AV-Downloader",
    "Alos21750/JableTV-MissAV-Downloader-GUI-2026",
)

APP_DISPLAY_NAMES = {
    "browse": "UAV Browser",
    "watch": "UAV Watcher",
    "headless": "UAV Downloader CLI",
}

_RELEASE_ASSETS = {
    # The desktop app ships as a PyInstaller onedir folder packaged in a zip
    # (UAV_Browser.exe + _internal/). The auto-updater downloads that zip.
    # The retired separate Watcher channels are gone; unknown channels raise.
    "browse": (
        "UAV_Browser.zip",
    ),
}

FEATURED_SITES = ("JableTV", "MissAV", "SupJav", "Hanime1", "Huangguo")


def release_asset_candidates(channel: str) -> tuple[str, ...]:
    """Return canonical-first asset names for a logical release channel."""
    try:
        return _RELEASE_ASSETS[str(channel)]
    except KeyError as exc:
        raise ValueError(f"unknown release channel: {channel!r}") from exc


def github_api_latest_url() -> str:
    return (
        "https://api.github.com/repos/"
        f"{GITHUB_REPOSITORY}/releases/latest"
    )
