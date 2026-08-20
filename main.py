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
    tytul = ogloszenie.get("orderObject") or "Brak tytułu"
    zamawiajacy = ogloszenie.get("organizationName") or "Brak nazwy zamawiającego"
    data_publikacji = (ogloszenie.get("publicationDate") or "")[:10]
    
    wykonawcy_raw = ogloszenie.get("contractors") or []
    wykonawcy_unikalni = []

    if wykonawcy_raw:
        for firma in wykonawcy_raw:
            nazwa = firma.get("contractorName")
            nip = firma.get("contractorNationalId")
            
            # FILTR: Ignorujemy wpisy, gdzie nie ma ANI nazwy, ANI NIP-u
            if not nazwa and not nip:
                continue

            nazwa_tekst = nazwa or "Brak nazwy"
            nip_tekst = nip or "Brak NIP/REGON"

            wpis = f"{nazwa_tekst} (NIP/REGON: {nip_tekst})"
            
            if wpis not in wykonawcy_unikalni:
                wykonawcy_unikalni.append(wpis)
    
    # Jeśli po filtracji mamy firmy -> dajemy ich listę. Jeśli nie -> Przetarg unieważniony.
    tekst_wykonawcow = ", ".join(wykonawcy_unikalni) if wykonawcy_unikalni else "Przetarg unieważniony / brak rozstrzygnięcia"

    return {
        "tytul": tytul,
        "zamawiajacy": zamawiajacy,
        "data_publikacji": data_publikacji,
        "wykonawcy": tekst_wykonawcow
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