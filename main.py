from datetime import datetime, timedelta, timezone
import requests


def pobierz_wyniki_z_api(ile_godzin_wstecz=24, rozmiar_strony=5):
    teraz = datetime.now(timezone.utc)
    data_od_kiedy = teraz - timedelta(hours=ile_godzin_wstecz)

    data_od_tekst = data_od_kiedy.strftime("%Y-%m-%dT%H:%M:%SZ")
    data_do_tekst = teraz.strftime("%Y-%m-%dT%H:%M:%SZ")

    adres_url = "https://ezamowienia.gov.pl/mo-board/api/v1/notice"

    parametry_wyszukiwania = {
        "PublicationDateFrom": data_od_tekst,
        "PublicationDateTo": data_do_tekst,
        "PageSize": rozmiar_strony,
        "NoticeType": "TenderResultNotice"
    }

    odpowiedz = requests.get(adres_url, params=parametry_wyszukiwania)
    odpowiedz.raise_for_status()
    return odpowiedz.json()


def parsuj_dane_przetargu(ogloszenie):
    """
    NOWA FUNKCJA: Wyciąga z surowego JSON-a tylko potrzebne biznesowo pola.
    """
    # 1. Dane podstawowe
    tytul = ogloszenie.get("orderObject", "Brak tytułu")
    zamawiajacy = ogloszenie.get("organizationName", "Brak nazwy zamawiającego")
    data_publikacji = ogloszenie.get("publicationDate", "")[:10]  # Bierzemy tylko RRRR-MM-DD
    
    # 2. Wykonawcy (lista może być pusta lub zawierać 1+ firm)
    wykonawcy_raw = ogloszenie.get("contractors", [])
    wykonawcy_lista = []

    if wykonawcy_raw:
        for firma in wykonawcy_raw:
            nazwa_firmy = firma.get("contractorName", "Brak nazwy")
            nip_firmy = firma.get("contractorNationalId", "Brak NIP")
            wykonawcy_lista.append(f"{nazwa_firmy} (NIP: {nip_firmy})")
    else:
        wykonawcy_lista.append("Brak danych wykonawcy / przetarg unieważniony")

    return {
        "tytul": tytul,
        "zamawiajacy": zamawiajacy,
        "data_publikacji": data_publikacji,
        "wykonawcy": ", ".join(wykonawcy_lista)
    }


if __name__ == "__main__":
    try:
        print("Pobieranie i przetwarzanie wyników przetargów...\n")
        surowe_wyniki = pobierz_wyniki_z_api(ile_godzin_wstecz=24, rozmiar_strony=5)

        for idx, ogloszenie in enumerate(surowe_wyniki, 1):
            dane = parsuj_dane_przetargu(ogloszenie)
            
            print(f"--- Przetarg #{idx} ---")
            print(f" Data:         {dane['data_publikacji']}")
            print(f" Zamawiający:  {dane['zamawiajacy']}")
            print(f" Przedmiot:    {dane['tytul']}")
            print(f" Zwycięzca:    {dane['wykonawcy']}")
            print()

    except requests.exceptions.RequestException as blad:
        print(f"Wystąpił błąd podczas połączenia z API: {blad}")