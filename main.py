from datetime import datetime, timedelta, timezone
import re
import requests
from bs4 import BeautifulSoup


def pobierz_wyniki_z_api(ile_godzin_wstecz=24, rozmiar_strony=5):
    teraz = datetime.now(timezone.utc)
    data_od_kiedy = teraz - timedelta(hours=ile_godzin_wstecz)

    parametry_wyszukiwania = {
        "PublicationDateFrom": data_od_kiedy.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "PublicationDateTo": teraz.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "PageSize": rozmiar_strony,
        "NoticeType": "TenderResultNotice"
    }

    odpowiedz = requests.get("https://ezamowienia.gov.pl/mo-board/api/v1/notice", params=parametry_wyszukiwania)
    odpowiedz.raise_for_status()
    return odpowiedz.json()


def wyciągnij_kwote_z_html(html_text):
    if not html_text:
        return {"kwota": "Brak danych", "typ_kwoty": "Brak danych"}

    soup = BeautifulSoup(html_text, "html.parser")
    linie = [l.strip() for l in soup.get_text(separator="\n").split("\n") if l.strip()]

    priorytety = [
        ("8.2.", "Wartość umowy"),
        ("6.4.", "Cena wygranej oferty"),
        ("4.3.", "Wartość zamówienia (szacunkowa)")
    ]
    
    for kod, nazwa_typu in priorytety:
        for idx, linia in enumerate(linie):
            if kod in linia:
                if idx + 1 < len(linie):
                    kandydat = linie[idx + 1]
                    kandydat_czysty = re.sub(r"\s+", " ", kandydat).strip()
                    if kandydat_czysty and any(char.isdigit() for char in kandydat_czysty):
                        return {
                            "kwota": kandydat_czysty,
                            "typ_kwoty": nazwa_typu
                        }

    return {"kwota": "Brak kwoty", "typ_kwoty": "Nieokreślony"}


def parsuj_dane_przetargu(ogloszenie):
    notice_id = ogloszenie.get("objectId") or ogloszenie.get("noticeNumber") or "brak_id"
    tytul = ogloszenie.get("orderObject") or "Brak tytułu"
    zamawiajacy = ogloszenie.get("organizationName") or "Brak nazwy zamawiającego"
    data_publikacji = (ogloszenie.get("publicationDate") or "")[:10]
    
    html_body = ogloszenie.get("htmlBody", "")
    dane_kwoty = wyciągnij_kwote_z_html(html_body)

    wykonawcy_raw = ogloszenie.get("contractors") or []
    wykonawcy_unikalni = []

    if wykonawcy_raw:
        for firma in wykonawcy_raw:
            nazwa = firma.get("contractorName")
            nip = firma.get("contractorNationalId")
            miasto = firma.get("contractorCity") or ""
            
            if not nazwa and not nip:
                continue

            nazwa_tekst = nazwa or "Brak nazwy"
            nip_tekst = f"NIP/REGON: {nip}" if nip else "Brak NIP"
            miasto_tekst = f", Miejscowość: {miasto}" if miasto else ""

            wpis = f"{nazwa_tekst} ({nip_tekst}{miasto_tekst})"
            if wpis not in wykonawcy_unikalni:
                wykonawcy_unikalni.append(wpis)
    
    tekst_wykonawcow = " | ".join(wykonawcy_unikalni) if wykonawcy_unikalni else "Przetarg unieważniony / brak rozstrzygnięcia"

    return {
        "notice_id": notice_id,
        "tytul": tytul,
        "zamawiajacy": zamawiajacy,
        "data_publikacji": data_publikacji,
        "kwota": dane_kwoty["kwota"],
        "typ_kwoty": dane_kwoty["typ_kwoty"],
        "wykonawcy": tekst_wykonawcow
    }


if __name__ == "__main__":
    print("Pobieranie i przetwarzanie wyników przetargów...\n")
    dane_z_api = pobierz_wyniki_z_api(ile_godzin_wstecz=48, rozmiar_strony=5)

    for idx, raw_przetarg in enumerate(dane_z_api, 1):
        przetarg = parsuj_dane_przetargu(raw_przetarg)
        print(f"--- Przetarg #{idx} ---")
        print(f" Data:         {przetarg['data_publikacji']}")
        print(f" Zamawiający:  {przetarg['zamawiajacy']}")
        print(f" Przedmiot:    {przetarg['tytul']}")
        print(f" Kwota:        {przetarg['kwota']} ({przetarg['typ_kwoty']})")
        print(f" Zwycięzca:    {przetarg['wykonawcy']}\n")