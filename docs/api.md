# Konfiguration und HTTP-API

Beispiel: [node.example.json](../examples/node.example.json). Ein Prozess pro IPC und Datenvolume. Erforderlich sind `node_id`,
`state_path`, sowie im normalen TLS-Modus die Pfade `cert`, `key`,
`ca`. `host` (Standard `127.0.0.1`) und `port` (Standard 8443)
bestimmen den Listener. Keine produktiven Schlüssel oder Tokens einchecken.

| JSON-Bereich | Bedeutung |
| --- | --- |
| `apps` | Pro Anwendung: `token_sha256` (Digest eines kryptografisch zufälligen Tokens), `profiles` als Liste kompatibler IDs, `default_priority`, `max_priority` und optional `operator: true` |
| `peers` | Pro IPC: feste `https://host:port`-URL und SHA-256-`fingerprint` des Leaf-Zertifikats (ohne Geheimnisse) |
| `profiles` | Pro **versionierter** ID: `kind: "ocr"`, optional `language` (voreingestellt `eng`), `parallelism` und `estimated_seconds`. Nur für Tests: `kind: "delay"` mit `delay_seconds`. Ohne einzurichtendes Modell ist `profiles: {}` möglich |
| `clock` | Chrony-Tracking, optional `chrony_host` (Monitoring-IP des lokalen IPCs), `poll_seconds`, `max_offset_seconds`, `max_staleness_seconds` und `max_jump_seconds`. `trust_local: true` ist ausschließlich für Pilot und Tests gedacht |
| `limits` | u. a. `max_running`, `max_queued`, `max_queue_bytes`, `max_storage_bytes`, `max_jobs`, `max_connections`, `max_dispatch`, `max_attempts`, `max_admissions`, `max_peer_attempt_seconds`, `aging_seconds` und `retention_seconds` |

Zwei Geräte dürfen dieselbe Profil-ID nur verwenden, wenn Modellversion, Sprache,
Vor-/Nachverarbeitung und Ergebnisformat vereinbart und kompatibel sind. Die
Versionierung erfolgt bei der Einrichtung, nicht per automatischem Modelldownload.
Der steuerbare Delay-Adapter ist kein OCR-Ersatz. Der HTTP-Debugmodus
(`allow_insecure_local: true`) funktioniert nur auf Loopback ohne Peers.

## Anwendungsschnittstelle

Alle Aufrufe verwenden `Authorization: Bearer <Token>`. JSON-Anfragen
brauchen `Content-Type: application/json` und eine begrenzte Content-Length.
Beispiel für `POST /v1/jobs`:

```json
{
  "id": "part-42",
  "profile": "ocr.en.v1",
  "priority": "normal",
  "deadline": 1797350400.25,
  "image": "<Base64-PNG-oder-JPEG>"
}
```

Das Beispiel verwendet einen Platzhalter: setze `deadline` auf einen
**zukünftigen** Unix-Zeitpunkt in Sekunden, nicht auf eine Dauer. IDs sind
pro Anwendung eindeutig, maximal 96 Zeichen aus Buchstaben, Ziffern, Punkt,
Unterstrich und Bindestrich; das erste Zeichen ist alphanumerisch. Die
Priorität ist `low`, `normal` oder `high` und kann weggelassen werden.

| Aufruf | Ergebnis |
| --- | --- |
| `POST /v1/jobs` | 202 bei neuer, gespeicherter Annahme; 200 bei identischer Wiederholung; 409 bei gleicher ID und abweichendem Inhalt |
| `GET /v1/jobs/{id}` | Zustand, Frist, Annahme/Abschluss, Versuchszahl und ausgewählter IPC. Nur für die eigene Anwendung. Bei Erfolg steht OCR mit `text` und `words` bereit |
| `GET /v1/status` | Nur Operatoren: Uhrbereitschaft, Modellauslastung, Peer-Erreichbarkeit, Auftragszahlen sowie aggregierte Warte- und Antwortzeiten; keine Bilddaten |
| Peer-Routen `/internal/v1/*` | Kein Anwendungszugriff. Zertifikatsprüfung ist zwingend; der ausführende IPC delegiert nicht weiter |

Zustände: `queued`, `running`, `succeeded`, `failed` und
`expired`. Direkt abgewiesene HTTP-Aufrufe liefern `{"error":"…"}`,
u. a. ungültige Eingabe (400), fehlende Berechtigung (401/403),
Fristfehler (408), Überlast (429) oder unplausible Uhr (503).
Bereits angenommene Fälle werden anschließend über den Job-Zustand und
ein Fehlerfeld ausgewertet. Das Ergebnis enthält erkannte Wörter mit
Konfidenz und Pixelrechtecken (`left`, `top`, `width`, `height`).

## Betriebsgrenzen

- Die Engine ermittelt Erreichbarkeit aus authentifizierten Abfragen
  mit Ablaufzeit und berechnet Ziele nach geschätzter Ergebniszeit. Bei
  einer Trennung können erreichbare Teilgruppen weiterarbeiten.
- Der Auftragsspeicher rechnet Nutzlast und Verwaltungsreserve, aber
  nicht alle physischen SQLite-Datei-, Index- und Transaktionsbytes.
  Ein eigenes Volumen mit Reserve und ggf. Betriebssystem-Quota bleibt nötig.
- PNG/JPEG-Einzelbilder sind auf 16 MiB, 16 Megapixel und maximal 8192 Pixel
  Seitenlänge begrenzt. Modellprozess und Request-Größe haben eigene Grenzen.
  Nach wiederholtem technischem Modellfehler bleibt ein Profil gesperrt,
  bis die App kontrolliert neu gestartet wird.
- Diese Version gewährleistet weder harte Echtzeit noch replizierten
  Auftragsspeicher oder automatische Übernahme der Zuständigkeit.
  Die Geräteabnahme bleibt separat.
