# 05: Einzelbilder mit einer CPU-OCR-Modellinstanz auswerten

**What to build:** Eine Anwendung erhält für ein Einzelbild ein strukturiertes OCR-Ergebnis über dieselbe Auftrags- und Modellanbindung wie bei der Testauswertung.

**Blocked by:** 01: Inferenzauftrag lokal annehmen und Ergebnis abrufen.

**Status:** ready-for-agent

- [ ] Eine CPU-lauffähige OCR-Referenzengine wird anhand der vereinbarten Offline-, Paketierungs- und Wartbarkeitskriterien gewählt und die Entscheidung begründet.
- [ ] Ein vollständiges versioniertes OCR-Auswertungsprofil beschreibt Modellversion, Vor- und Nachverarbeitung sowie Ein- und Ausgabeformat.
- [ ] Die Modellinstanz wird manuell eingerichtet und über den bestehenden Modelladapter mit Profil und Bereitschaft angemeldet.
- [ ] Die Berechnung und Rückgabe strukturierter OCR-Ergebnisse benötigen nach Einrichtung kein Internet und keine GPU.
- [ ] Ungültige Eingabebilder werden als Eingabefehler erkennbar; ein nicht bereites oder inkompatibles Profil wird nicht für die Ausführung verwendet.
- [ ] Eine reale Integrationsprüfung verarbeitet festgelegte Einzelbilder über die öffentliche API und überprüft das dokumentierte Ergebnisformat und die erwartete OCR-Auswertung.
