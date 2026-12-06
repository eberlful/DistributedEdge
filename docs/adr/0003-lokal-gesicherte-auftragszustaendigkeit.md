# Lokal gesicherte Auftragszuständigkeit ohne automatische Übernahme

Der zuständige Anlagen-IPC sichert angenommene Aufträge lokal dauerhaft und bestätigt die Annahme erst danach. Die Anwendung erhält eine Auftragskennung, über die sie Zustand und Ergebnis unabhängig von einer durchgehenden Netzwerkverbindung abrufen kann. Nach einem Neustart stellt der zuständige IPC gespeicherte Auftragszustände wieder her; eine weitere Bearbeitung bleibt an die ursprüngliche Auftragsfrist gebunden. Diese Entscheidungen wurden in Q17 und Q21 bestätigt.

Ein anderer IPC übernimmt die Zuständigkeit zunächst nicht automatisch. Dadurch vermeiden wir für die erste Version eine geräteübergreifend replizierte Auftragsverwaltung, akzeptieren aber, dass die zugehörigen Aufträge und Ergebnisse während des Ausfalls ihres zuständigen IPCs nicht über einen Ersatz-IPC erreichbar sind. Andere IPCs können weiterhin ihre eigenen Aufträge koordinieren. Die lokale Sicherung ersetzt keine Replikation bei dauerhaftem Verlust des Geräts oder seiner Speicherdaten.

Q23 präzisiert die Frist für den asynchronen Abruf: Das Ergebnis muss bis zur Frist beim zuständigen IPC dauerhaft gespeichert vorliegen. Ein späterer Abruf ändert einen rechtzeitig abgeschlossenen Auftrag nicht nachträglich in einen Fristfehler. Ergebniszeitpunkt und Frist bleiben für die Anwendung sichtbar; die Anlage entscheidet, ob das Ergebnis noch verwendet werden kann.

Die Auswertung gespeicherter Fristen setzt nach Q36 eine plausible lokale Zeitbasis voraus; siehe [ADR-0004](0004-verlaessliche-zeit-fuer-auftragsfristen.md). Ein Neustart erneuert keine Frist.
