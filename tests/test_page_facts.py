from stayguard.page_facts import extract_page

IMPRINT = """
Hotel See-Villa
See-Villa Hotelbetriebs GmbH
Seestraße 68, 9872 Millstatt
Millstatt in Kärnten, Österreich
Telefon +43 (0) 4766 2102
kontakt@see-villa.at
UID: ATU12345678
FN 234567a
Landesgericht Klagenfurt
IBAN AT611904300234573201
Kontoinhaber: See-Villa Hotelbetriebs GmbH
Anzahlung 30% bei Buchung.
Bitte sofort überweisen, sonst verfällt die Reservierung.
Zahlung per Kreditkarte oder Überweisung.
https://booking.dirs21.com/see-villa
Jetzt buchen und Newsletter abonnieren. Cookie akzeptieren.
"""


def test_imprint_facts_are_literal_and_quoted():
    page = extract_page(IMPRINT, "https://www.see-villa.eu/impressum/")
    assert page["page_type"] == "imprint"
    assert page["property_name"] == "Hotel See-Villa"
    assert page["legal_entity"] == "See-Villa Hotelbetriebs GmbH"
    assert page["address"]["street"] == "Seestraße 68"
    assert page["address"]["postal_code"] == "9872"
    assert page["address"]["city"] == "Millstatt"
    assert page["address"]["region"] == "Kärnten"
    assert page["address"]["country"] == "Österreich"
    assert page["phones"] == ["+43 (0) 4766 2102"]
    assert page["emails"] == ["kontakt@see-villa.at"]
    assert page["vat_id"] == "ATU12345678"
    assert page["company_register_no"] == "FN 234567a"
    assert "Landesgericht Klagenfurt" in page["chamber_or_authority"]
    assert page["bank_details"]["iban"] == "AT611904300234573201"
    assert page["bank_details"]["bank_country"] == "AT"
    assert page["prepayment"]["required"] is True
    assert page["prepayment"]["share"] == "30%"
    assert page["booking_method"] == "booking_engine"
    assert page["booking_engine_domain"] == "booking.dirs21.com"
    assert "Kreditkarte" in page["payment_methods"]
    assert "Überweisung" in page["payment_methods"]
    assert page["evidence"]["vat_id"]
    assert "sofort überweisen" in page["pressure_language"][0].lower()
    assert all("jetzt buchen" not in quote.lower() for quote in page["pressure_language"])
    assert all("cookie" not in quote.lower() for quote in page["pressure_language"])


def test_a_hotel_site_stays_a_hotel_site_when_it_links_to_tripadvisor():
    from stayguard.extract import extract_listing

    extracted = extract_listing(
        "Hotel See-Villa. Bewertungen auf Tripadvisor.",
        source_url="https://www.see-villa.eu/",
    )
    assert extracted["platform"] == "direct_website"


def test_book_now_is_not_pressure_and_missing_fields_stay_empty():
    page = extract_page("Jetzt buchen. Book now. Newsletter abonnieren.", "https://hotel.example/")
    assert page["page_type"] == "home"
    assert page["pressure_language"] == []
    assert page["vat_id"] is None
    assert page["legal_entity"] is None
    assert page["prepayment"]["required"] is None
    assert page["booking_method"] == "unknown"
