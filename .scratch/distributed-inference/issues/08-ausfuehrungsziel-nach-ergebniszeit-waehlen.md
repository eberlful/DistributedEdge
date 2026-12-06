# 08: Ausführungsziel nach erwarteter Ergebniszeit wählen

**What to build:** Bei mehreren passenden Instanzen weicht ein Auftrag automatisch auf das voraussichtlich günstigere Ziel aus und kann eine ausdrückliche Aufnahmeablehnung behandeln.

**Blocked by:** 04: Parallele Ausführung und Auftragsaufnahme begrenzen; 06: Inferenzauftrag sicher an einen freigegebenen IPC senden.

**Status:** ready-for-agent

- [ ] Die Zielwahl berücksichtigt gemessene Ausführungs- und Übertragungszeiten sowie aktuelle Warteschlangeninformationen passender betriebsbereiter Instanzen.
- [ ] Auch die lokale Modellinstanz ist ein mögliches Ziel; eine einzelne passende aufnahmefähige Instanz darf ihre Warteschlange nutzen.
- [ ] Das Ziel prüft seine tatsächliche Aufnahmefähigkeit selbst; eine Ablehnung kann innerhalb begrenzter Aufnahme- und Verbindungsversuche eine erneute Zielwahl auslösen.
- [ ] Wenn kein passendes Ziel aufnahmefähig ist, wird ein eindeutiger Überlastungsfehler sichtbar.
- [ ] Startwerte und Aktualitätsgrenzen der Schätzungen werden konfiguriert beziehungsweise dokumentiert. Die Annahme eines Auftrags ist keine Zusage rechtzeitiger Fertigstellung.
- [ ] Zielwahl und verwendete Zeitanteile sind über Betriebsinformationen nachvollziehbar.
- [ ] Integrationstests mit kontrollierter Last demonstrieren Ausweichen bei günstigerer erwarteter Ergebniszeit und die Behandlung einer zwischenzeitlichen Aufnahmeablehnung.
