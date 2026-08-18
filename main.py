from datetime import datetime, timedelta, timezone
import requests

def pobierz_przetargi_z_api(ile_godzin_wstecz=24, rozmiar_strony=10):
 
    teraz = datetime.now(timezone.utc)
    data_od_kiedy = teraz - timedelta(hours=ile_godzin_wstecz)

    # Formatowanie dat
    data_od_tekst = data_od_kiedy.strftime("%Y-%m-%dT%H:%M:%SZ")
    data_do_tekst = teraz.strftime("%Y-%m-%dT%H:%M:%SZ")

    adres_url = "https://ezamowienia.gov.pl/mo-board/api/v1/notice"

    # Parametry zapytania (klucze w cudzysłowach muszą odpowiadać wymogom API)
    parametry_wyszukiwania = {
        "PublicationDateFrom": data_od_tekst,
        "PublicationDateTo": data_do_tekst,
        "PageSize": rozmiar_strony,
        "NoticeType": "ContractNotice"
    }

    # Wysyłamy zapytanie HTTP GET do serwera e-Biuletynu
    odpowiedz = requests.get(adres_url, params=parametry_wyszukiwania)
    
    # Zgłosi błąd, jeśli status zapytania nie jest prawidłowy (np. błąd 404 lub 500)
    odpowiedz.raise_for_status()

    # Zamieniamy odpowiedź z serwera (JSON) na listę w Pythonie
    return odpowiedz.json()

def wyciagnij_dane_przetargu(surowy_przetarg):
    """Wyciąga ze słownika pobranego z API tylko interesujące nas pola."""
    return {
        "id_ogloszenia": surowy_przetarg.get("objectId"),
        "tytul": surowy_przetarg.get("orderObject", "Brak nazwy"),
        "zamawiajacy": surowy_przetarg.get("organizationName", "Nie podano"),
        "data_publikacji": surowy_przetarg.get("publicationDate"),
    }

#Glowny program 

if __name__ == "__main__":
    try:
        print("Pobieranie przetargów z ostatnich 24 godzin...\n")
        
        # Pobieramy dane
        lista_surowych_przetargow = pobierz_przetargi_z_api(ile_godzin_wstecz=24, rozmiar_strony=10)
        
        print(f"Pobrano {len(lista_surowych_przetargow)} ogłoszeń.\n")

        # Wyświetlamy przetargi jeden po drugim
        for numer, surowy_przetarg in enumerate(lista_surowych_przetargow, start=1):
            przetargi_filtered = wyciagnij_dane_przetargu(surowy_przetarg)

            print(f"{numer}. {przetargi_filtered['tytul']}")
            print(f"   Zamawiający: {przetargi_filtered['zamawiajacy']}")
            print(f"   Data publikacji: {przetargi_filtered['data_publikacji']}")
            print(f"   ID Ogłoszenia: {przetargi_filtered['id_ogloszenia']}")
            print("-" * 50)

    except requests.exceptions.RequestException as blad:
        print(f"Wystąpił błąd podczas połączenia z API: {blad}")

