"""Shared BeautifulSoup factory preferring lxml when it is installed."""

from bs4 import BeautifulSoup, FeatureNotFound

try:
    from lxml import etree as _lxml_etree  # noqa: F401
except ImportError:  # pragma: no cover - exercised only without lxml
    _PARSER = 'html.parser'
else:
    _PARSER = 'lxml'


def make_soup(markup):
    """Parse HTML bytes or text, falling back to the stdlib parser."""
    if _PARSER != 'html.parser':
        try:
            return BeautifulSoup(markup, _PARSER)
        except (ImportError, FeatureNotFound):
            pass
    return BeautifulSoup(markup, 'html.parser')
