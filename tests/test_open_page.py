from stayguard.photos import listing_photo_urls
from stayguard.snapshot import prepare_snapshot


def test_award_images_do_not_take_the_photo_slots():
    urls = [
        "https://www.sacher.com/media/michelin-guide-2026.png",
        "https://cdn.sacher.com/awards/50-best-hotels-2026.jpg",
        "https://www.sacher.com/media/logo.svg",
        "https://www.sacher.com/rooms/suite-window.jpg",
        "https://www.sacher.com/rooms/bedroom.jpg",
        "data:image/png;base64,aaaa",
    ]
    kept = listing_photo_urls(urls, limit=2)
    assert kept == [
        "https://www.sacher.com/rooms/suite-window.jpg",
        "https://www.sacher.com/rooms/bedroom.jpg",
    ]


def test_wikimedia_hotel_photos_stay():
    urls = [
        "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Wien.JPG",
        "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Vienna_Sept_2006_001.jpg",
    ]
    assert listing_photo_urls(urls, limit=2) == urls


def test_open_booking_tab_is_not_fetched_by_url():
    prepared = prepare_snapshot(
        {
            "url": "https://www.booking.com/hotel/at/sacher.html",
            "title": "Hotel",
            "text": "Hotel Sacher Wien",
            "phone": "+43 1 514560",
            "image_urls": [
                "https://cf.bstatic.com/xdata/badge.png",
                "https://cf.bstatic.com/xdata/room.jpg",
            ],
        }
    )
    assert prepared["page_url"] == ""
    assert prepared["blocked_page"] is True
    assert "+43 1 514560" in prepared["text"]
    assert prepared["image_urls"] == ["https://cf.bstatic.com/xdata/room.jpg"]
