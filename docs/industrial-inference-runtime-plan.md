# DistributedEdge — Implementierungsplan für eine industrielle AI Inference Runtime

**Status:** Architekturvorschlag, noch nicht implementiert  
**Stand:** 26.12.2026  
**Basis:** `main` @ `c416895a22dd70fd65a970c550318dcad83ad68832e45c4c9bb15c20580f127d` (Drei-IPC-Pilot, PR #1 bereits gemergt)  
**Geltung:** Anforderungen und technische Entscheidungen für einen Coding-Agenten; alle neuen API-Namen, Dateipfade, Beispielmanifeste, Leistungswerte und Provider sind Entwürfe, sofern nicht ausdrücklich als Bestand gekennzeichnet.

## 1. Vision und Abgrenzung

DistributedEdge wird zu einer **standortlokalen, generischen Inferenz-Runtime mit verteilter Ausführung**. Ein Data Scientist paketiert einmal Datenmodell, Vorverarbeitung, Modell und Nachverarbeitung. Der Betrieb importiert eine geprüfte, versionierte Pipeline, weist ihr vorhandene Datenquellen und -senken zu und aktiviert sie auf freigegebenen IPCs. Die Runtime verarbeitet Einzelbilder, Tabellen, Zeitreihen und Events lokal oder lässt geeignete, zustandslose Verarbeitungsschritte auf gleichwertigen Modellinstanzen im Standortnetz ausführen. Die Anwendung erhält nachvollziehbare Resultate mit Herkunft, Modellversion und Qualitätsstatus.

### 1.1 Öffentlich dokumentierte Orientierung

Der Siemens AI Inference Server demonstriert als Industrial-Edge-Anwendung die Produktidee einer standardisierten Laufzeit für Modellpakete, Datenanbindung, Überwachung und Deployment; das AI SDK unterstützt deren Vorbereitung. Die API-Seite des SDK beschreibt Python-Komponenten und lineare Pipeline-Paketierung, einschließlich separater Komponenten bei unterschiedlichen Python-Abhängigkeiten. Quellen: [Siemens AI Inference Server Übersicht][S1], [AI SDK Deployment][S2]. Dies sind funktionale Anhaltspunkte, **keine Vorgabe für die interne Implementierung** und keine Behauptung über Siemens' Scheduler, Protokolle oder Sicherheitsarchitektur.

| Funktion | Ziel für DistributedEdge |
| --- | --- |
| Modell-Content statt neue Anwendung je Modell | Eigenes signiertes Deployment-Format; IPC-Runtime bleibt stabil |
| Datenintegration | Mapping typisierter Ports auf MQTT/REST/Dateiquellen; Siemens-Datenadapter erst nach Prüfung der konkreten öffentlichen Schnittstelle |
| Pipeline-Ausführung | Eigenständige typisierte DAG-Runtime; Start mit linearer Pipeline, anschließend Fan-out/Join |
| Versionierung und Modellverwaltung | Unveränderliche Versionen, gestufter Import, Freigabe, atomare Aktivierung und Rollback |
| Laufzeit für unterschiedliche ML-Frameworks | Ein Backend pro geprüfter Umgebung, zunächst ONNX Runtime CPU sowie Tesseract |
| Betrieb und Diagnose | Gesundheitszustand, Latenz-/Friststatistiken, Audit, UI und REST |
| Verteilungsmehrwert | Vorhandene dezentrale Verteilung aus DistributedEdge erhalten; kein zentraler Modellserver im kritischen Pfad |

Keine Quellcode-Reimplementierung anhand proprietärer Interna, kein Import proprietärer Siemens-Pakete, kein Siemens-Logo oder Kompatibilitätsversprechen. Der eigene Paket- und API-Vertrag darf sich unabhängig entwickeln. Auf Siemens Industrial Edge ist der erste Zielweg eine normal paketierte, eigenständige Anwendung, nicht der Einbau in den vorhandenen Siemens AI Inference Server. Ein separat getesteter Adapter für öffentliche APIs ist optional. Version und Hardware der Ziel-IE-Installation sind noch unbekannt. Nutzung der Marken, interne Weiterverteilung von Modellgewichten und Abhängigkeiten sowie Lizenzierung des eigenen Repos sind vor Freigabe separat zu klären. Der geprüfte Basisbaum enthält keine LICENSE-Datei; keine Open-Source-Lizenz unterstellen.

### 1.2 Zielgruppe und Produktrollen

- **Modellentwicklung:** trainiert extern (z. B. PyTorch, scikit-learn), exportiert inferenzfähige Modelle, stellt Testvektoren, Einheiten, Ressourcenbedarf, Daten-/Modelllizenz und Evaluationsbericht bereit.
- **IT/OT-Administration:** registriert Geräte, Zertifikate, erlaubte Peers, Rechenbudgets, Connector-Accounts, Import- und Modellfreigaben, Netzgrenzen.
- **Inbetriebnahme:** mappt Slots und Prozessvariablen, prüft synthetische/aufgezeichnete Daten, aktiviert nach Freigabe eine konkrete Version und beobachtet Fristen.
- **Anwendungsservice:** reicht Jobs ein oder liefert Events, konsumiert Ergebnisse, kann keine Pipeline veröffentlichen.
- **Auditor:** liest Status, Versionen, Freigaben und redigierte Ereignisse, kann nicht deployen.
- **Modellbetreiber:** beurteilt Latenz, Modellqualität (wenn Labels bekannt), Drift, Abweichungen und Rollback; entscheidet manuell über Retraining/Deployment.

### 1.3 Nicht-Ziele

Keine SPS-Echtzeit- oder Safety-Runtime, keine automatische Maschinensteuerung, kein Auto-Retraining, keine Autokorrektur der Anlage, keine ungeprüften dynamischen Python-Pakete am IPC, kein offener Paketfetch während der Inferenz, keine verteilte Trainingsplattform, keine automatische Knotenaufnahme, keine global verbindliche Flottenzuständigkeit bei Netzpartition, keine beliebige interaktive Codeausführung. GPU, OPC UA, hochfrequente proprietäre Shared-Memory-Transporte und Flottenmanagement erst nach MVP und qualifiziertem Zielsystem. Das Ergebnis bewertet/unterstützt, übernimmt aber niemals sicherheitskritische Freigaben.

## 2. Istzustand und Migrationsentscheidung

Bestandsquellen: [README](../README.md), [API](api.md), [Deployment](deployment.md), [Spezifikation](../.scratch/distributed-inference/spec.md), [ADR-0001](adr/0001-dezentrale-auftragsverteilung.md) bis [ADR-0004](adr/0004-verlaessliche-zeit-fuer-auftragsfristen.md). PR #1 wurde auf dem geprüften Main-Commit gemergt. Der bisherige Pilot hatte 26 bestandene lokale Tests. Die README beschreibt einen lokal getesteten Drei-Knoten-Aufbau mit Tesseract und simuliertem Delay; die Abnahme auf Siemens-Zielhardware steht aus. Die beim Pilot gemessenen fristgerechten Jobs und Ergebnisse sind **keine Produktionsleistungszusage**.

| Bestehende Komponente | Heute | Weiterentwicklung/Nahtstelle |
| --- | --- | --- |
| `distributededge/__main__.py` | `ThreadingHTTPServer`, Body-/Verbindungsgrenzen, mTLS | V1-Listener beibehalten, getrennte V2-Management-/Ingestion-Oberfläche mit denselben Sicherheitsgrenzen; keine Importarbeit im HTTP-Thread |
| `service.py: Node` | `submit/get/execute/profiles`, Peer-Polling, `_select`, `_dispatch`, Zielreservierungen | generischen Job-/Stage-Planer daneben implementieren, bestehende Placement- und Retry-Invarianten als Vertragstests extrahieren |
| `service.py: _job` | strikter JSON-Input mit `id,profile,priority,deadline,image`, Base64-PNG/JPEG | nicht in V1 neue Felder einschmuggeln; V2 Envelope und Payload-Verträge |
| `worker.py: Worker` | Profile `ocr`, Test-`delay`; Grenzen je Profil und IPC; Tesseract-Prozess | `Executor`-Port, Tesseract-Adapter über existierenden Worker; ONNX/Python in separat überwachten Prozessen/Containern |
| `store.py: Store` | lokaler SQLite-Speicher, pro Owner/ID Deduplikation, absolute Deadline, Retry/Finish mit Attempt-Guard, begrenzte Retention | V2 separate Tabellen/DB-Datei; Crash-Invarianten aus V1 wiederverwenden, später abstrahieren; kein Schreibkonflikt zwischen zwei Autoren |
| `transport.py: PeerClient` | feste HTTPS-Ursprünge, CA + Leaf-Pin, internes Profilpolling, synchroner Execute | V2 Task-Transport mit digestgebundener Capability, ACL, Attempt-ID und begrenzter Last; Legacy unmodifiziert |
| `clock.py` | Chrony-basierte lokale Zeitbereitschaft, fail-closed bei Fehler | gleiches Clock-Interface als Voraussetzung; Monotonic-Timeouts nur für laufende lokale Dauer, persistierte absolute Fristen beibehalten |
| `compose.yaml`, `Dockerfile` | unprivilegierter Linux-Containerkandidat mit CPU-/RAM-Grenzen | versionierte Builder- und Runner-Images, ausdrücklich freigegebene Volumes/GPU, Zielimport separat |
| `tools/pilot.py`, `tests/` | Regressionstests und Loopback-Pilot | unverändert als CI-Gate; neue Testfamilie für DAG, Import, Datenbindung, Crash, Security, Leistung |

**Bewahren:** ein annehmender IPC bleibt Job-Eigentümer; nur er darf Fristen, Versuche und publizierbare Resultate entscheiden; ausführender Peer delegiert nie weiter; fest registrierte Peers; Netzpartitionen tolerierbar für erreichbare Teilgruppen; begrenzte doppelte Rechenarbeit bei technisch unklarem Ausgang; kein automatischer Wechsel der Eigentümerschaft; keine Verlängerung der ursprünglichen Deadline nach Retry/Neustart; Status ohne Nutzdaten.

**Strangler-Migration:** zuerst V2 als opt-in Paket neben V1. V1-Verkehr, Profilkonfiguration, Endpunkte und alte Jobs bleiben unverändert. Kein transparentes Übersetzen historischer Job-IDs in V2. Ein gemeinsames nodeweites Ressourcenbudget muss CPU/RAM und Parallelität beider Protokolle umfassen; wenn es nicht konsolidiert verfügbar ist, nur einen Ausführungsmodus gleichzeitig erlauben. V1-OCR wird nach bestandenen Legacy-Vertragstests intern als Adapter wiederverwendbar. Erst nach dokumentierter Rollback-Probe darf V1 als deprecated markiert werden.

**Neue ADRs (zu implementieren, nicht vorhandene Dateien):**

| ADR | Entscheidung | Alternative / Grund |
| --- | --- | --- |
| 0005 | V2 parallel zu V1, nicht Breaking Change | reiner Rewrite hätte Regressionen der Fristen und TLS |
| 0006 | unveränderlicher Content-Digest + Deployment-Generation | Versionsstring allein ist keine Ausführungsgleichheit |
| 0007 | feste Typen + bounded DAG; statuslose Remote-Steps | beliebige dynamische Graphen/Remote-State sind schwer wiederholbar |
| 0008 | isolierte Runner, keine Inferenz mit Netzwerk oder Installationsrechten | in-process Plugins vergrößern Blast Radius und Paketkonflikte |
| 0009 | Outcome-Commit + Outbox, At-least-once für Senken | kein Exactly-once gegenüber externem Broker behaupten |
| 0010 | optionale Flottenebene, autonome IPCs | zentraler Pflicht-Orchestrator widerspricht Bestands-ADR |
| 0011 | kontrollierte Freigaben und attestierte Artefakte | automatische Laufzeitinstallation lässt Freigabe und Reproduzierbarkeit offen |

## 3. Priorisierte Anforderungen und Qualitätsziele

MUSS-Anforderungen sind bei Stufenabnahme nicht wegkonfigurierbar; SOLL-Funktionen dürfen außerhalb des MVP liegen.

| ID | Priorität | Messbares Verhalten |
| --- | --- | --- |
| R01 | MUSS | V1-Regression: bestehende Tests + Pilot unverändert erfolgreich |
| R02 | MUSS | Paketimport prüft Manifest, Hashes, Signatur, Architektur, Runtime-ABI, Schema, Limits und Rechte vor Ausführung; kein Teilimport aktiv |
| R03 | MUSS | Freigegebene Version und Datenmapping atomar aktivieren; laufender Job behält gepinnte Generation |
| R04 | MUSS | Pipeline-Port-, Daten- und Graphprüfung vor Aktivierung; ungültige Daten werden eindeutig abgewiesen, nie implizit gecastet |
| R05 | MUSS | Lokale ONNX-CPU-Pipeline (Beispiel mit Golden Vectors); bestehendes OCR als Legacy; getrennte Modell-/Runtime-Fehler |
| R06 | MUSS | REST und Replay, danach MQTT-Connector; pro Connector klar dokumentierte Zustellung, Engineering-Units und Qualitätskennzeichen |
| R07 | MUSS | Warteschlangen, Modelle, Threads, Speicher, Disk, Netzwerk und Batch-Timeouts begrenzt; kontrolliertes Überlastverhalten |
| R08 | MUSS | Job-Identität, Frist, Resultat und Resultat-Herkunft nach Neustart konsistent; nur ein beim Owner veröffentlichtes Job-Resultat |
| R09 | MUSS | CPU-Profile auf qualifizierten Peers nach identischem Ausführungsvertrag auswählbar; kein stiller Providerwechsel, keine Peer-Ketten |
| R10 | MUSS | Fail-closed bei ungültiger Zeit, Signatur, Identität oder fehlender Permission; Kommunikation ausschließlich über explizite Connectors und freigegebene Peers |
| R11 | MUSS | Health-, Readiness-, Status-, Audit- und Metrikvertrag; keine Rohdaten/Geheimnisse in Logs/Traces |
| R12 | MUSS | Offline-Betrieb nach Bereitstellung aller Artefakte, einschließlich Start/Neustart/Update ohne Internet |
| R13 | SOLL | Zeitfenster, Fan-out, deterministische keyed Joins, Event-Trigger, Multi-Rate-Eingänge, dokumentierte Missingness |
| R14 | SOLL | GPU-/heterogene Backends, mehrere Pipeline-Generationen parallel, sichere Shadow-/Canary-Updates |
| R15 | SOLL | Engineering-UI: graphische Port-Mappings, Validierung, Start/Stop, Debug mit expliziter Datenfreigabe, Audit/Rollback |
| R16 | SOLL | optionaler Standort-Asset-Manager mit signed desired state; bei dessen Ausfall kein Verlust lokaler Inferenz |

### 3.1 Leistungsbudget — Zielwerte für einen reproduzierbaren Piloten, keine Zusage

Erst einen konkreten IPC-Typ, CPU, GPU (falls vorhanden), Kernel, Storage, IE-Version, CPU-Quota, RAM, Netz und Lastprofil festhalten. Vorschlag für den CPU-Referenz-Lasttest: 2 vCPU/2 GiB Servicebudget als Beispiel, Modell-Runner-Ressourcen darin reserviert und gemessen; Images außerhalb des Datenvolumens. Input 1.000 Jobs je Versuch, 10 Jobs/s, jeweils ein kleines Modell (1–10 MiB) mit wohldefiniertem Input 64 float32-Werte oder ein getrennt gemeldeter Bildtest. Drei Aufwärmrunden, fünf gemessene Wiederholungen, mindestens ein Burst und ein 24-h-Soak. Ziel der kleinen numerischen Pipeline: >=99 % der zugelassenen Jobs vor 500 ms Deadline am Owner dauerhaft gespeichert, p95 <= 250 ms, p99 <= 450 ms; tatsächliche Limits nach Baseline mit Anlagenverantwortlichen festlegen. Keinesfalls Bild-OCR oder GPU an diesem Ziel messen, bevor deren Volumen und Kosten separat vermessen sind.

Messen: angebotene / angenommene / rechtzeitig erfolgreiche / abgewiesene / abgelaufene / fehlgeschlagene Jobs, damit Admission Control die Zahlen nicht künstlich verbessert. Separat Run-Latenz und Ende-zu-Ende-Latenz inkl. Dedupe- und Sink-Zeit sowie p50/p95/p99, Queue-Länge, Peak-RSS, CPU-Throttling, Speicherwachstum, Netzvolumen, Storage-Fsync-Latenz. Kleine Modell-Benchmark-Artefakte mit Hash und Testvektoren in repo oder freigegebenem Artefaktspeicher. Unterschiedliche Zielhardware getrennt messen; keine harte Echtzeit.

## 4. Architektur

### 4.1 Physisches und logisches System

```mermaid
flowchart LR
  DS["Modellentwicklung / Build CI"] --> B["Paket-Builder / Signierer"]
  B --> REG["Freigegebener lokaler Artefaktspeicher oder Offline-Import"]
  ADMIN["Operator UI / CLI"] --> MG["Management API"]
  REG --> MG
  PLC["SPS / Feldgeräte"] --> C["Autorisierte Connectoren"]
  CAM["Kamera / Datenquelle"] --> C
  APP["Anwendungsservice / REST"] --> I["Ingestion API"]
  C --> I
  subgraph IPC_A["IPC A: lokaler Owner"]
    MG --> VAL["Import, Verify, Registry, Activation"]
    VAL --> SUP["Runtime Supervisor"]
    I --> E["Envelope / Mapping / Admission"]
    E --> J["Job Store / DAG Coordinator"]
    SUP --> J
    J --> P["Placement / Scheduler"]
    P --> L["Lokale isolierte Runner"]
    J --> O["Result Commit / Outbox"]
    O --> SC["Autorisierte Sink-Connectoren"]
    J --> OBS["Metrics / Audit / Health"]
    SUP --> OBS
  end
  P -->|mTLS / StageTask v2| R["IPC B: freigegebener Executor"]
  R -->|Resultat, kein Weiterdelegieren| P
  SC --> RESULT["QMS / MQTT Result-Topic"]
  OBS --> MON["Optionales Standortmonitoring"]
  FLEET["Optionaler Fleet Manager"] --> MG
```

Der lokale Managementpfad hat nur während Änderungen Einfluss auf die Datenebene. Ein Knoten startet nach Offline-Wiederanlauf mit der zuletzt gültig veröffentlichten Konfiguration, sofern Vertrauensstatus und Uhr gültig sind. Eine zentrale UI ist kein Pflichtdienst. Data Plane läuft ohne externe Internetverbindung. Keine Secrets im Payload und kein globales SQL über das Standortnetz.

### 4.2 Verzeichnis- und Modulplan

Neue Pfade sind Vorschläge; alle V1-Module bleiben vorerst an ihrem Ort.

```text
distributededge/
  __main__.py service.py worker.py store.py transport.py clock.py   # Bestand
  runtime/
    contracts/  envelope.py schema.py graph.py task.py errors.py
    artifacts/  manifest.py verify.py registry.py import_service.py
    deploy/     generation.py bindings.py reconcile.py supervisor.py
    engine/     coordinator.py join.py windows.py admission.py scheduler.py
    backends/   base.py legacy_ocr.py onnx_cpu.py python_isolated.py
    transport/  v2_http.py placement.py peer_caps.py
    storage/    migrate.py db.py blobs.py outbox.py retention.py
    connectors/ base.py rest.py replay.py mqtt.py opcua_readonly.py
    api/        management.py ingestion.py auth.py health.py
    telemetry/  metrics.py audit.py logs.py
  sdk/          pack.py validate.py inspect.py simulate.py sign.py cli.py
  ui/           (separater Build für statische Assets, ab Stufe 6)
schemas/v2/     manifest.schema.json envelope.schema.json ...
examples/runtime/   numerics/  mqtt/  ocr/  mapping/
tests/runtime/ unit/ integration/ contracts/ failure/ security/ perf/
deploy/runtime/  compose.cpu.yaml compose.gpu.yaml ...
docs/adr/        0005 ... 0011 ...
```

Technologieentscheidung für MVP: bestehendes Python 3.12 beibehalten. Pydantic/JSON Schema oder äquivalente strikte Typprüfung; FastAPI/ASGI als optionaler V2-HTTP-Adapter, wenn Security-/Backpressure-Gates erfüllt sind; keine mehreren ASGI-Worker, die denselben lokalen Runtime-/SQLite-Owner erzeugen. Management- und Ingestion-Threads kommunizieren über lokale Service-Interfaces. V1 benötigt weiterhin keine neue ML-Abhängigkeit, sofern Runtime-Extras nicht installiert sind. ONNX Runtime CPU in digestgebundener Ausführungsumgebung; erst nach Zielmatrix-Pin GPU-Variante. Für Backend-Isolation eigene Prozess-/Containerschicht, keine ungeprüfte Host-Docker-Socket-Freigabe. Direkte lokale HTTP/mTLS-Integration mit vorhandenen Peers, nicht Kubernetes/Kafka als Voraussetzung. SQLite und Content-Addressed Storage für MVP. Interfaces in Domänenmodulen, keine Abhängigkeit von FastAPI/Pydantic in der Engine. Sämtliche externen Library-Versionen im reproduzierbaren Build locken; Kompatibilitätsmatrix statt unbestimmtem „latest“.

## 5. Domänenmodell, Daten und Pipeline-Vertrag

### 5.1 Identitäten, Version und Ausführungsvertrag

| Eintrag | Semantik |
| --- | --- |
| `artifact_digest` | SHA-256 über kanonisches Inhaltsmanifest; dieses referenziert jedes enthaltene Objekt mit SHA-256, Größe, Typ; Signatur bindet Manifest + Kontext |
| `pipeline_id@semver` | lesbarer Name; gleiche Version darf nie unterschiedlichen Digest bezeichnen |
| `deployment_id, generation` | stationäre Instanz und monotone Generation (Pipeline-Version + Bindings + Ressourcenvorgaben + Policy-Digest); Import und Aktivierung getrennt |
| `execution_digest` | exakte remote-fähige Step-Semantik: Modellgewichte, Code/Operator, Vor-/Nachverarbeitung, Portschemas, Runtime-/Backend-ABI, numerische Policy (z. B. Toleranz/Präzision), Seed-Policy |
| `owner_node, owner_app, job_id` | logischer Auftrag bei genau einem Eigentümer |
| `stage_instance_id, attempt_id` | deterministische ID aus Job, Graphnode und Partition/Loop-freier Instanz; unique Attempt-Token des Owners mit Fence |
| `event_id, source_id, source_epoch, sequence` | Wiederholungsschlüssel der Quelle; Sequenzneustart erfordert neuen Epoch-Wert |
| `correlation_id, entity_id, asset_id` | Zusammenführen nur innerhalb fachlich zugelassener Entitäten |
| `event_time, ingest_time, available_at` | Zeitpunkt des Prozesses, erste serverseitige Aufnahme, früheste verfügbare Information; UTC und deklarierte Genauigkeit |
| `deadline_at` | vom Owner akzeptierte absolute UTC-Frist; wird bei keinem Retry erneuert |
| `schema_id@version` | unveränderlicher Typvertrag inkl. Semantik; major bei inkompatiblen Änderungen |

Die Laufzeit vergleicht bei gleicher Job-ID den Hash einer **kanonischen** Anfrage einschließlich referenziertem Content, Deployment-Generation, Deadline, Priorität und fachlichen Parametern. Server-seitig ermittelte Felder (z. B. Empfangszeit, Trace-ID, attempt) werden nicht einbezogen. Bei erster Annahme wird die Generation serverseitig aufgelöst und festgeschrieben; wiederholte Einreichung mit demselben Alias wird zuerst gegen die gespeicherte Auflösung validiert, nicht gegen einen inzwischen aktualisierten Active-Pointer. Optional verlangt die Schnittstelle explizite Generation, damit Client/Manager Übergänge erkennen. Ist der Dedupe-Eintrag bereits gemäß Retention entfernt, gilt der Request nicht mehr automatisch als Wiederholung; ein zweiter Verarbeitungsdurchlauf ist möglich. Für fachliche Dedupe darüber hinaus muss die Anwendung stable ID und eigene angemessene Retention nutzen.

### 5.2 Datentypen und Envelope

Ports sind typisiert; keine bloße Übergabe beliebiger Python-Objekte über Prozesse. Plan für Data Plane: kleine Metadaten als JSON (strikte JSON-Schema 2020-12-Untermenge; nichtfinite Zahlen zurückweisen); binäre Payloads über begrenzte Blob-Handles, anfangs Inline-Base64 nur für kleine REST-Daten. Blob-ID ist Content-Digest plus ownerbezogene Zugriffsfreigabe. Gleicher Digest verleiht Dritten keine Leseberechtigung. Keine vom Client vorgegebenen Filesystem-Pfade oder URLs dereferenzieren.

| Datentyp | Format und Zusatzfelder | Invarianten |
| --- | --- | --- |
| scalar | bool/int64/float32/64/string/enum; optionale Unit | Range, Nullability, max string bytes; NaN/Inf ausgeschlossen |
| record/table | Arrow IPC (später), für kleine MVP-Records JSON-Objekte | Spaltenname, DType, Schema, Kategorie-Domain, Unit, nullable; unbekannte Kategorie Policy |
| tensor | little-endian contiguous bytes + shape/dtype/layout | dimension cap + checked product; bytes = Elementanzahl × Breite; keine Object-/Pickle-DTypes |
| series | Tensor/Record, [Zeitpunkte,Kanäle], timestamps bzw. Start+Rate, mask | Kanalliste, Units, monotone Zeit innerhalb Partition, irregular/missing explizit |
| image | PNG/JPEG im MVP, Format-/Farbkanal-/Abmessungsmetadata | decoded-pixel budget, EXIF-Policy, max encoded/decompressed bytes; optional RGB/BGR-Layout für Tensor |
| events | schema-versionierte Records; event kind, source seq, event/ingest time, correlation | keine globale Ordnung über Quellen; max nesting und payload bytes |
| result | typisierte Werte, Qualität, Unsicherheit falls Modell liefert, status/error | Keine erfundene Konfidenz; fehlend ≠ 0; Modell-/Generation-Provenienz |

Beispiel eines geplanten kleinen REST-Envelopes (keine existierende V2-API; Deadline für Live-Test ersetzen):

```json
{
  "schema_version": "2.0",
  "job_id": "job-20261226-0007",
  "deployment": {"id": "quality-demo", "generation": 4},
  "event": {
    "source_id": "replay-station-a", "source_epoch": "demo-2026-12-26",
    "event_id": "e-0007", "sequence": 7,
    "event_time": "2026-12-26T09:00:00.000Z",
    "entity_id": "synthetic-product-7", "asset_id": "test-asset"
  },
  "deadline_at": "2026-12-26T09:00:00.500Z",
  "priority": "normal",
  "inputs": {
    "features": {"schema": "demo.features@1.0.0", "value": {"x1": 0.6, "x2": 1.2}}
  }
}
```

Der Owner setzt Auth-Identität, `ingest_time`, akzeptierte Verfügbarkeit, Hash, Entscheidung über Generation und Trace-ID selbst. Für Replay wird der Modus getrennt markiert; er nutzt historische event_time, aber einen kontrollierten Testclock oder eine neue Replay-Deadline und keine live angeschlossene Senke. Ein Replay darf niemals unbemerkt als Live-Quelle erscheinen. Eingangs-Schema und interne Normalform unterscheiden; Unit-Conversion/-Roundings nur durch explizite Mappingoperatoren. Fehlende Werte mit Maskierung oder Reject, nicht automatisch nullen. `available_at` vom Connector nach tatsächlicher Ankunft festsetzen oder vertrauenswürdige Quellmetadata prüfen. Nicht garan­tieren, dass Zeitstempel allein Messqualität beweisen.

### 5.3 Pipeline-DAG

Eine Pipeline ist eine endliche, gerichtete, azyklische Datenflussbeschreibung. Ein Modell im Inneren darf eigene RNN-/rekurrente Berechnung haben, aber die Orchestrierung hat keine dynamischen Schleifen. Runtime-Kern:

- Nodes sind benannte Operatoren mit Portschemas, dediziertem Timeout, max parallelism, Ressourcen, State-/Determinismus-/Privacy-Klasse und Failure Policy.
- Kanten referenzieren genau Output- und Inputports. Jede erforderliche Eingabe hat genau eine Quelle; Mehrfachquellen nur beim expliziten Join.
- Pipeline-Input/-Output sind ebenfalls Ports. Fan-out bedeutet referenzgezählte immutable Blobs, nicht unkontrolliertes Kopieren.
- Compiler/Validator erzeugt stabile topologische Ordnung. Zyklus, unverbundene erforderliche Ports, unbekannter Operator, unpassende SemVer/ABI, unerlaubte DType-/Shape-/Unit-Konversionen, unbounded Join/Fanout und nicht deklarierte Capability führen zu Import-/Deploymentfehlern.
- Jeder Job wird einer unveränderlichen DAG-Version und einer Topic-/Mapping-Generation zugeordnet. Async-Futures nie unter globalem Lock warten. Erfolgsstatus erst nach allen erforderlichen Sink-Outputs und Owner-Commit; optionale diagnostische Zweige dürfen nur gemäß explizitem Manifest fehlen.
- Fehlermodi pro Node: `fail_job` (Standard), `skip_optional` nur wenn nachgelagerter Port optional und Fehler explizit maskiert, `retry_technical` mit begrenzter ursprünglicher Frist. `continue` mit erfundenem Resultat nicht zulässig. Keine Seiteneffekte in rechenbaren Steps.
- State: zunächst per Job vollständig lokal und rein funktional. State über Events/Produkte wird ab S3 per Partition-Key genau einem lokalen Owner und Generation zugeordnet. Checkpoints versionieren und an Commit koppeln. Kein Remote-Transfer eines laufenden Zustands, kein paralleles Schreiben derselben Partition. Nach Reset, Verlust, Lücke oder Schemawechsel Qualität markieren und Warm-up neu starten; für Modellwechsel State-Migration in isoliertem, getesteten Format, sonst explizite Neuinitialisierung.

### 5.4 Konkretes Manifest (eigener Entwurf, nicht Siemens-Format)

```yaml
manifest_version: "2.0"
pipeline:
  id: quality-demo
  version: 1.0.0
  inputs:
    features: {schema: demo.features@1.0.0}
  outputs:
    quality: {schema: demo.prediction@1.0.0}
runtime:
  abi: de.runner/1
  platform: linux-amd64
  min_runtime: "0.2.0"
  max_job_bytes: 1048576
nodes:
  normalize:
    operator: builtin.normalize.v1
    config_file: config/scaling.json
    inputs: {x: demo.features@1.0.0}
    outputs: {x: demo.f32tensor@1.0.0}
    state: none
    placement: local
    timeout_ms: 20
    resources: {slots: 1, memory_mib: 32}
  predict:
    operator: onnx.cpu.v1
    model: models/demo.onnx
    backend_environment: cpu-onnx
    inputs: {x: demo.f32tensor@1.0.0}
    outputs: {scores: demo.scores@1.0.0}
    state: none
    placement: site_allowed
    data_class: site_internal_demo
    max_attempts: 2
    timeout_ms: 150
    resources: {slots: 1, memory_mib: 256}
  decision:
    operator: builtin.threshold.v1
    config_file: config/decision.json
    inputs: {scores: demo.scores@1.0.0}
    outputs: {y: demo.prediction@1.0.0}
    state: none
    placement: local
    timeout_ms: 20
    resources: {slots: 1, memory_mib: 32}
edges:
  - {from: "input.features", to: "normalize.x"}
  - {from: "normalize.x", to: "predict.x"}
  - {from: "predict.scores", to: "decision.scores"}
  - {from: "decision.y", to: "output.quality"}
routing:
  join: none
  default_priority: normal
  max_deadline_ms: 500
  overflow: reject
verification:
  golden_vectors: tests/golden.json
  output_tolerance: {abs: 0.00001, rel: 0.0001}
```

Manifest ist die für Menschen lesbare Ansicht; Builder erzeugt aus geprüfter YAML (keine unsicheren Tags, Alias-/Depth-Limits, keine doppelten Keys) deterministisches kanonisches JSON, sortiert Referenzen und fügt den vollständigen Inhaltsindex, die Schema-Digests und Ausführungs-Digests pro Node hinzu. YAML-Demo zeigt keine echten Artefakte/Signaturen; eine generierte Implementierung muss gegen ein tatsächliches JSON-Schema validierbar sein. Schema-Patch in derselben Paketversion ist verboten. Zusätzliche Versionsgrenzen und Ressourcen werden bei Build/Import/Start jeweils geprüft.

```mermaid
flowchart LR
  in1["REST / MQTT record"] --> norm["normalize: local"]
  norm --> pr["predict: local or allowed peer"]
  pr --> post["decision: local"]
  post --> commit["Owner atomic result commit"]
  commit --> out["Read API / Outbox"]
  pr -->|technical failure| ret["Bounded retry at same deadline"]
  ret --> pr
  ret -->|no time / attempts| fail["Terminal error, no fabricated result"]
```

Die Retry-Kante ist **Control Flow** außerhalb der DAG, nicht eine Kante des deklarativen Datenflusses. Eine spätere Mehrsensor-Pipeline hat beispielsweise unabhängige Feature-Operatoren pro Kanalgruppe plus Join über `asset_id, entity_id, window_id`; nur der Owner führt den Join aus.

### 5.5 Austauschbare Schnittstellen (Pseudocode, Zielentwurf)

```python
class ArtifactVerifier(Protocol):
    def verify(self, bundle: ReadOnlyBundle, policy: TrustPolicy) -> VerifiedManifest: ...

class ArtifactRegistry(Protocol):
    def stage(self, artifact: VerifiedManifest) -> ArtifactDigest: ...
    def acquire(self, digest: ArtifactDigest, owner: Principal) -> ArtifactLease: ...
    def release(self, lease: ArtifactLease) -> None: ...

class GraphCompiler(Protocol):
    def compile(self, manifest: VerifiedManifest,
                bindings: BindingRevision) -> CompiledGraph: ...

class Connector(Protocol):
    async def start(self, bindings: BindingRevision, emit: IngestCallback) -> None: ...
    async def pause(self) -> None: ...
    async def close(self) -> None: ...
    def health(self) -> ConnectorHealth: ...

class Sink(Protocol):
    async def publish(self, event: OutboxEvent, timeout_s: float) -> PublishAck: ...

class Executor(Protocol):
    async def prepare(self, step: StepArtifact, limits: ResourceBudget) -> RunnerHandle: ...
    async def warmup(self, handle: RunnerHandle, vectors: GoldenVectors) -> WarmupResult: ...
    async def infer(self, handle: RunnerHandle,
                    inputs: TypedPorts, context: RunContext) -> TypedPorts: ...
    async def cancel(self, attempt: AttemptId) -> None: ...
    async def close(self, handle: RunnerHandle) -> None: ...
    def capabilities(self) -> RunnerCapabilities: ...

class PlacementPolicy(Protocol):
    def rank(self, task: ReadyStage, eligible: list[PeerCapability],
             reservations: ReservationSnapshot, budget: RemainingBudget) -> list[Target]: ...

class JobJournal(Protocol):
    def accept(self, request: ValidatedRequest) -> AcceptResult: ...
    def lease_stage(self, stage: StageId, target: Target) -> AttemptLease: ...
    def commit_stage(self, attempt: AttemptLease, outputs: CommittedBlobs) -> CommitStatus: ...
    def complete_with_outbox(self, job: JobKey, result: InferenceResult) -> CommitStatus: ...

class PeerTransport(Protocol):
    async def capabilities(self, peer: PeerId) -> PeerCapabilities: ...
    async def execute(self, peer: PeerId, stage: StageTaskV2) -> StageResultV2: ...
```

Separate Sinks/Connectors/Lifecycle vom Executor: der Modellcode kennt keinen Broker, keine SPS-Zugangsdaten, keinen Job-Store. Domänenfehler `InvalidSchema`, `UnsupportedArtifact`, `IncompatibleTarget`, `AdmissionRejected`, `DeadlineExceeded`, `TechnicalFailure`, `ClockUnready`, `QuotaExceeded` mit maschinenlesbarem Code und redigierter öffentlicher Fehlermeldung. Während der Implementierung jeweils FakeAdapter für deterministische Testcases erstellen.

## 6. Modell-Paketierung, SDK und Offline-Deployment

### 6.1 Deterministisches Content-Paket

Neues Format `.depkg` (z. B. ZIP, Dateiformat eigenständig definieren und versionieren). Erst Version 2.0 akzeptieren, unbekannte Major fail-closed. Ein Bundle beinhaltet weder Standortzugangsdaten noch operativen Deployment-Zustand:

```text
quality-demo-1.0.0.depkg
  manifest.json                # kanonische Semantik + vollständiger Inhaltsindex
  manifest.sig                 # Signatur Envelope + Key-ID + Signaturzweck
  schemas/                     # gebundene Portschemas
  config/                      # Modell-/Pre-/Postprocessing Parameter
  models/demo.onnx             # ONNX, erlaubte Opset / externe Data-Refs geprüft
  environments/cpu-onnx.json   # Runner-Image-Digest, ABI, Hardware, wheellock-Digest
  tests/golden.json            # Eingaben, erwartete Ausgaben, Toleranzen
  sbom.spdx.json               # Inventar und Lizenz-Nachweise
  model-card.md                # Herkunft, Eignung, Limits, Trainingsdatenhinweise
```

Inhaltsindex behandelt jede nicht reservierte Datei als Objekt mit normalisiertem Pfad, SHA-256, Byte-Länge, Format. Signatur und Manifest selbst sind reserviert, Manifest-Hash ist Paket-Identität. Builder darf die Dateireihenfolge, Zeitstempel und Kompression normalisieren, um reproduzierbare ZIP-Bytes zu erzielen; eigentliche Content-Identität hängt nicht von der ZIP-Kompression ab. Hash allein beweist keine Authentizität: Signatur gegen lokal gepflegte Trust Roots und erlaubte Signer-Zwecke verifizieren. Ed25519 mit geprüfter Library oder bereits am Standort zugelassene PKI-Signatur (Entscheidung S0), kein eigener Kryptoalgorithmus. Signier-Key nicht auf dem Edge-Gerät. Schlüssel-Rotation und Widerruf in separater, versionierter, signierter Vertrauensliste einschließlich Offline-Revocation-SLA; bei überaltertem Trust-Bundle keine neuen Deployments, laufendes approved System gemäß expliziter Standortpolicy sicher anhalten oder weiterbetreiben. Diese Policy kann nicht vom importierten Paket geändert werden.

Artefakt für CPU/GPU derselben Modellfamilie ist nicht automatisch numerisch austauschbar. Runtime prüft auch Backend-/Provider-/Opset-Version, CPU-ISA, glibc/Python-ABI, GPU-Treiber/VRAM und passende Modell-/Preprocessing-Formatversion. Golden Vectors vor Aktivierung prüfen; Providerwechsel nur nach separat bestandener Vergleichsprüfung und expliziter Allowlist. Modellformat mit nativen Operatoren, Python oder custom op ist Code-Ausführung; ONNX ist nicht automatisch vertrauenswürdig.

### 6.2 Builder-Workflow und geplante CLI

1. Entwickler definiert Typed Ports, Pipeline und Golden Vectors, trainiert/exportiert außerhalb Edge. Erlaubte Serialisierung bevorzugt ONNX / Safetensors plus geprüften Code; **pickle/joblib/unvertrauenswürdiges torch.load nicht zulassen**. Native/custom Ops müssen ein geprüftes Runner-Image besitzen.
2. Build löst transitive Abhängigkeiten ausschließlich in freigegebener Umgebung. Fixiert Python/Plattform-Tags, Hashes, Systempaket- und Runtime-Image-Digests. Internen Wheelhouse-/Registry-Transport nach Standortpolicy. Kein `pip install` beim Pipeline-Start. Falls Python-Plugin: separater Build mit geprüftem Lock, ausschließlich freigegebene Wheels, `--no-index --require-hashes` beim Image-Build aus lokalem Wheelhouse; keine sdists oder Install-Skripte aus ungesichteter Quelle. SBOM- und CVE-Prüfung mit dokumentierter Exception bei OT-Freeze.
3. Validator prüft statische Pipeline, Schema, Budget und Referenzen. Golden-Vectors im clean runner ohne Internet ausführen.
4. Signierung auf Build-/Freigabesystem. Review bindet Digest, Lizenz, Bild-/Modelltests und Zielliste.
5. Import über lokale Datei oder zugelassene Registry außerhalb des Produktionsdatenpfads. Offline-Dateiimport ermöglicht deployment ohne Cloud. Gemanagte Download-Schnittstelle erhält feste erlaubte Registry-Referenzen, niemals URLs aus Pipes/Daten.
6. Importer führt Größen-/Anzahl-/Zip-Bomb-Limits, keine Symlinks/hardlinks, absolute Pfade, `..`, Duplikate (auch case-normalisiert), Pfade außerhalb Root, verschachtelte Archive, unerlaubte DTypes/Modelldaten-Referenzen durch. Transaktion: Stage temporär auf demselben Volume, Hash-Check streamen, verifizieren, fsync + atomarer Rename nach CAS, danach Registry-Commit. Crash-Orphans quarantänisieren/GC, nie unvollständiges Paket ladbar machen.
7. Operator bindet Pipeline an lokale Quellen/Senken und Limits; Paket darf keine Connector-Secrets und kein selbst gesetztes Netzwerkziel mitbringen.
8. Warmup auf lokal erlaubter Hardware oder freigegebenem vorbereiteten Peer, Aktivierung erst nach Health, Golden Vectors und überprüfter Binding-/Policy-Revision.

```bash
# Entwurf, diese Befehle müssen implementiert werden
de-sdk validate examples/runtime/numerics/pipeline.yaml
de-sdk simulate examples/runtime/numerics/pipeline.yaml --vectors tests/golden.json
de-sdk pack examples/runtime/numerics --output quality-demo.depkg
de-sdk inspect quality-demo.depkg --format json
de-sdk sign quality-demo.depkg --key-ref build-signer-id
de-runtime artifact import quality-demo.depkg
de-runtime deployment validate quality-demo --bindings /config/demo.bindings.json
de-runtime deployment prepare quality-demo --generation 4
de-runtime deployment activate quality-demo --generation 4 --expect-generation 3
de-runtime deployment rollback quality-demo --to-generation 3 --expect-generation 4
```

Der Key-Ref dient dem freigegebenen Signiermechanismus, nicht Passwort-/Key-Material auf Kommandozeile. UI/CLI verwenden dieselben API-Operationen mit Operator-Autorisierung, kein Bypass über lokale SQL-Änderung.

### 6.3 Zustandsautomaten und Rollout

```mermaid
stateDiagram-v2
  [*] --> Uploaded
  Uploaded --> Verified: hash + signature + policy
  Uploaded --> Quarantined: invalid or incomplete
  Verified --> Prepared: schemas + resources + bindings
  Prepared --> Warmed: runner health + golden vectors
  Prepared --> Quarantined: incompatible runtime
  Warmed --> Active: approved generation CAS
  Active --> Draining: stop or generation switch
  Draining --> Retired: pinned jobs finished or expired
  Active --> Degraded: repeated runtime failures
  Degraded --> Active: bounded verified restart
  Degraded --> Draining: rollback approved
  Retired --> Prepared: reactivation requested
  Quarantined --> [*]
```

Artifactstatus und Deploymentstatus sind technisch getrennte Tabellen; Diagramm zeigt die aus Bedienersicht wirksame Sequenz einer Generation. Garbage Collection nur, wenn weder aktive, vorbereitete, per Job referenzierte noch per Rollback-/Audit-Policy geschützte Artefakte existieren. Nicht verfügbare vorherige Generation darf kein scheinbares Rollback bestätigen.

```mermaid
sequenceDiagram
  participant Operator
  participant API as Management API
  participant Registry
  participant Runner
  participant Journal as Local Journal
  Operator->>API: import signed bundle
  API->>Registry: stage and verify immutable digest
  Registry-->>API: verified digest or rejection
  Operator->>API: validate and prepare binding revision
  API->>Runner: prepare + resource reservation + warmup
  Runner-->>API: health and golden vector result
  Operator->>API: activate expected generation
  API->>Journal: compare and swap active generation
  Journal-->>API: committed generation
  API-->>Operator: active + audit identifier
  Note over Journal,Runner: In-flight jobs keep old pinned generation
```

Atomarer Active-Pointer pro Deployment mit Compare-and-Swap. Prepare darf ohne Commit keinen Live-Input konsumieren. Bei Mangel an RAM für Blue/Green-Parallelbetrieb kontrolliert drain/stop alter Version vor Warmup neuer Version; Downtime vorab anzeigen, keine unsichere Überbuchung. Shadow verarbeitet ausschließlich kopierte/zugelassene Daten und **publiziert keine Produktionsergebnisse**. Canary spätere Stufe: stabile Hash-Verteilung nach Entität, keine vermischten Zustandssequenzen für eine Entität, klarer Vergleichszeitraum, Grenzen für Fehler- und Latenzregression, manueller Rollback. Versionsrollback stellt Konfiguration und Modell wieder her, aber nicht implizit ältere Hardware-/Sensor-Zustände. State-Checkpoint-Kompatibilität muss separat überprüft werden.


## 7. Connectoren, Variablenmapping und Streaming

### 7.1 Quelle/Transport/Datenschema/Trigger trennen

```mermaid
flowchart LR
  Raw["Transport message"] --> Dec["Decoder + byte limits"]
  Dec --> QC["Schema, timestamps, quality"]
  QC --> Map["Binding rev: explicit conversion"]
  Map --> Win["Event trigger or bounded window"]
  Win --> Dedup["Stable job key, admission, dedup"]
  Dedup --> DAG["Pinned pipeline generation"]
  DAG --> Out["Output binding + outbox"]
```

Der Dataset-/Topicname ist kein Datentyp. Ein Connector ist ein freigegebener Adapter mit klarer Auth-, QoS-, Reconnect- und Fehlersemantik. Mapping ist deklarativ und revisionsgebunden; keine eval-/SQL-/Shell-Ausdrücke aus importiertem Paket. Der Importer zeigt für jede Verbindung Input, Output, Datentyp, Unit, Zeichen-/Byte-/Shape-Grenzen, Transformation, Quality Policy und Ausführungsberechtigungen.

| Connector | Stufe | Ingress & Trigger | Fehler- und Sicherheitspolitik |
| --- | --- | --- | --- |
| REST Push / Poll Results | S1 | einzelne Requests; Batch erst später | HTTP Auth, 202 erst nach Commit, 429/503 mit begrenzter Retry-After, explizite Idempotenz |
| File Replay | S1 | freigegebene lokale Read-only Fixtures | keine frei wählbare Pfadauflösung; deterministische Reihenfolge, kontrollierter Testclock, niemals Live-Sink |
| MQTT (z. B. standortlokaler Broker) | S3 | Subscribe auf expliziter Topic-Allowlist; Regeltrigger/Fenster; Senke eigenes Topic | TLS, pro Verbindung Rechte, QoS 1 At-least-once und durable Dedupe, kein Exactly-once behaupten |
| MQTT-Datenbusprofil für Siemens | S5/7 | eigener Decoder für freigegebene reale Databus-Version | echtes Payload-Schema und Zugriffsmodell aus Zielversion dokumentieren; keine erfundene native Kompatibilität |
| OPC UA | S7 | read-only Subscription oder abfragebasierte Daten | SignAndEncrypt nach freigegebener Konfiguration, Serverzertifikat pinnen, NodeId-Allowlist, Quality/SourceTimestamp; keine SPS-Schreiboperation |
| Vision/Camera | S7 | zunächst Dateireplay/REST, später öffentliche zugelassene Kamera-API | Image budget, Frame-/Camera-ID, Zeitstempel; Hochleistungs-/Shared-Memory-Ziel erst nach Hardwaretest |
| Export | S3/7 | typisierter Result-Topic/REST; optional lokale file spool | Outbox, Empfänger-Idempotenz, Größe/Retention; keine unvalidierten externen URLs |

MQTT-QoS 1 bedeutet mögliche Duplikate. Connector darf fachliches Event nicht anhand Broker-Packet-ID allein identifizieren (Session/Reuse). Verbindliche externe Event-ID bevorzugen; wenn nicht vorhanden, mit Quellen-Epoch und dokumentierter Sequenz erzeugen, sonst nur begrenzte Best-Effort-Dedupe kennzeichnen. Confirm/Ack erst nach durable Admission/Dedupe bzw. nach explizitem Reject/Dead-Letter gemäß Policy; Session-/Clientbibliothek so konfigurieren, dass automatische frühe ACKs nicht unerkannt das Durable-Arrival-Versprechen brechen. Wenn Broker oder Client keinen passenden Ack-Modus ermöglicht, diese Integration als nicht durable kennzeichnen und nicht für den zuverlässigen MVP-Pfad freigeben. Bei längerem Disconnect wiederverbinden mit Backoff/Jitter, Session-Expiry/Persistence standortspezifisch prüfen; Retained-Messages nicht als neue Produktionsereignisse behandeln, außer der Bindung ist dieser Snapshot-Modus ausdrücklich zugeordnet. Schema-/Berechtigungsfehler nicht endlos zustellen. Interne DLQ speichert nur nötige Referenz und redigierten Fehler, keine unbegrenzte Rohdatenhaltung.

### 7.2 Mapping-Revision (anzulegender Konfigurationsentwurf)

```yaml
binding_version: "2.0"
deployment_id: quality-demo
revision: 12
inputs:
  features:
    connector_ref: mqtt-site-local-prod-read
    topic: demo/station-a/features
    format: json
    selector: payload.features
    source_schema: demo.features.raw@1.0.0
    target_schema: demo.features@1.0.0
    event_id_field: event_id
    timestamp_field: event_time
    entity_field: product_id
    max_payload_bytes: 4096
    quality_policy: reject_bad
    mapping:
      x1: {from: pressure_bar, unit_in: bar, unit_out: bar}
      x2: {from: position_mm, unit_in: mm, unit_out: mm}
    trigger: on_event
outputs:
  quality:
    connector_ref: mqtt-site-local-results-write
    topic: demo/station-a/quality
    retain: false
    qos: 1
    max_age_ms: 5000
```

Referenznamen sind lokale, vom Administrator hinterlegte Connector-IDs. Keine Credentials im YAML; SecretRef wird nur im Connector-Prozess aufgelöst. Keine automatische Erfindung der Feldnamen oder physischen Einheiten in der Anlage. Beispiel-Topics sind bewusst `demo/`, für Pilot niemals auf produktive SPS-/Command-Topics schreiben. `selector` ist Teil einer beschränkten Pfad-Grammatik, nicht ausführbarer Code. Mappings sind eine eigene signierte bzw. operatorgebundene Revision und dürfen nicht durch Modellentwickler ohne lokalen Review aktiviert werden.

### 7.3 Temporal/Event-Funktionen (Stufe S3, nicht Voraussetzung von S1)

- Trigger pro Input-Event oder durch expliziten Aggregator: Zeitfenster (tumbling/sliding), letzte N Samples oder geschlossenes Prozess-/Produktsegment mit Ende-Event. Rate/Batch-Limits im Manifest und in Standort-Policy. Fixed Window, z. B. 128 Punkte × 8 Kanäle, ist nicht dasselbe wie 128 beliebige Nachrichten.
- Window-Key = `deployment_generation, source/group, asset_id, entity_id, window_id`. Für Multi-Stationen Product-ID und Asset-ID nicht vermischen; bei Rework explizit visit-ID. Eingänge nur gemäß vorgängig konfigurierter Zuordnung; nie „nächstgelegenes“ fremdes Teil verwenden.
- Event-Time-Verarbeitung mit pro Quelle dokumentierter Allowed-Lateness und Watermark, begrenztem Joinpuffer und End-of-stream/Timeout. Ereignisse später als Wasserzeichen werden nach Policy verworfen/diagnostiziert oder getrennt reprocessiert, niemals stillschweigend in ein schon veröffentlichtes Resultat eingerechnet. Korrekturen wären neue Resultatrevisionen, für MVP kein automatisches Updating.
- Join nach benanntem Key und Vollständigkeits-/Deadline-Regel. Fan-in wartet auf definierte Eingänge; bei Missingness entweder `fail_job` oder Modell mit expliziter Maske und geprüftem Missingness-Verhalten. `available_at <= decision_cutoff` verhindert Verwendung später bekannt gewordener Daten (insb. Qualitätsergebnis erst nach Messung). Historisches Replay muss As-of-Verfügbarkeit respektieren. Ein nachträglich vervollständigter Zeitstrahl ist kein Nachweis realer Online-Qualität.
- Multi-Rate-Resample als expliziter Operator mit Einheit und Kausalität: Hold/nearest-past/Interpolation nur nach definierter Informationserlaubnis; keine Nutzung zukünftiger Messwerte bei Online-Entscheidung. Fehlende/übersprungene Events und Clock-Qualität mit Resultat transportieren.
- Persistieren minimalen lokalen Window-State/Offsets bei entsprechender zugesagter Reproduzierbarkeit. Wenn nur In-Memory-Konfiguration gewählt, Verlust bei Neustart sichtbar markieren und neue Warm-up-Phase. State-Restore muss zu derselben Mapping-/Pipeline-Generation passen. Bei unplausibler Zeit keine neuen Fenster finalisieren und keine falschen deadlines berechnen.

## 8. Jobausführung, Deadline und verteiltes Scheduling

### 8.1 Admission, Scheduler und Supervisor

Ein Task wird nur angenommen, wenn Auth/Schema/Inputs gültig, aktive Generation verfügbar, Uhr plausibel, Deadline in erlaubtem Korridor und Budget für Job, erwartete Blobs und Abschlusszustand reservierbar sind. Persistenzfehlschlag ist keine Annahme. Der Owner plant nur bereite Steps; topologische Dependencies und immutable Inputs werden beim Job-Accept fixiert. Der Scheduler nutzt pro Node/Deployment/Anwendung Grenzen und Reservierungstabellen, um den vorhandenen Single-IPC-Schutz aus V1 nicht durch mehrere Modelle zu umgehen.

Queue-Wahl: gewichtete Priorität mit Aging und per-App-Limits in Anlehnung an V1, innerhalb Klasse Deadline/FIFO als reproduzierbarer Tie-Break; keine harte Echtzeit. Vor Einplanung verbleibende Zeit prüfen. Für Batchfähige zustandslose Modelle nur gleiche Execution-Digests und kompatible Shapes zusammenlegen; Batch-Size ≤ konfigurierter Maximalwert, Delay durch kleinste verbleibende Frist aller enthaltenen Tasks begrenzt; Ergebnisse korrekt nach Job/Stage demultiplexen. Kein Batch für stateful per-Key Operatoren oder wenn Fairness/Deadline leidet. Begrenztes paralleles Multi-Model Serving; bei Speicherknappheit keine opportunistischen unbegrenzten Loads.

Überlastpolitiken pro Inputtyp: REST `429 overloaded` mit begrenzter Wiederholbarkeit, kein ACK einer nicht durable gespeicherten MQTT-Arbeit bei temporärer Last (sofern Transportkontrakt dies erlaubt), `drop_oldest`/Sampling ausschließlich für explicitly lossy Telemetrie, niemals für diskrete Qualitätsereignisse ohne explizite Betriebsentscheidung. Verlust-/Reject-Metrik darf nicht durch Downsampling verschwinden. Per Fan-out die maximale Vermehrung bei Compile und Laufzeit deckeln. Budget getrennt für encoded/decoded bytes, Queue/Blob/In-flight und Storage/WAL. Queue begrenzt gleichzeitig count und bytes, semaphorbasierte Backend-Parallelität, OS-cgroups für harte Ressourcen. Abschaltmodus stoppt zuerst Ingress, drain bis Frist, beendet isolierte Runner, persistiert Terminalzustand bzw. sichere Wiederanlaufmarkierung, schließt Connectoren.

```mermaid
stateDiagram-v2
  [*] --> Accepted: durable commit
  Accepted --> Waiting: dependencies or slots
  Waiting --> Running: lease and time budget
  Running --> Waiting: technical retry allowed
  Running --> Succeeded: owner result commit + outbox
  Running --> Failed: permanent error or attempts exhausted
  Waiting --> Expired: original deadline elapsed
  Running --> Expired: deadline elapsed before commit
  Waiting --> Cancelled: authorized cancellation
  Running --> Cancelled: fence old attempt
  Succeeded --> [*]
  Failed --> [*]
  Expired --> [*]
  Cancelled --> [*]
```

Job-Level `Running` kann mehrere lokale Stagezustände beinhalten. Cancellation ist best effort auf Worker-Seite; nach dem Owner-Cancel-Fence darf keine verspätete Attempt-Antwort zu einem Erfolg führen. Bei ungültiger Uhr kein Deadlinestatus auf Basis schlechter Wandzeit; stoppen/pausieren, nach wiedererlangter gültiger Zeit restore und entscheiden. Ehemals veröffentlichte Ergebnisse vor Ablauf der Retention bleiben unveränderlich. Externe Sink-Publikation ist eigener Zustellzustand, nicht rückwirkender Wechsel des Rechenstatus.

### 8.2 Placement-Algorithmus (bestehenden V1-Peer-Vertrag nicht aufweichen)

**Eligibility zuerst**, Ranking danach. Ein Peer ist nur Kandidat, falls:

- lokal konfigurierter fester HTTPS-Peer mit CA, SAN und expliziter Freigabe/Pin (Bestand);
- Capability-Antwort via mTLS frisch, Runtime-ABI/Protocol und Uhrstatus gültig;
- identischer `execution_digest` und Portschemas, bekannte Modell-/Runner-Version, Backend und numerische Policy zugelassen; keine automatische Paketverteilung durch Task;
- Step ist state-free und pure/retry-safe, keine Connectorzugänge/Seiteneffekte; Standort-/Datenschutzregel erlaubt Weitergabe der typisierten Payload zu genau diesem Peer; Eingabe und erwartete Ausgabe passen innerhalb Übertragungsgrenzen;
- Ressourcenbudget, Health, Queue, disk quota und ggf. GPU-VRAM ausreichend; lokaler Peerbehauptung zum Zeitpunkt der Anfrage keine Autorität für Owner-Decisions zuschreiben. Remote-Admission prüft nochmals selbst;
- genügend Zeit für Wartezeit, Transfer, Ausführung, Antwort und lokalen Commit plus Sicherheitsreserve.

V2-Capabilities sind separate, authentisierte Metadaten (keine Nutzdaten, Secrets oder unbeschränkte Kardinalität): `node_id, api_versions, ready, clock_quality, refreshed_at/ttl, profiles[{execution_digest, input_schema_digest, output_schema_digest, provider, numeric_policy_digest, queue_count, queue_bytes, running_slots, max_slots, service_p95, input_limit, health}]`. TTL lokal anhand monotonic since authenticated receipt beurteilen, nicht blind entfernten Uhren vertrauen. Peer-Status ersetzt keine Admission. Unknown Metrics => konservativ konfigurierte Schätzung oder Peer nicht auswählbar, kein Nullkostenfallback.

Vorschlag für eine konservative Schätzung:

```text
T_local  = estimated_queue_p95 + compute_p95 + local_commit_reserve
T_remote = estimated_queue_p95 + connection_setup_bound
         + transfer_in_bound + compute_p95 + transfer_out_bound
         + local_commit_reserve + clock_uncertainty_reserve
eligible only if T_target <= remaining_budget - policy_guard
rank = min estimated elapsed with site policy tie-break (prefer local on tie)
```

Queue-Schätzung berücksichtigt bereits vom Owner für das Ziel reservierte, noch nicht in Peer-Status sichtbare Tasks; Startbudget pro Peer/Modell; keine Doppelzählung der gemeldeten In-flight-Reservierungen. Für mehrere parallele Owner je Peer darf unkoordiniertes Polling einige Rejections verursachen; harte lokale Admission ist maßgeblich. Pilot nutzt measured p95 und feste Conservative Defaults, keine unvalidierte dynamische ML-Routing-Optimierung. Performance-Claims nur über matched local-only/distributed Load Runs unter gleicher Ressourcen-/Deadline-Policy.

### 8.3 Remote-Stage-Protokoll und Integrationsschritte

Der Job-Owner plant komplette DAG und Stage-IDs; an einen Peer geht nur ein **isolierter Step** mit identischem Ausführungsvertrag, keine Pipeline oder neue Installation. V2 nutzt mTLS und separate `/internal/v2`-Routen; V1-Knoten, die kein V2 sprechen, sind keine V2-Kandidaten. Ein Legacy-OCR-Adapter kann lokal dieselbe Funktion nutzen; V1-Remote-OCR wird erst über einen nachgewiesen äquivalenten, explicitly enabled Adapter genutzt, nicht durch automatische Downgrade-Verhandlung. Peer-ACL bindet erlaubte Owner-Identitäten, Digests, max payload, concurrency und Priorität. Ein Peer darf keinen fremden Job-ID-Namespace übernehmen. Ein StageTask überträgt maximal:

```json
{
  "protocol": "de.stage/2",
  "owner_node": "ipc-a",
  "job_key": {"app": "demo", "id": "job-7"},
  "generation": 4,
  "stage_instance_id": "job-7.predict",
  "attempt_id": "opaque-owner-fenced-token",
  "execution_digest": "sha256:<exact-execution-contract>",
  "input_schema_digest": "sha256:<schema>",
  "input_digest": "sha256:<canonical-typed-inputs>",
  "deadline_at": "2026-12-26T09:00:00.500Z",
  "priority": "normal",
  "hop_count": 1,
  "inputs": {"x": {"encoding": "inline-bytes", "dtype": "float32", "shape": [1, 2], "bytes_b64": "AAAAAAAAgD8="}}
}
```

Schema, Bytes, Digests und Frist sind Beispielwerte und für echte Anfrage zu berechnen. Identität kommt aus TLS, Body-Owner muss dazu passen. Kein Task enthält den Key, Dateipfad, Shellbefehle, frei auflösbare URLs oder Policy-Overrides. Response bindet `attempt_id, execution_digest, output_schema_digest, output_digest, provider_id, outputs, status` sowie diagnostische Dauer; der Owner prüft Größen/Schema/Digest/Attempt und Commit-Zeit. Externe Frist bleibt unverändert. `hop_count` nur eins; Peer-Handler darf Coordinator nie aufrufen. Run/Retry ausschließlich beim Owner.

```mermaid
sequenceDiagram
  participant A as Owner IPC
  participant J as Owner Journal
  participant B as Authorized Peer
  participant R as Isolated Runner
  A->>B: GET capabilities (mTLS)
  B-->>A: fresh exact digest, readiness, queues
  A->>J: reserve stage attempt with fence
  J-->>A: durable attempt token
  A->>B: execute stage with same deadline
  B->>B: validate identity, digest, budget
  B->>R: infer with bounded execution
  alt Successful reply before deadline
    R-->>B: typed output
    B-->>A: output + attempt + digests
    A->>J: validate and commit if current attempt
    J-->>A: accepted output once
  else Explicit reject
    B-->>A: overloaded/unavailable, not admitted
    A->>J: record reject, choose eligible alternative
  else Ambiguous disconnect
    A->>J: mark technical uncertain
    A->>A: retry within original budget if allowed
    Note over A,B: Duplicate compute possible, no second result commit
  end
```

Ausführender Peer kann für Wiederholungen derselben `(owner_node, job_key, stage_instance_id, attempt_id)` einen **begrenzten** dedupe/result cache führen, prüft aber stets Inputdigest und Frist. Crash dieses Caches darf keine Exactly-once-Behauptung erzeugen. Retries mit neuer Attempt-ID bleiben auf höchstens konfigurierten Grenzwert (analog V1 Startwert zwei; explizite Nichtannahme separat budgetiert) begrenzt. Keine vorsorglichen parallelen Kopien. Für eine technische Nichtverfügbarkeit kann der Owner den lokalen oder einen anderen geeigneten Peer wählen. Fehlende Typ-/Digest-/Policy-Kompatibilität ist keine Aufforderung, Standards abzuschwächen. Keine Wiederholung bei invalid_input oder einer von einem zugelassenen Modell fachlich erzeugten Unsicherheitsentscheidung. Ausfall des Owners bedeutet dessen Jobs nicht erreichbar; andere IPCs verarbeiten ihre eigenen. Automatische Ownership-Migration erfordert eine neue ADR und ist außerhalb dieser Roadmap.

### 8.4 CPU/GPU-Backend und Runner-Isolation

| Variante | Startreihenfolge | Details/Gate |
| --- | --- | --- |
| Tesseract | V1 vorhanden / S1 Adapter | als OCR-Profil mit bekannten Sprachdateien, Größen- und Prozessgrenzen; Golden-OCR-Test |
| ONNX Runtime CPU | S1 erster generischer Backend | separat versioniertes Image/venv, Input-/Output-Bindings gegen Modellmetadaten, feste Threadzahlen, Profil- und RSS-Messung, Standard-Operator-Allowlist |
| Pure Python Step | S2/S5 nach Isolation | eigene geprüfte Runner-Umgebung, kein shared Python interpreter mit Management, typed IPC, max call time, reload after crash |
| ONNX CUDA/TensorRT oder separate Torch-Inferenz | S6 optional | hardwaregenaue Kompatibilitätsmatrix, unterstützter IE-/Container-GPU-Zugriff, treiber-/providerbezogene Signaturen, Warmup inkl. GPU-Allocation, numerische Regression |
| Hardwareanbieter-weitere Backends | S7 optional | gleiche Vertrags-/Isolation-/Testmatrix; kein automatischer CPU-Fallback als "identischer" Provider |

Ressourcen einzeln reservieren: CPU-Quota/Cpuset, RAM inkl. Modelweights, Peak-Aktivierungen, Native Threads, lokale Queue, I/O, GPU-Gerät und VRAM-Budget. Dies sind nicht nur UI-Presets, sondern wirksame OS-/Containerlimits. GPU-VRAM nicht immer durch allgemeine cgroups hart begrenzbar; auf Shared-GPU zunächst exklusive Zuordnung oder vom Ziel unterstützte Isolation, anderenfalls Gate blockiert. Warmup erstellt Modellprozess mit Health handshake; nur warm bereite Runtime wird beworben. Health prüft auch den gewählten Execution Provider, nicht bloß dass ein Prozess existiert. CPU-Fallback kann nur explizit als zweiter freigegebener Vertrag und bei zulässigem Fristbudget erfolgen; Resultat nennt tatsächlichen Provider.

Pro Runner Heartbeat, begrenzte Restartversuche und Backoff; bei OOM, unmöglichem Deadline-Abbruch, Crash oder wiederholtem fehlerhaftem Golden-Test quarantänisieren und aus Capability entfernen. Ein nativer Call lässt sich eventuell nicht unterbrechen: nicht auf Thread-Cancel vertrauen, isolierten Prozess nach Grace-Period beenden und verwaiste Prozesse einsammeln; Side-effects vermeiden (Runner darf ohnehin nur berechnen). Warm- und Cold-Latenzen getrennt messen. Kein GPU- oder Shared-Memory-Optimierungsclaim vor Zielhardwaretests.


## 9. Persistenz, Konsistenz und Wiederanlauf

SQLite bleibt lokale Source of Truth, Content-Store für größere Binärdaten. Kein SQLite-Volume zwischen IPCs teilen. Plan zunächst eigene V2-DB und CAS-Root, keine V1-Zwangsmigration. Einzelner Supervisor als Writer-Koordination, begrenzte Busy-Timeouts, Transaktionsdauer messen. WAL + passende `synchronous`-Einstellung nach Crash-Anforderung, physische Schreib-/Fsync-Eigenschaften auf Ziel-Storage testen. Ein Dateisystem-Quota umfasst auch WAL, temporäre Dateien, Journale und Images; rein logische Bytezählung ist nicht ausreichend.

| Tabellen/Entitäten (Vorschlag) | Schlüssel/Regel |
| --- | --- |
| artifacts, artifact_objects | digest PK; content size/type/signature policy/trust version |
| deployments, generations, bindings, active_pointer | immutable generation; CAS compare expected generation |
| jobs | PK(owner_app, job_id), request_hash, generation FK, deadline, accepted_at, result_ref, terminal transition fence |
| stages, attempts | PK(job_key, stage_instance_id), deps/lease_token/fence/attempt_count/error; attempts append-only pro Stage |
| blobs, blob_refs | CAS content id + owner access + refcounts/pinned leases, retention |
| source_offsets, window_state | connector + source_epoch + event key + generation; journaled |
| outbox | stable delivery_event_id, result_ref, destination rev, deadline/max_age, state, attempt, next_try |
| audit_events | Actor, Operation, Digest, Revision, Decision, redigierte Fehler, timestamp/sequence |
| schema_migrations | version, applied_at; Backup/Restore-Manifest mit kompatibler Runtime |

Acceptance: Blob validieren und fsync/atomar persistieren, dann Job in SQL referenzieren und committen, erst danach 202/ACK. CAS-Write ohne SQL-FK ist Crash-Orphan und via Recovery GC; SQL darf kein unvollständig persistiertes Objekt referenzieren. Blob-Lease verhindert Löschen während Ausführung/Import/Rollback. Job- und Stage-State-Übergänge transactionally conditional; ein altes Attempt-Token kann keinen neueren Status überschreiben. Ende-zu-Ende-Erfolg erfordert Owner-Commit der finalen Outputs vor Deadline, kein Remote-Zeitstempel genügt. SQL-Result-Commit enthält in derselben Transaktion ggf. genau einen fachlichen Outbox-Event mit stable ID; bei Systemcrash Replay möglich. Sink-Send erst nach Commit. Nach verlorener externer ACK kann Outbox erneut zustellen, folglich externe Senken idempotent nach Event-ID. Markiere `delivery_pending/delivered/expired/failed` separat; Resultstatus und Delivery-SLA sind verschiedene Dinge. Beim Replay keine produktive Outbox.

Crash-Matrix: vor Blob-Fsync/SQL-Commit → nicht angenommen; nach Commit vor HTTP-Antwort → identische Wiederholung liefert existierenden Job; Peer-Execute vor Antwort → unklar, begrenzte Retry-Regeln; nach Stage-Done vor Job-Commit → persistierte Stage wiederverwenden, falls Request/Digest noch gültig; nach Result+Outbox vor Publish → Dispatcher stellt zu; nach Publish vor Ack/Mark → erneut gleicher Event-ID. Nach Zeitunsicherheit: Clock-Gate vor Restore/Expiry; niemals Frist verlängern. Bei Disk-full Reserve für Terminaltransaktion und Audit, stop ingress, Betreiberalarm; keinen Erfolg ausgeben, der nicht committed wurde. Bei DB-Korruption fail-closed, Offline-Backup bzw. Wiederherstellung; keine selbständige Rekonstruktion aus Peer-Status. Pro Generation Retention/Rollback-Leases, für Rohdaten minimale zulässige Zeit, Ergebnisse und Dedupe länger nach Policy. Cleanup darf keine aktiven Referenzen oder noch unzustellbare Outbox vor dokumentiertem TTL entfernen.

Backup/Restore: konsistentes SQLite-Backup via API und CAS-Manifest, verschlüsselt, Rechte, Hashprüfung in Testumgebung. Keine Live-Dateikopie der DB ohne WAL-Konsistenz. Wiederherstellung mit passender Runtime/Schema-Version, Trust-/Zeitprüfung und altem Owner, nicht als zweiter gleichzeitig aktiver IPC. Für generelle HA später gesonderte Entscheidung.

## 10. API, Management und Engineering UI

### 10.1 Neuer REST-Vertrag (Entwurf)

Getrennte Management- und Data-Plane Listener oder zumindest eindeutig getrennte Netzwerk-/Auth-Policies. Management nur aus lokal freigegebenem Administrationsnetz und über TLS; Ingress-Anwendung erhält ausschließlich eigene Deployment-/Jobrechte; Worker/Peer-Route ausschließlich mTLS. OpenAPI-Schema aus implementierten DTOs generieren. V1 bleibt exakt erhalten. Long-running Import/Prepare/Drain laufen asynchron mit Operation-ID; `202` für Management-Operation bedeutet angenommen, **nicht aktiviert**. Zustellbarkeit wird über Operation-/Job-GET abgefragt.

| API (V2, geplant) | Rolle | Semantik |
| --- | --- | --- |
| POST /v2/artifacts/import | importer | stream upload mit max bytes; 202 Importoperation |
| GET /v2/artifacts/{digest} | viewer/operator | geprüfte Metadaten/Status; kein automatischer Download von Rohmodellen |
| POST /v2/deployments | operator | Entwurfs-ID mit fixiertem Digest/Bindings; keine Ausführung |
| POST /v2/deployments/{id}/validate | operator | vollständiger Typ-, Verbindungs-, Policy-, Budgetcheck |
| POST /v2/deployments/{id}/prepare | operator | Stage + Warmup; Operation-ID |
| POST /v2/deployments/{id}/activate | approver | expected_generation, prepared_generation, approvalRef, audited CAS |
| POST /v2/deployments/{id}/stop | operator | stop ingress/drain, kein stilles Terminieren |
| POST /v2/deployments/{id}/rollback | approver | explicit target + expected_generation; wiederverwendeter Prepare/Activate-Vertrag |
| GET /v2/deployments/{id} | viewer | Generationen, Health, „desired/actual“, Restarbeiten |
| GET /v2/operations/{id} | scoped | Operationstatus, redigierte Fehler |
| POST /v2/jobs | application | explizit gebundene Deployment-Generation; 202 neu / 200 gleiche Anfrage |
| GET /v2/jobs/{id} | same application | Status, Result, Herkunft; keine fremden Jobs |
| POST /v2/jobs/{id}/cancel | same application oder scoped operator | idempotent, fenced cancellation, zwischendrin CancelRejected bei terminal |
| GET /v2/health/live | intern | Prozesslebendigkeit, minimal keine sensitiven Details |
| GET /v2/health/ready | intern | Clock/Storage/active deployment/connector readiness; degradiert oder not-ready nach genauer Policy |
| GET /v2/metrics | monitoring | aggregierte Metrics, rollen-/netzgebunden |
| GET /v2/audit | auditor | cursor, limits, Filter-Rollen; keine Rohdaten |
| GET /internal/v2/capabilities | freigegebener peer | frische digestgebundene Metadaten |
| POST /internal/v2/stages/execute | freigegebener peer | begrenzt synchrones Stage result, kein Weiterdelegieren |
| POST /internal/v2/stages/cancel | freigegebener peer | best effort nur eigene Attempt-ID, Owner-Commit fence bleibt entscheidend |

Query-Pagination mit serverseitigem Maximum, Request-/Response-Größenlimits, Zeitlimits, Rate Limits, Validierung von IDs, Content-Length/Streaming-Abbruch, keine unrestricted object lookup. Import-Operationen mit Idempotency Key/Digest; zweimal importieren derselben Version/Digest ist Wiederholung. Andere Inhalte bei gleicher Version, andere Nutzlast bei gleicher Job-ID oder CAS-Mismatch -> 409. 400/422 invalid schema, 401/403 Auth/AuthZ, 404 unknown (oder 404 für fremdes Objekt um Existenz nicht zu verraten), 408 expired on arrival, 413 payload too large, 429 busy, 503 unready/clock. Fehlerantwort:

```json
{"error":{"code":"schema_mismatch","message":"features missing required field","retryable":false,"request_id":"r-7"}}
```

Kein Stacktrace, kein Token, keine fremden IDs. Resultatbeispiel (fiktiv):

```json
{
  "job_id":"job-20261226-0007",
  "status":"succeeded",
  "generation":4,
  "artifact_digest":"sha256:<package>",
  "owner_node":"ipc-a",
  "attempt_summary":{"predict":{"target":"ipc-b","provider":"onnx.cpu.v1","attempts":1}},
  "result":{"schema":"demo.prediction@1.0.0","value":{"class":"review","score":0.73}},
  "quality":{"status":"valid","missing_fields":[]},
  "accepted_at":"2026-12-26T09:00:00.010Z",
  "completed_at":"2026-12-26T09:00:00.099Z",
  "delivery_status":"pending"
}
```

Score ist nur Modellscore, nicht automatisch kalibrierte Wahrscheinlichkeit; Owner kann bei ungültigen Daten kein nominales Modelresultat erzeugen. Das QMS konsumiert Ergebnis plus Datenqualität, Zeit-/Versionstatus und fachliche Schwellen; „review“ keine Steueraktion.

### 10.2 UI (ab stabiler API, S6)

1. **Overview:** Device-Ready, Clock, CPU/RAM/GPU, Peer-Status, Pipeline-Generationen, offered/accepted/completed/deadline/errors, p95/p99 und Alarmindikatoren.
2. **Artifact Library:** Versionsliste, Digest, Signatur/Trust, Runner-Kompatibilität, SBOM, Golden-Teststatus, Importfortschritt.
3. **Pipeline Builder/Inspector:** editierbarer Entwurf der eigenen DAG (keine arbitrary code blocks), Portschemata, Kantenvalidierung, Ressourcen/State/Placement-Badges, Live-Capability-Mismatch. Änderungen erzeugen Review-/Binding-Revision; keine direkte Manipulation aktiver Generation.
4. **Mappings:** Connectoren, Schema/Units, Input-Preview mit synthetischen Testpayloads, Trigger/Window, Output-Typ, Quality Policy, Validierung; Secrets masked, separater Admin-Vault.
5. **Jobs/Trace:** korrelierte IDs, Stage-Timeline, Queue/Transfer/Compute, Versuch/Fehlercode, Modellversion. Keine Rohdaten per Default; Debug nur explizit scoped, zeitlich begrenzt und auditiert, max samples/bytes, am Owner und nicht in zentralen Logs. Ohne Freigabe ausschließlich synthetische Probe.
6. **Deployment:** staged diff von Manifest/Binds/Policy, Warmup/Gate, bestätigte Aktivierung, Drain, freigegebener Rollback, Historie.
7. **Security/Admin:** Rollen/ACLs, Trust-Rotation, statische Peer-Allowlist, Quotas, Backup/Status. Keine Secrets in Browser-Storage und keine Produktions-Config-Editor-Webshell.

MVP UI darf ausschließlich read-only sein, mutierende Operationen zuerst per CLI, bis Auth/CSRF/RBAC/Review vollständig verifiziert. UI verwendet dieselbe OpenAPI-Schnittstelle wie CLI. Versionierte statische Assets im freigegebenen Image; offline, kein CDN. Websocket/SSE für Status optional mit begrenzten Abonnements; sonst Paging/Polling. Ziel: Inbetriebnehmer kann ohne Python-Code eine geprüfte Pipeline importieren, mappen und sicher aktivieren; ML-Entwickler liefert weiterhin Modell und Schema.

## 11. Sicherheit, Lieferkette und Betriebsgrenzen

Generelle OT-Sicherheitsprinzipien, keine Zertifizierungsbehauptung. Threat Model: versehentlich falsches Paket, bösartiges Modell/Plugin, unbeabsichtigt geteilte Prozessdaten, gefälschter IPC/Token, manipulierte Payload/ZIP, DoS über Queues oder Imagebombs, bösartiger Connector-Inhalt, kompromittierter externer Artefaktspeicher, veralteter Trust-/CVE-Stand. Ein kompromittierter Kernel/Host/Administrator fällt außerhalb der garantierbaren Isolation, muss organisatorisch abgesichert werden.

```mermaid
flowchart TB
  subgraph Trusted["Privilegierter aber minimaler Kontrollbereich"]
    M["Management / Trust Store"]
    J["Owner Journal"]
    S["Supervisor"]
  end
  subgraph Data["Freigegebene Data Plane"]
    C["Connectoren mit scoped Secrets"]
    P["Peer Transport mit mTLS"]
  end
  subgraph Sandbox["Isolierte untrusted Runner"]
    R["Modell und Pipeline-Code"]
  end
  C -->|validated payload| J
  P -->|typed stage result| J
  M --> S
  J --> S
  S -->|read-only digest artifact and local typed IPC| R
  R -->|bounded output| S
```

| Risiko | Pflichtkontrolle / Test |
| --- | --- |
| Gefälschter Peer / Replay | CA+SAN+zulässige Leaf-Identität beibehalten; Zertifikatrotation per separater Vertrauenskette; mTLS/Routenbindung, Actor-ACL und expirierende Attempt-IDs |
| Unbefugter Job-/Artefaktzugriff | scoped App-Tokens mit Hash/Constant-Time-Vergleich (Bestand), getrennte Admin-Identität, rollenbasierte Autorisierung pro Objekt, Test mit fremden IDs und fremdem Blob |
| Management UI untrusted Input | HTTPS, sichere Session-Cookies, CSRF, same-origin, Output-Escaping, CSP; API keine untrusted eval/JSON object hooks |
| Supply Chain | digest-pinned Images, transitive Locks, geprüfte Signaturen/SBOM, Review-Provenienz, getrennte Build-/Signer-/Operator-Accounts, keine runtime downloads |
| Model-Code / Custom Ops | nicht privilegiert, read-only rootfs und Artefakte, eigenes tmpfs/Volume quota, capabilities drop, no-new-privileges, seccomp/AppArmor bzw. auf Ziel verfügbarer Schutz, Netzwerk standardmäßig disabled; kein host IPC/PID/Docker socket, keine Credentials |
| Container-Startrechte | Runner-Start nur über vertrauenswürdigen Host-Launcher mit eng begrenzter API für katalogisierte Images und feste Mount-/Resource-Profile; Runtime keine generische Docker API. Falls IE keine sichere dynamische Containerausführung erlaubt, vorinstallierte Runner-Sidecars mit festen Profilen verwenden; nicht hostprivileged als Workaround |
| Geheimnisse | Admin dreht Rollen-/Connector-Secrets, Zugriffe auf SecretRefs im Connector-/Transportprozess; Secrets weder in Artefakten, Logs, UI noch im Modell-IPC |
| Netzwerkexfiltration | Runner no network; Connector-/Peer-Egress explicit allowlist, keine Pipeline-URLs; keine SSRF via Redirects/DNS untrusted targets/Path |
| Archive/Decoder | strict manifest/path/size checks; Image decode limits; parser/ONNX validation; fuzzing; untrusted decoder innerhalb geeigneter Grenzen |
| DoS / Speicher | bounded queues, quotas, reject budget, per-app/peer limits, streaming decode, body-/connection-/concurrency caps, Fsync/GC/retention |
| Sensible Prozessdaten | Dataclass pro Port; remote Default deny, Zweck-/Peer-Allowlist, Payload nur bei expliziter Policy, geringste erforderliche Features übertragen; keine biometrischen/identifizierenden Daten aus Preview ohne Freigabe |
| Unsafe SLAs / Modellfehler | keine automatische SPS-Steuerung; missingness/uncertainty/error separat; explizite menschliche Freigabe der Inbetriebnahme; Fail-closed bei Zeit/Policy; Safe State außerhalb Runtime |
| IAM/Übernahme | lokale werksseitige PKI/RBAC/Audit, kein default admin/password, key rotation/revocation rehearsal, kein globaler Admin über App-Token |

Debug- und Telemetrie-Netz sind kein Umgehungspfad für Runtime-Exfiltration. Diagnostics in der HTTP-/Runner-Kommunikation dürfen Structured Error Codes liefern, aber kein untrusted Terminal-Log mit Secrets zunichte machen; variablen Text kürzen/redigieren. Audit-Logs append-only innerhalb normaler Runtime-Rolle, Rotations-/Retention-Regel, bei Bedarf signierter externer Audit-Sink; lokaler Hostadmin kann lokalen Speicher grundsätzlich verändern, nicht als manipulationssicher zertifizieren. Abweichung einer Pflichtkontrolle führt zu deaktiviertem Feature statt stiller schwächerer Isolation.

### 11.1 Umgang mit Edge-Plattform und Versionen

Zuerst plain Linux Docker/Compose-Pilot. Vor Siemens-Import genaue IE Device-/Management-Version, unterstützte Serviceattribute, Image-/CPU-Architekturen, Volumes, read-only/no-new-privileges, Device-/GPU-Mapping, erlaubte Netze, persistente Ressourcen und App-Paketierungsprozess aus Zielversion prüfen. [Siemens öffentliche Serviceattribut-Referenz v26.04][S3] ist Orientierung, keine Aussage über das noch nicht benannte Zielgerät. Nicht unterstützte Optionen nicht still entfernen: entweder äquivalente Schutzmaßnahme nachweisen, Funktion deaktivieren oder Zielplattform nicht qualifizieren. Offline-App-Import, Update, Wiederanlauf, Rechte, Uhr und Ressourcen durch reale Tests bestätigen. Lizenzierte Siemens-Connector-/Databus-Produkte nicht als Bestandteil des Repos verteilen; öffentlich freigegebener Adapter + separate Installationsvoraussetzung. Keine Cloud-Steuerung im Produktionsdatenpfad.

Fester Build-Release je Runtime-ABI und Plattform, OCI-Image-Digest, OS-Snapshot und Python-Lock, SBOM, Testreport, bekannte CVEs und explizite Freigabe. Firmware-/Treiberupdate kann erneute Backendqualifikation erfordern. Fleet Management optional: Gerät pollt signierten desired state von erlaubtem Standort-Repository; staged/active/drift den Operatoren melden, kein automatisches unsigniertes Update, bei Ausfall Hub aktive lokale Verarbeitung beibehalten. Kein gemeinsamer Job-Store. Erst nach Stufe S6/7; MVP manuelle Installation.

## 12. Beobachtbarkeit und Evaluation

Metriken via eigener bounded Exporter (z. B. Prometheus-Format) nur im Monitoring-Netz, Labels bounded nach registrierten Pipeline-/Profil-/Node-IDs und Ergebniscode. Keine Job-ID, Produkt-ID, Rohwerte, URLs, Fehlertexte als Metriklabel. Logs strukturierte JSON-Ereignisse mit Trace-/Job-IDs redigierter Form, Access/RBAC und Retention. Korrelationsvertrag für Owner–Runner–Peer–Outbox; Laufzeitdauer aus monotonic clocks, UTC für Audit und Deadline. Trace-ID nicht als Auth verwenden. Optional OpenTelemetry-Export ohne Remote-Pflichtdienst, offline FIFO mit hartem Limit; bei Ausfall Zähler für verworfene Diagnoseevents, Kern-Datenebene bleibt stabil. Sicherheitskritische Freigaben müssen dagegen dauerhaft auditierbar sein oder Operation blockieren.

| Kategorie | Vorgeschlagene Metriken |
| --- | --- |
| Input | offered_total, accepted_total, rejected_total{reason}, input_bytes, invalid_schema_total, source_gap_total, late_event_total |
| Flow | stage_queue_depth/bytes, active_jobs, stage_wait_seconds, stage_exec_seconds, transfer_seconds, owner_commit_seconds, e2e_latency_seconds |
| Reliability | jobs_terminal_total{status}, deadline_miss_total inkl. expired, retry_total{reason}, ambiguous_attempt_total, stale_result_discarded_total, blocked_by_clock_total |
| Resource | cpu_seconds, memory_bytes, cgroup_throttled_seconds, disk_free_bytes, wal_bytes, gpu_memory_bytes falls verfügbar, model_load_seconds, runner_restarts |
| Peer | peer_ready, capability_age, placement_total{local/remote}, estimate_error, rejected_remote_total |
| Delivery | outbox_depth/age, publish_attempts, duplicate_delivery_total (soweit bekannt), delivery_expired_total |
| Deployment | generation_active, artifact_health, trust_bundle_age, golden_validation_total{result}, rollback_total |
| Model | pro Pipeline explizit definierte Score-/Feature-Histogramme ohne Rohdaten, drift alerts optional, ground truth join bei verfügbarer Qualität und dokumentierter Erhebung |

Ein Health-Status unterscheidet live/scheduled/not-ready/degraded und pro Modellprofil. Ein fehlerhaftes Modell soll andere unabhängige Pipelines nicht automatisch stoppen, sofern gemeinsame Clock, Security und Storage gesund sind. Clock-/Storage-/Trust-Grundfehler blockieren betroffene Funktionen nach Policy. SLO-Auswertung trennt Owner Deadline von externem Sink Delivery TTL. Ein Driftalarm beweist weder Ursachen noch Modellqualitätsverlust; für Qualitätsmetriken Labels mit tatsächlicher Verfügbarkeit, sampling/selection und Modellversion sauber zuordnen. Kein Zugriff auf Produktionsdaten ohne definierte Freigabe.

## 13. Konkrete Referenzpipeline (synthetische, sichere Probe)

Das fachliche Beispiel ist eine vollständig künstliche Pipeline zur Verifikation, keine Anlageneinstellung und keine echte i.O./n.i.O.-Validierung. Builder erzeugt aus einem deterministischen kleinen Modell ein ONNX-Artefakt: Eingaberecord `x1,x2` in deklarierter Normierung, normalize wandelt zu float32[1,2], predict berechnet z. B. `p=sigmoid(2*x1-x2)`, output enthält Score und `review` ab fixiertem Demo-Grenzwert 0.6. Erwartete Werte werden unabhängig vom ONNX-Backend per analytischer Python-Referenz erzeugt und mit deklarierter FP32-Toleranz geprüft; kein Goldenset aus Produktionslabels. Beispiel: x1=1,x2=0 → p≈0.880797, review; x1=0,x2=1 → p≈0.268941, no_review. Die oben gezeigten API-Daten sind rein illustrativ, nicht Golden Vectors dieser konkreten Probe. Ungültige Unit, NaN, missing required field, falsche Tensorform erzeugen Fehler, niemals falsches „no_review“.

Stufe S1: REST + Replay, lokale dreistufige Pipeline, signed artifact, offline; S3: MQTT-Demo-Topics und zweite Zeitreihe mit begrenztem Join; S4: IPC C ohne lokalen ONNX-Runner sendet nur normalisierten Tensor an exakt freigegebenen IPC A/B, local preprocess und postprocess auf C, bei A-Ausfall B falls Frist/Policy erlauben. Keine Ausgabe auf SPS. Zweiter Test wiederverwendet echtes V1-Tesseract-Profil und Demo-Bild (EDGE 123) für unverändertes Legacy-Verhalten. Dritter Test C hat keinen passenden Peer und liefert „unavailable“, nie erfundene Modellantwort. Gegenprobe gleiche SemVer, anderes Digest/Preprocessing: Peer wird ausgeschlossen, auch wenn Modellname übereinstimmt. Falscher Source-Join und zu spätes Event werden separat getestet.

```bash
# Ziel-Workflow der späteren Implementierung (noch nicht lauffähige Befehle)
python -m unittest discover -s tests -v
python tools/pilot.py --report /tmp/legacy-pilot.json
de-sdk simulate examples/runtime/numerics --vectors golden.json
docker compose -f deploy/runtime/compose.cpu.yaml up --no-build
de-runtime artifact import examples/runtime/numerics/quality-demo.depkg
de-runtime deployment prepare quality-demo --generation 1
de-runtime deployment activate quality-demo --generation 1 --expect-absent
de-runtime job replay --deployment quality-demo --dataset demo-data.jsonl --dry-run-sink
de-runtime benchmark --scenario three-node --report benchmark.json
```

Alle Demo-Schlüssel/Zertifikate ausschließlich lokal/kurzlebig gemäß vorhandener Demo-PKI. Benchmark-Report zeigt Hardware, konfigurierte Limits, Version/Digests, Datenhash, Konfiguration, Seeds, Dauer, accepted vs offered/Deadline-Ergebnisse, Peak Ressourcen, Ausfallphasen und fehlerhafte Ergebnisse. Plan enthält keine reale Modelltrainingsumgebung, Hardwaremessung, Live-Netzprobe oder Ausführung dieser vorgeschlagenen Befehle.


## 14. Implementierungs-Roadmap mit überprüfbaren Gates

Jede Stufe als eigener kleiner PR mit dokumentiertem Featureflag und automatischen Tests, keine automatische Merge-Freigabe. Vor jedem Implementierungs-PR die zugehörigen ADRs und Akzeptanzkriterien konkretisieren. Abhängigkeiten siehe Diagramm. Zeitaufwand hängt stark von Zielplattform und Freigabeprozessen ab; relative Aufwandsgrößen S/M/L/XL sind Planungsindikatoren, keine Kalenderzusage. MVP schließt S0–S4 (lokale generische Runtime, Datenbinding und geprüfter verteilter Step auf Linux) ab; produktiver Siemens-Betrieb ist ein zusätzliches Abnahme-Gate.

```mermaid
flowchart TD
  S0["S0: baseline, ADRs, contracts"] --> S1["S1: signed packages and local pipeline"]
  S1 --> S2["S2: durable lifecycle and resilience"]
  S2 --> S3["S3: connectors, events and windows"]
  S2 --> S4["S4: distributed stage execution"]
  S3 --> M["Core MVP gate"]
  S4 --> M
  M --> S5["S5: hardened target device qualification"]
  M --> S6["S6: UI, qualified additional backends"]
  S5 --> S7["S7: fleet features and optional platform adapters"]
  S6 --> S7
```

| Stufe / Tickets | Umfang und konkrete Deliverables | Abnahme vor Weiterarbeit |
| --- | --- | --- |
| S0 (M): B01 Baseline | PR-Basis pinnen; originale Tests/Pilot; Hardware-/Netz-/IE-/Privacy-/Lizenz-Entscheidungen; ADR 0005–0011, Threat Model, V2-Schema und Capability-Contract; CI Linux CPU aufbauen | 26 bestehende Testfälle mindestens reproduzieren (oder dokumentierten Baseline-Fehler beheben); Demo-Pilot Bericht; Verträge und non-goals reviewed; keine Secrets |
| S1 (L): B02 Contracts, B03 Builder, B04 Local Engine | V2 Payload/Schema/Errors, SDK pack/inspect/verify/sign, CAS staging, typed linear DAG, REST/replay, isolation harness, ONNX CPU + Golden Probe, eingeschränkte Operator-Lifecycle | gleicher semantischer Input => stabiler Content-Digest; signiertes Paket offline importierbar; manipuliertes Paket/Path Traversal/unsupported op abgewiesen; beide analytischen Probeausgaben korrekt; invalid-input Tests; V1 weiterhin grün |
| S2 (XL): B05 Journal, B06 Scheduler, B07 Deployment, B08 Observability | durable Job/Stage-State, fencing, Outbox-Grundlagen, Quota, restart/retention, Deadline/Clock-Gate, prepare/warm/activate/drain/rollback, bounded Metrics/Audit | Crash-Matrix mit erzwungenem Prozessabbruch bestanden; kein akzeptierter Job ohne Commit; keine clobbered Generation; keine verspätete Antwort wird Erfolg; Health/restore bei Clock-Unready; alte Jobs behalten Digest; Ressourcenlimits wirksam |
| S3 (L): B09 Mapping/MQTT, B10 Stream | lokaler Testbroker, typed MQTT decode/bindings, scoped accounts, durable source dedup, quality, bounded window/join, Outbox delivery state, Trace/UI read APIs | Duplicate, reconnect, out-of-order, bad quality, late/missing data, volle DLQ, Session/Ack Szenarien; independent golden window checks; outbox Retry liefert gleiche fachliche ID; keine produktive Senke beim Replay |
| S4 (XL): B11 Peer protocol, B12 Placement | capability/auth v2, per-stage digest/ACL, Remote Runner endpoint, lokal/remote eligibility + Schätzung, owner-only coordination, three-node demo | model-less Owner liefert identisches Ergebnis wie lokal; ungeeigneter Peer nie ausgewählt; gleicher Name/anderer Digest ausgeschlossen; mTLS/Clock/Peer failure, partition/retry/fence, no-forwarding tests; matched workload local vs distributed inkl. Netzwerk-Overhead |
| Core MVP Gate | S0–S4 integriert, Linux CPU; dokumentierte Setups, 5 wiederholte Benchmarkläufe und 24-h-Soak, zwei reproduzierbare Pipelinearten (Numerik und Legacy OCR), Exit-Criteria | alle MUSS-Kernanforderungen R01–R12 bis auf Zielhardwareprüfung erfüllt, keine kritischen Security-Befunde, dokumentierte Zahlen und bekannte Restgrenzen, Release ausdrücklich als Linux-Pilot |
| S5 (L/XL): B13 OT-hardening, B14 Zielinstallation | App-Paketierung, secure Runner-Profile, Operator-/Admin-Rechte, mTLS Rotation, restricted network/Storage, tatsächliche Siemens IPC-Messung, Backup/Restore, Strom-/Netz-/Zeit-Ausfall | offizieller Import auf konkret dokumentierten Geräten erfolgreich; Rechte, Isolation, CPU/RAM/Disk/Clock/Power/Update nachgewiesen; Anlagenabnahme außerhalb steuerungskritischem Pfad; quantitative SLOs entweder erreicht oder Scope begrenzen |
| S6 (L/XL): B15 UI, B16 zusätzliche Backends | Engineering UI, revisionsgebundene Freigabe, Shadow/Rollback, Python-Runner und GPU-Adapter nur je qualifiziertem Profil; performance tuning | UI E2E und RBAC/CSRF/no-secrets; Modell-/Provider-Golden-Vergleich; OOM/timeout/driver changes; keine automatische fallback-Semantik; operation safe with offline assets |
| S7 (XL): B17 optionale Connector-/Fleet-Erweiterung | OPC-UA-readonly, konkrete öffentlich dokumentierte Siemens-Databus-/Vision-Adapter, Asset-/Fleet-Management, lokale Registry, Policy-Widerruf/Reconciliation | echte Zielversion und Lizenzbedingungen dokumentiert; signed desired-state, Hub-Ausfall und Revocation tests; kein Einfluss auf Owner-Invarianten; Netzwerk-/Datenklasse-Review |

### 14.1 Coding-Agent-Backlog: anzulegende Änderungen pro Ticket

1. **B01:** bestehender Code bleibt stabil; Snapshot-V1 API-Tests, ADR-Dokumente, root `pyproject.toml` nur mit opt-in dependency groups sofern Paketierung notwendig, CI-Lint/type/schema/tests. Keine Entscheidung über proprietäre Schnittstellen ohne Zielinformationen.
2. **B02:** DTOs und JSON Schemas für Envelope/DAG/Stage/Result; Parser-Fuzzer; kanonische Content- und Requesthash-Funktionen; unit tests für Units, shapes, missingness, duplicate keys, overflow.
3. **B03:** pack/verify/sign/inspect CLI, Trust Policy, CAS temp/fsync/rename, immutable registry revisions, Artefakt-Lizenzen/SBOM, Offline-Missing-Dependency-Fehler, Security-Ingress Fixtures.
4. **B04:** `Executor`/supervised process und ONNX-CPU adapter, builtin normalize/threshold, `GraphCompiler`, bounded serial executor, file replay und golden numeric test, stable v1 wrapper. Runner read-only/no-network in Test nachweisen.
5. **B05:** V2 migration + SQLite job/stage/attempt/outbox store, blob ownership/leases, idempotent accept, transaction boundaries, schema migration backup/restore, deterministic fault injection before/after commits.
6. **B06:** `AdmissionController`, measured conservative budgets, bounded queues, age/priority/deadline ranking, resource ledger (gemeinsam mit v1 oder exklusiver Modus), cancellation/timeout and supervisor restart, fault tests.
7. **B07:** deployment generation/bindings, validation/prepare/warmup/CAS activate/drain/rollback, crash reconcile, no live ingress before activation; Management API und CLI, role separation.
8. **B08:** redigierte Logs/Audit, Counter/Histograms/health endpoints, inject clocks and tracing, loss/clock/missingness counters; kein sensitive payload export.
9. **B09:** ConnectorPort + MQTT implementation, scoped secrets, binding revisions and mapping grammar, de-dupe, dedicated sink topics and Outbox, integration broker with fault injection, recorded replay (separate route).
10. **B10:** bounded windows, keyed temporal joins, explicit masks, optional branch, multi-rate causal resampling, warmup/restart strategy; property tests on reordered/duplicate events and mismatched entities.
11. **B11:** v2 capabilities/remote stage auth with fixed allowlist and exact digests, transport and response verification, admission for peer owner; v1/v2 coexistence and security tests; never self-discovery trust.
12. **B12:** pluggable placement policy, reservations/transfer estimate, owner-only retry/commit, no forwarding, multi-node pilot and benchmark. Failure cases intentionally count offered demand and all terminal states.
13. **B13/B14:** release manifests, signed images, network profiles, offline deployment/recovery docs, host-launcher vs preinstalled Sidecar decision, target qualification scripts and reports. Qualify actual Siemens environment, not emulate and claim support.
14. **B15/B16:** static UI over API wire tests, deployment review, model/provider support matrix, explicit GPU fallback policy and numerical comparisons; no training requirements.
15. **B17:** distinct optional proprietary-platform-facing adapters with public docs/version/license check; signed desired state and local autonomy rehearsed under partition; no auto ownership transfer.

Code-Review pro Ticket: Feature und Tests in einem PR, schema compatibility notes, API errors, negative control, explicit measurements, rollback path. Maßen sich neue Dateien/Modelle zu Repo-Versionierung, keine großen Produktionsdatensätze oder Secrets einchecken. „Fertig“ nur, wenn die zugehörigen Gates laufen und dokumentiert sind; Test doubles kennzeichnen.

## 15. Testmatrix und Abnahme

Tests zeitkritischer Logik mit injizierbarer Fake Clock deterministisch, zusätzlich reale Chrony-/Reboot-/Power-Tests nur auf Zielgerät. Nicht aus zeitvariablen localhost-Latenzen harte Garantien ableiten. Für Lasttests feste Seeds, Pipeline- und Config-Digests, Modellformat/Provider, Gerät- und OS-Version, CPU affinity/quota, Datenvolumen und reale Hintergrundlast protokollieren. Keine Verwendung produktiver Daten oder aktiver Anlagenendpunkte ohne Freigabe.

| Test-ID | Prüfung | Erwartung / negative Kontrolle |
| --- | --- | --- |
| T01 | bestehende V1-OCR, Delay, TLS, Store und Drei-Knoten-Pilot | Verhalten unverändert; echte OCR-Testnachricht und geprüfte Fehlercodes |
| T02 | Graph: Zyklus, ungebundener Port, Doppelbindung, Unit-/dtype-/shape mismatch, unbounded Join | Compile/Import fail mit nachvollziehbarem Fehler; kein Runner startet |
| T03 | zwei identische Pack-Builds; veränderte Gewichte bei gleicher Version | gleiche kanonische Digest-ID; Änderung anderer Digest und Versionkonflikt |
| T04 | falscher Signer, abgelaufene Trust Policy, fehlerhafter Hash, traversal, zip bomb, dup paths, externes Model-Ref | Paket quarantiniert, kein Teilimport, kein Exec/Netzzugriff |
| T05 | Golden-Probe und realer CPU-ONNX-Aufruf, falsche Units/NaN/Shape | Toleranzen erfüllt bei gültigen Inputs, ungültige rejected; kein fallback score |
| T06 | Anfragewiederholung vor/nach Update, gleicher key anderer Payload/Deadline, fremde App | 200 identisch mit ursprünglicher Generation, 409 Konflikt, forbidden/404 fremder Zugriff |
| T07 | Crash vor/nach Accept/Stage/Result/Outbox Commit; power interruption | kein 202 ohne dauerhaften Datensatz; Restore gleiche Deadline; alte Attempt-Antwort fenced; Outbox replay gleiche ID |
| T08 | Queue count/bytes, image decode size, CPU/RAM/cgroup, Disk-full, DB busy | bounded rejection/backpressure; Reserve für terminal state; niemals stiller Erfolg; keine unbeschränkte Speicherzunahme |
| T09 | Clock unsync/start/stale/time jump, Peer reply nach deadline | stop accept/restore; ursprüngliche Frist beim validierten Restore; late reply nicht committed |
| T10 | Prepare failure, concurrent Activate, in-flight generation A→B, rollback | A bleibt bis gültigem CAS aktiv; alte Jobs behalten Digest; Ressourcenbudget gewahrt |
| T11 | MQTT duplicate/retained/reconnect/ACK crash/session expiry, DLQ | stable Dedupe, klare Zustellklasse; falsche retained event policy abgewiesen |
| T12 | Stream Join: gleiches timestamp fremdes Product, late label, out-of-order/missing/sensor gap | kein cross-entity/time-leakage; mask/expire gemäß Policy; deterministische Fenster im Replay |
| T13 | unauthorized peer, CA gültig aber Pin falsch, Tokenfälschung, SSRF, malformed stage reply | Fail closed; keine Jobs/Secrets/Payload an fremdes Ziel; v1 unchanged |
| T14 | same model label/different weight/preprocess digest, old caps, bad clock, data classified local-only | Peer ineligible; bewusst unavailable statt silent downgrade |
| T15 | model-less Owner + zwei zulässige Peers, einer fällt aus oder antwortet spät; Peer versucht weiterzuleiten | Ergebnis bleibt beim Owner, bounded retry, no forwarding, result immutability; Partition lässt erreichbare Gruppe autonom |
| T16 | Runner crash/OOM/native stall/attempt cancellation/health restart | Prozess isoliert beendet, bounded restart, capability entfernt bis validiert; Nachbarpipeline stabil |
| T17 | Recorder-Sicherheit, API RBAC, sensitive bytes/logging, import malicious code | Secrets/Hostdateien/netz nicht zugreifbar; keine Rohdaten in Standardmetriken; audit korreliert |
| T18 | lokale vs distributed Last, gleiche Input-/Quota-/Deadline-Policy, variierte payload | alle Offered/Akzeptanz-/Friststatistiken inklusive Rejections; p95/p99 und overhead aus mindestens 5 Wiederholungen; keine implizite Win-Behauptung |
| T19 | 24h Soak mit Reconnects, Rotation, Retention-GC und Modellwechsel | kein unbounded queue/storage/RSS; kein Verlust aktiver References; stabiler Restart |
| T20 | offline App-Import/Start/Restart/Update/Restore auf dokumentiertem IE-Gerät | kein Internetzugang, reale Device-Identity und Time-Sync, effektive Limits und Netzisolation |
| T21 | GPU-/Backends und heterogene Hardware (wenn aktiviert) | numerische Toleranz, Provider explizit, VRAM-/driver-/fallback-Faults, eigener Bericht; nicht erzwungen im CPU-MVP |
| T22 | UI E2E: import → mapping errors → prepare → approve → active → rollback | rollen-/CSRF-Tests, genaue Revision im Diff, keine ungeprüfte Aktivierung, offline UI |

Acceptance-Artefakte pro Release: `test-report.json`, `benchmark-report.json`, Hardware/Software-Kompatibilitätsmatrix, `sbom.spdx.json`, signierter Release-/Artefakt-Digest, CVE-/Lizenzreview, Installations-/Rollback-Runbook. Versionsspezifische Aufbewahrung außerhalb Repo für Testlogs (keine Secrets). Wenn CPU-MVP gut, GPU aber ungetestet, CPU-Pilot veröffentlichbar ohne GPU-Claim; Industrial-Edge-Zielabnahme kann separate Freigabe bleiben. Ein Testausfall an Auth/Isolation/Lieferkette oder Frist-Owner-Konsistenz blockiert die betroffene Release-Route; Performance unter Zielwert löst Messung/Scope-Änderung aus, keine geschönte Metrik.

## 16. Risiken, Trade-offs und offene Entscheidungen

| Risiko / Entscheidung | Empfehlung und Verantwortlichkeit |
| --- | --- |
| Additive Runtime erhöht Komplexität vs existierender OCR-Pilot | V2-Strangler, feste Contract-/Regressionstests; zuerst eine lineare lokale Pipeline durchgängig |
| Python-Framework-Versionenkonflikte | geprüfte separate Runner-Images und Execution Digest; kein gemeinsamer Interpreter oder runtime pip |
| Nutzdaten im Fabric teuer | remote nur bei gemessenem Benefit und Policy; Preprocessing lokal, bounded transferable tensors; keine unbeschränkte Videoverteilung |
| Late/duplicate events | explizites Source- und Watermark-Protokoll; unklare Joins nicht fabrikieren |
| Durable Storage erhöht Latenz | separat messen (WAL/fsync); keine Fsync-Downgrade zur scheinbaren SLO-Erfüllung |
| Privilegierte Container/GPU auf IE möglicherweise nicht verfügbar | Zielmatrix zuerst prüfen, feste Sidecars als erste Alternative, Funktion deaktivieren wenn Schutz nicht nachgewiesen |
| Policy-/Trust-Verfügbarkeit offline | signed offline trust bundle und TTL/Rotation mit Betreiberentscheidung; keine offene Registry |
| Genau ein externes Resultat vs At-least-once | Outbox + stable ID + consumer dedup, keine end-to-end Exactly-once-Garantie |
| Flottenweite Konsistenz vs lokale Verfügbarkeit | unabhängige Owner und generation snapshots; UI berichtet Drift; keine automatische Ownership-Migration |
| Parametrierbare industrielle Steuerung | Produktziel nur Inferenz/Analyse; Ausgänge an geprüfte Datensenken, keine direkte Actuation |
| Umfang des Plans | MVP S0–S4 eng definieren, UI/GPU/Fleet/Spezialadapter später; jedes Gate einzeln nachweisen |

**Vor S0 zu entscheiden (keine Blocker für Dokumentation):** konkretes Hardwareprofil und IE-Version; Zielbetrieb als einzelne oder mehrere App-Container; Nachrichtentypen/Quellen (neutral API, generisches MQTT, später konkreter Siemens Databus); Datenschutz-/Dataclass-Regeln für Peer-Nutzdaten; zugelassenes Packaging-/Trust- und Secret-Management; zulässige Python-/Modellformate und deren Lizenzen; separate Operator-/Approver-Rollen; tatsächliche Fristen und Qualitätsanforderungen. Ohne diese Angaben gilt der neutrale Linux-CPU-Pilot als Default. Keine Hardwarebeschaffung oder Verbindung zu produktiven Anlagen voraussetzen.

## 17. Referenzen und Nachweisgrenze

Interne Referenzen, relative Links beziehen sich auf den geprüften Basisstand:

- [README / Pilotbeschreibung](../README.md), [HTTP-Vertrag](api.md), [Deployment und ausstehende Zielabnahme](deployment.md).
- [V1-Spezifikation](../.scratch/distributed-inference/spec.md), [ADRs](adr/), [Implementierung](../distributededge/), [Tests](../tests/), [Pilot](../tools/pilot.py).
- [PR #1](https://github.com/eberlful/DistributedEdge/pull/1) (gemergt); die darin berichteten lokalen Tests und Latenzergebnisse wurden für diesen Dokumentationsschritt nicht neu ausgeführt.
- [Git-Basis](https://github.com/eberlful/DistributedEdge/tree/c416895a22dd70fd65a970c550318dcad83ad68832e45c4c9bb15c20580f127d).

Externe funktionale Orientierung (öffentliche Herstellerdokumentation; Recherchestand 26.12.2026):

- [S1] – Siemens Xcelerator Developer Portal, AI Inference Server – öffentliche Funktionsübersicht.
- [S2] – Siemens Industrial AI SDK – Deployment API und Komponentenpaketierung.
- [S3] – Siemens Industrial Edge Platform Operation v26.04 – unterstützte Compose-Serviceattribute; auch in der Bestandsdokumentation referenziert.

[S1]: https://developer.siemens.com/industrial-ai-suite/inference-server/overview.html
[S2]: https://developer.siemens.com/industrial-ai-suite/sdk/docs/simaticai/deployment.html
[S3]: https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.04/industrial-edge-platform-operation-develop-an-application/application-design/reference/supported-top-level-docker-elements-and-their-attributes/supported-service-attributes

S1/S2 wurden als öffentliche Funktionsreferenz gelesen. S3 ist die in der bestehenden Deployment-Dokumentation verlinkte Zielplattform-Referenz und bei Implementierung für die tatsächliche installierte Version erneut zu prüfen. Aus den Quellen folgt kein Zugriff auf interne Siemens-Software oder Aussage über Protokoll-/Dateikompatibilität. Der gesamte übrige Architektur- und Implementierungsentwurf ist eine eigenständige Empfehlung. Die Diagramme und Verträge sind Planungsartefakte, keine aus einer laufenden Runtime extrahierten Beschreibungen. Dieser Branch enthält ausschließlich dieses Markdown; keine neuen Implementierungen, Testläufe, Releases, App-Installationen oder Produktionsfreigaben.
