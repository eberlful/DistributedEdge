# 14: Gestörte Modellinstanz begrenzt wiederherstellen

**What to build:** Eine bereits eingerichtete Modellinstanz kann nach einer Störung selbstständig wieder betriebsbereit werden und nimmt erst danach neue Aufträge an.

**Blocked by:** 03: Auftragsfristen bis zum Ergebnis durchsetzen; 04: Parallele Ausführung und Auftragsaufnahme begrenzen; 06: Inferenzauftrag sicher an einen freigegebenen IPC senden.

**Status:** ready-for-agent

- [ ] Ein Hänger oder eine anderweitige Störung einer eingerichteten Modellinstanz wird erkannt und ihre fehlende Bereitschaft lokal sowie gegenüber freigegebenen IPCs sichtbar.
- [ ] Die Wiederherstellung erfolgt über einen ausdrücklich vorgesehenen Mechanismus der eigenen Modellinstanz mit konfigurierbar begrenzten Neustartversuchen.
- [ ] Erst eine erfolgreiche Bereitschaftsprüfung erlaubt neue Aufträge für diese Instanz.
- [ ] Noch laufende Berechnungen geben keinen Ausführungsplatz frei, bevor ihr tatsächliches Ende oder der Abbruch bestätigt ist.
- [ ] Es werden keine zusätzlichen Modelle platziert und keine anderen Anlagenanwendungen zur Wiederherstellung verändert.
- [ ] Integrationstests mit einer gezielt hängenden Modellinstanz weisen Sperre, begrenzte Wiederherstellung, ausgeschöpftes Neustartlimit und anschließende erneute Auftragsbearbeitung nach.
