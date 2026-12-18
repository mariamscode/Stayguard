"""Page capture becomes a ListingInput without a file upload."""
from stayguard.cases import listing_from_page


def test_phone_and_images_become_listing_input():
    listing = listing_from_page(
        {
            "page_url": "https://www.sacher.com/en/contact/",
            "title": "Hotel Sacher",
            "text": "Philharmonikerstraße 4, 1010 Wien",
            "phone": "+43 1 514 560",
            "image_urls": [
                "https://upload.wikimedia.org/wikipedia/commons/8/82/Hotel_Sacher_Wien.JPG",
                "javascript:alert(1)",
                "https://upload.wikimedia.org/wikipedia/commons/6/6b/Hotel_Sacher_Vienna_Sept_2006_001.jpg",
            ],
        }
    )
    assert "Phone: +43 1 514 560" in listing.text
    assert listing.optional_url == "https://www.sacher.com/en/contact/"
    assert listing.image_paths == []
    assert len(listing.image_urls) == 2
    assert listing.image_urls[0].startswith("https://upload.wikimedia.org/")


def test_booking_page_is_not_sent_to_the_server_fetch():
    listing = listing_from_page(
        {
            "page_url": "https://www.booking.com/hotel/example.html",
            "title": "Example stay",
            "text": "A room in Vienna.",
            "phone": "",
            "image_urls": [],
        }
    )
    assert listing.optional_url is None
    assert "booking.com" in listing.text
