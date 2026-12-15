# Verpackung und Pilotabnahme

Die mitgelieferte Compose-Datei ist ein **Paketierungskandidat** für einen
Linux-IPC, kein bereits auf Siemens Industrial Edge importiertes oder
zertifiziertes Paket. Das Zielgerät, dessen Industrial-Edge-Version und die
unterstützten Compose-Attribute bestimmen den finalen Import. Die
Referenzimplementierung steuert keine Anlage und ist nicht echtzeitfähig.

## Drei IPCs lokal prüfen

Voraussetzungen: Python 3.12+, OpenSSL, Tesseract mit englischem Modell und
ImageMagick samt DejaVu Sans für das Testbild. Der Test läuft vollständig auf
Loopback und setzt keine vernetzte Anlagenhardware voraus:

```bash
python tools/pilot.py --report /tmp/distributededge-pilot.json
```

Der Pilot erzeugt in einem temporären Verzeichnis TLS-Zertifikate und drei
lokale Identitäten. A und B haben je eine Ausführungsinstanz, C keine. C
fordert zuerst eine Testauswertung und dann echte CPU-OCR an; die Ausgabe
muss den Text **EDGE 123** enthalten. Die Test-CA und Datenbanken werden
beim normalen Programmende entfernt. Das Flag `--skip-ocr` lässt nur den
OCR-Teil aus und markiert ihn dementsprechend als nicht geprüft.

Danach vergleicht der Pilot denselben Burst auf A: acht Jobs, eine gemeinsame
Frist von 1,6 s und 0,32 s kontrollierte Ausführungszeit pro Job. Er zählt
beim Eigentümer rechtzeitig gespeicherte Ergebnisse. Der Vergleich gilt
als bestanden, wenn bei erlaubtem Ausweichen auf B mehr Jobs rechtzeitig
fertig werden. Angegebene Medianwerte beziehen sich nur auf abgeschlossene
Jobs und enthalten den Abfrageabstand; sie sind keine Produktionslatenzen.
`--jobs`, `--budget` und `--delay` konfigurieren ausschließlich diesen
lokalen Versuch.

Die Pilot-Konfiguration setzt bewusst `clock.trust_local=true`. Der Modus
ersetzt **keinen** nachgewiesenen lokalen Zeitdienst. Die mit
`tools/demo_pki.py` separat generierbaren Kurzzeitzertifikate sind nur für
`127.0.0.1` und nicht für den Anlagenbetrieb. Für die spätere Installation
eine standortinterne PKI mit passendem SAN pro IPC und eine explizite
Zertifikatsfreigabeliste verwenden.

## Container bauen

```bash
docker build --tag distributededge:pilot .
docker save --output distributededge-pilot.tar distributededge:pilot
```

Der Build benötigt Zugriff auf das Basis-Image und die Paketquelle. Im
fertigen Image sind CPU-Tesseract und englische sowie deutsche Sprachmodelle
enthalten. Nach Bereitstellung von Image, Konfiguration, Zertifikaten und
lokalem Zeitdienst braucht die App kein Internet. Für ein offline
bereitgestelltes Gerät importiere das Image über den vorgesehenen
Industrial-Edge-Installationsweg; bei normalem Docker genügt `docker load`.
Für nachweisbare Wiederholbarkeit in Produktion Basis-Image und Pakete über
das freigegebene Image-Repository bzw. den verwendeten Paket-Snapshot
versionieren.

## Pro IPC konfigurieren

- `/config/node.json` und Schlüssel/Zertifikate nur lesend bereitstellen und
  ausschließlich dem vorgesehenen Dienstkonto zugänglich machen. Peer-URLs
  geben die freigegebenen HTTPS-Ursprünge an; Zertifikatspins über einen
  vertrauenswürdigen, separaten Weg prüfen und bei Rotation aktualisieren.
- Bei Portfreigabe im Container muss `host` entsprechend dem isolierten
  Netzdesign konfiguriert werden (oft `0.0.0.0` im Container); der Host-Port
  darf nur für zugelassene Anwendungen und IPCs erreichbar sein.
- `state_path` ist z. B. `/data/jobs.sqlite`. Das persistente Volume muss
  auch nach Neustart vorhanden und für UID/GID 10001 beschreibbar sein. Ein
  Gerät darf keine laufende SQLite-Datenbank mit einem zweiten Gerät teilen.
- Keine Anwendungs-Tokens in Beispieldateien oder Images hinterlegen. In der
  IPC-Konfiguration wird je Anwendung nur der SHA-256-Hash eines separat
  ausgegebenen zufälligen Tokens hinterlegt. Rechte auf Profile und
  Maximalpriorität so eng wie nötig konfigurieren.
- `clock.trust_local` im Anlagenbetrieb weglassen bzw. auf `false` lassen.
  Setze `clock.chrony_host` ggf. auf die aus dem Container erreichbare IP
  des Chrony-Diensts **desselben IPCs**. Nutze ausschließlich den
  Monitoring-Zugang über UDP/323, aufs Container- bzw. Dienstnetz begrenzt
  (Chrony-`cmdallow` und Firewall). Ein verfügbarer externer NTP-Server
  allein beweist keine Synchronisation der lokalen Uhr; frage nicht den
  Tracking-Status eines anderen Geräts ab. Kein privilegierter Zugriff auf
  die Uhr und kein Freigeben des Chrony-Steuersockets. Auf dem Zielgerät die
  tatsächlich eingerichtete Abfrage und den daraus resultierenden
  Bereitschaftszustand prüfen; ohne gültige Tracking-Daten bleibt der
  Dienst für neue Arbeit gesperrt.
- Der Compose-Kandidat läuft nicht als root, ohne zusätzliche Fähigkeiten,
  mit schreibgeschütztem Root-Dateisystem, begrenztem temporärem Speicher
  und einem eigenen Datenvolume. Compose setzt ein CPU- und RAM-Budget,
  die App begrenzt zusätzlich Auftragsdaten, Warteschlangen und Parallelität.
  Die angegebenen Werte sind Startwerte, keine zugesagten Kapazitäten. Für den Import müssen sie mit den [unterstützten Siemens-Serviceattributen](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.04/industrial-edge-platform-operation-develop-an-application/application-design/reference/supported-top-level-docker-elements-and-their-attributes/supported-service-attributes) der Zielversion abgeglichen werden.

## Vor Produktiveinsatz belegen

1. App-Import, Installations- und Updateablauf sowie Effektivwerte für CPU,
   RAM und Speicher auf allen drei Zielgeräten dokumentieren.
2. TLS-Freigaben, gesperrte Fremd-IPC-Zertifikate, Schlüsselrotation und
   ausschließlich lokalen Zeitdienst nachweisen. Fristen bei
   Neustart und ungültiger Zeitbasis kontrolliert prüfen.
3. Persistenten Zustand bei Neustart und kontrolliertem abruptem Ausschalten
   sowie den Umgang mit vollem Speicher und Netzpartitionen prüfen.
4. Überlasttest mit repräsentativen Bildern unter gleichzeitig laufenden
   Anlagenanwendungen wiederholen, inklusive Ergebnisfristen und Auswirkungen
   auf die übrige Anlage. Ohne diese Ergebnisse bleiben Leistungs- und
   Eignungsaussagen auf den lokalen Pilot beschränkt.
