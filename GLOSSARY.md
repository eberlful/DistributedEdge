# Verteilte Edge-Inferenz

Gemeinsame Begriffe für die Verteilung von Inferenzaufträgen zwischen den IPCs mehrerer Anlagen.

## Language

**Anlagen-IPC**:
Ein einer Anlage zugeordneter Industrie-PC, der an der gemeinsamen Bearbeitung von **Inferenzaufträgen** teilnimmt.

**Inferenzauftrag**:
Eine vollständige Aufgabe zur Auswertung von Eingabedaten nach einem bestimmten **Auswertungsprofil**, beispielsweise das Erkennen von Text in einem Bild.
_Avoid_: Inferenzaufgabe

**Inferenzmodell**:
Ein Modell für eine bestimmte Auswertungsaufgabe, beispielsweise die Texterkennung in Bildern.

**Modellinstanz**:
Eine auf einem **Anlagen-IPC** eingerichtete Ausprägung eines **Inferenzmodells** für ein bestimmtes **Auswertungsprofil**.

**Auswertungsprofil**:
Die versionierte fachliche Festlegung einer Auswertung einschließlich Modellversion, Vor- und Nachverarbeitung sowie Ein- und Ausgabeformat. Ein **Inferenzauftrag** fordert ein bestimmtes Auswertungsprofil an; passende **Modellinstanzen** erfüllen dieses Profil.

**Zuständiger Anlagen-IPC**:
Der **Anlagen-IPC**, an den eine Anwendung ihren **Inferenzauftrag** übergibt und der Zielwahl, Wiederholungen und Ergebnisrückgabe für diesen Auftrag verantwortet.

**Ausführender Anlagen-IPC**:
Der **Anlagen-IPC**, der einen **Inferenzauftrag** mit einer passenden **Modellinstanz** bearbeitet. Er kann zugleich der **zuständige Anlagen-IPC** sein.

**Inferenzverbund**:
Die Menge der ausdrücklich zugelassenen **Anlagen-IPCs**, die gemeinsam **Inferenzaufträge** bearbeiten können.

**Auftragspriorität**:
Die fachliche Dringlichkeitsstufe eines **Inferenzauftrags** relativ zu anderen wartenden Aufträgen.

**Auftragsfrist**:
Die zeitliche Grenze, bis zu der das Ergebnis eines **Inferenzauftrags** beim **zuständigen Anlagen-IPC** rechtzeitig vorliegen muss.
