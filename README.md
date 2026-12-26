# Market Radar PL

Publiczny dashboard monitoringu prawnego. Raport generują ELI i Sejm, bez płatnych API. Odczyt ELI jest ponawiany na obu oficjalnych adresach API. Sprawdź raport pobiera ostatni opublikowany raport, nie uruchamia workflow. Wpisy są sygnałami do analizy, a nie opinią prawną. Kalendarz pokazuje ogólne daty aktów. Kalkulator przyjmuje zweryfikowane stawki użytkownika; nie zawiera automatycznie ustalonych stawek ani terminów banderol. Rynek nie posiada zweryfikowanego automatycznego źródła cen. Nie wprowadzaj danych poufnych. GitHub Pages korzysta z raportu statycznego i bieżącego pliku repozytorium (raw), wybierając najnowszy poprawny raport. Aktualizacja źródeł planowana co 3 godziny o :17 UTC; GitHub może opóźniać uruchomienia. Otwarta aplikacja sprawdza aktualny raport co 5 minut, również po powrocie do karty. Zmiana skryptu lub workflow uruchamia również aktualizację po push do main.


Raport zapisuje osobno moment ostatniej próby i ostatni kompletny odczyt trzech strumieni: ELI, druki Sejmu i przebieg prac. Po błędzie status odczytu jest niepełny, a dotychczasowe wpisy pozostają widoczne. Szczegóły i daty odczytu są w zakładce Źródła danych. Lista priorytetowych druków jest sprawdzana bez względu na wiek druku i wynik listy procesów. Rejestr projektów nie zastępuje źródeł Prezydenta ani Dziennika Ustaw.

Testy logiki monitoringu: `python -m unittest -v`. Próbny odczyt bez nadpisywania raportu repozytorium: `cp report.json /tmp/market-radar-report.json && python monitor.py --report /tmp/market-radar-report.json`.
