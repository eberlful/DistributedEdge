# DistributedEdge

Verteilte CPU-Inferenz für einen Standort ohne zentralen Verteiler. Jeder
Anlagen-IPC verwaltet die Aufträge seiner Anwendungen selbst. Er kann passende
Auswertungen lokal oder auf ausdrücklich freigegebenen Peers ausführen.
Die erste Auswertung ist CPU-OCR für einzelne PNG- und JPEG-Bilder.

**Status:** Implementierter und lokal getesteter Drei-Knoten-Pilot. Der
Docker-/Compose-Kandidat liegt bei. Der Import und der produktive Betrieb
auf Siemens Industrial Edge sind noch nicht auf Zielgeräten abgenommen.

## In fünf Minuten testen

Voraussetzungen: Linux, Python ab 3.12, OpenSSL, Tesseract mit `eng` und
ImageMagick (`convert`) für das Demo-Bild.

```bash
python -m unittest discover -s tests -v
python tools/pilot.py --report /tmp/distributededge-pilot.json
```

Der Pilot startet drei lokale Prozesse mit kurzlebigen Zertifikaten, getrennten
SQLite-Datenbanken und HTTPS/mTLS. A und B bieten das gleiche Auswertungsprofil
an. C hat keine OCR-Instanz und lässt ein Testbild per CPU-OCR auf A oder B
lesen. Ein zweiter Versuch vergleicht denselben Auftragsburst mit und ohne B.
`--skip-ocr` führt nur den Verteilungs-/Fristtest aus. Dabei wird kein
Produktionsgerät angesprochen.

## Eigener Knoten

```bash
python -m distributededge --config /config/node.json
```

[Konfiguration, API und Grenzen](docs/api.md) ·
[Container und Abnahme](docs/deployment.md) ·
[Anforderungen](.scratch/distributed-inference/spec.md) ·
[Architekturentscheidungen](docs/adr/)

## Was die Implementierung absichert

- Annahme erst nach dauerhaftem SQLite-Commit. Die Anwendung vergibt die ID.
  Gleiche ID und gleicher Inhalt sind pro Anwendungsidentität wiederholbar;
  abweichender Inhalt ist ein Konflikt.
- Ursprüngliche absolute Fristen bleiben bei Wiederholung und Neustart erhalten.
  Bei unplausibler Zeit akzeptiert der Knoten keine neuen Aufträge und setzt
  gespeicherte Aufträge nicht fort. Ein rechtzeitig gespeichertes Ergebnis
  bleibt anschließend bis zur Aufbewahrungsgrenze abrufbar.
- Passende Profile, begrenzte Warteschlangen, Priorität mit Alterung,
  IPC-/Modellparallelität, geschätzte Übertragung und schon geplante
  Ausführungen fließen in die Verteilung ein. Die Schätzung ist keine
  Fristgarantie.
- Vor der Weitergabe prüft der Besitzer Zeit und Versuchslimit. Nach
  ausdrücklich abgelehnter Aufnahme kann er ein anderes Ziel wählen. Bei
  einem unklaren Ausgang kann begrenzte doppelte Rechenarbeit entstehen;
  die API liefert höchstens ein gespeichertes Ergebnis. Peers delegieren
  nicht weiter und übernehmen nicht die Zuständigkeit.
- Anwendungstoken sind getrennt von Geräteidentitäten. Peers brauchen ein von
  der Standort-CA geprüftes und explizit freigegebenes Zertifikat. Bilder
  werden weder in Statusantworten noch in Logs ausgegeben.
