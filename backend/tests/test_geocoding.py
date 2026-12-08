from app.config import Settings
from app.services.geocoding import Geocoder, _norm, _short_name


def test_normalisation_strips_polish_diacritics() -> None:
    assert _norm("Łomianki ŻÓŁĆ") == "lomianki zolc"


def test_short_name() -> None:
    assert _short_name("10, Marszałkowska, Śródmieście, Warszawa, Polska") == (
        "Marszałkowska 10, Śródmieście, Warszawa"
    )


def test_offline_search_matches_aliases() -> None:
    geocoder = Geocoder(Settings(geocoding_provider="offline"))
    assert geocoder.search_offline("Pałac Kultury")[0].name.startswith("Plac Defilad")
    assert geocoder.search_offline("") == []
