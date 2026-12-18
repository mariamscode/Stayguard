"""Fallbacks that the first live run needed."""
from stayguard.tools.geocode import fallback_queries
from stayguard.tools.reverse_image import commons_thumb_url


def test_austrian_postal_prefix_is_retried_without_a_dash():
    queries = fallback_queries("Philharmonikerstraße 4, A-1010 Wien, Austria")
    assert queries[0].startswith("Philharmonikerstraße 4")
    assert "Philharmonikerstraße 4, 1010 Wien, Austria" in queries


def test_commons_original_gets_a_thumb_url():
    thumb = commons_thumb_url(
        "https://upload.wikimedia.org/wikipedia/commons/8/82/Hotel_Sacher_Wien.JPG"
    )
    assert thumb == (
        "https://thumb.wikimedia.org/wikipedia/commons/thumb/8/82/"
        "Hotel_Sacher_Wien.JPG/1280px-Hotel_Sacher_Wien.JPG"
    )
