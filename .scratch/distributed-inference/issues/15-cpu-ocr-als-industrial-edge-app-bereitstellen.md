# 15: CPU-OCR als Industrial Edge App bereitstellen

**What to build:** Der Betreiber erhält ein installierbares Industrial-Edge-App-Paket, mit dem ein Einzelbildauftrag lokal oder über einen freigegebenen IPC zu einem abrufbaren OCR-Ergebnis führt.

**Blocked by:** 05: Einzelbilder mit einer CPU-OCR-Modellinstanz auswerten; 06: Inferenzauftrag sicher an einen freigegebenen IPC senden.

**Status:** ready-for-agent

- [ ] Die bestehende Anwendung einschließlich CPU-OCR-Anbindung wird als Siemens Industrial Edge App paketiert; Einrichtung und freigegebene Netzwerkendpunkte sind dokumentiert.
- [ ] Geräteidentitäten, Anwendungen, Profile und Betriebsgrenzen lassen sich über die vorgesehenen Konfigurationsdateien beziehungsweise dokumentierten Schnittstellen einrichten.
- [ ] Nach Einrichtung funktioniert die Auftragsbearbeitung ohne Internet; kryptografische Prüfungen erzeugen keine unvereinbar notwendige Onlineabhängigkeit.
- [ ] Dauerhafte App-Daten und Neustartverhalten sind für die Zielplattform eingerichtet. Ein bereits abgeschlossenes Ergebnis bleibt nach App-Neustart abrufbar.
- [ ] Eine reproduzierbare Paket- und Integrationsprüfung demonstriert einen echten CPU-OCR-Auftrag samt Ergebnisabruf und sicherem Gerätezugriff.
- [ ] Geräte- und Runtime-Voraussetzungen sowie die Grenze zwischen lokal reproduzierbarer Paketprüfung und noch erforderlicher Abnahme auf den vorgesehenen IEDs sind ausdrücklich dokumentiert.
