# Dezentrale Auftragsverteilung ohne erforderlichen zentralen Verteiler

Die Anlagen-IPCs sollen nach einmaliger Einrichtung selbstständig Aufträge verteilen und auf Geräteausfälle reagieren. Deshalb übernehmen die IPCs die Auftragsverteilung selbst; ein dauerhaft verfügbarer zentraler Verteiler wird nicht vorausgesetzt. Ein zentraler Verteiler würde die Auswahl bündeln, wäre aber eine zusätzliche erforderliche Instanz im laufenden Betrieb. Eine spätere zentrale Bedienoberfläche darf daher für die laufende Verteilung entbehrlich sein. Diese Entscheidung wurde in Q8 des Designinterviews bestätigt.

Der Ausfall der einzigen passenden Modellinstanz bleibt ein Verfügbarkeitsproblem: Modelle werden zunächst manuell bereitgestellt, die Verteilung richtet keine zusätzliche Ersatzinstanz ein. Q30 erlaubt die begrenzte automatische Wiederherstellung einer bereits eingerichteten Modellinstanz; dies ersetzt keine redundante Modellbereitstellung.

Nach Q31 darf bei unterbrochenen Verbindungen jede noch verbundene Gerätegruppe ihre erreichbaren Modellinstanzen weiter nutzen. Ein nicht erreichbares Profil wird nicht für neue Ausführungen gewählt; bestehende Aufträge behalten Frist und Zuständigkeit.

Pro Auftrag gibt es einen zuständigen Anlagen-IPC: Die Anwendung übergibt ihren Auftrag an den eigenen IPC, der Zielwahl, Wiederholungen und Ergebnisrückgabe verantwortet. Ausführende IPCs delegieren angenommene Aufträge nicht weiter. Diese in Q15 bestätigte Aufgabenteilung begrenzt die Koordination auf den jeweiligen Auftrag und vermeidet Weiterleitungsketten sowie konkurrierende Wiederholungen durch mehrere IPCs. Die lokale Sicherung ohne automatische Übernahme bei Ausfall ist in [ADR-0003](0003-lokal-gesicherte-auftragszustaendigkeit.md) festgehalten.
