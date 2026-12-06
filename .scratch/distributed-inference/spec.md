# Verteilte Edge-Inferenz auf Siemens Industrial Edge

Status: ready-for-agent

Grundlage: die im Designinterview bestätigten Entscheidungen Q1 bis Q37 und die anschließende Beauftragung zur Veröffentlichung als Spezifikation. Der Status bezeichnet die Bereitschaft zur technischen Ausarbeitung und Implementierung des beschriebenen Piloten. Die gerätespezifische Produktionsabnahme folgt den unten festgelegten Nachweisen.

## Problem Statement

An mehreren Anlagen stehen Anlagen-IPCs mit unterschiedlich ausgelasteter Rechenleistung. Eine Anwendung kann auf ihrem eigenen Anlagen-IPC auf Inferenzergebnisse warten, während andere Anlagen-IPCs freie Kapazität besitzen. Gleichzeitig benötigt dieselbe Auswertung, etwa OCR, nicht auf jedem Gerät eine eigene Modellinstanz, wenn eine bereits bereitgestellte Instanz Aufträge weiterer Anlagen bearbeiten kann.

Der Anlagenbetreiber möchte freie Rechenleistung gemeinsam nutzen und bereitgestellte Modelle mehreren Anlagen zugänglich machen. Dafür darf er nicht jeden Inferenzauftrag manuell einem Gerät zuweisen müssen. Das System soll nach einmaliger Einrichtung innerhalb eines Standorts selbstständig arbeiten, Überlastung und Ausfälle behandeln und die Ressourcen der übrigen Anlagenanwendungen schützen. Fehlende oder verspätete Ergebnisse müssen für die aufrufende Anwendung eindeutig erkennbar sein.

## Solution

Die Anlagen-IPCs bilden einen ausdrücklich freigegebenen Inferenzverbund. Auf jedem teilnehmenden Industrial Edge Device wird eine Siemens Industrial Edge App bereitgestellt. Eine Anwendung übergibt vollständige Inferenzaufträge an ihren eigenen Anlagen-IPC. Dieser zuständige Anlagen-IPC sichert angenommene Aufträge dauerhaft, wählt eine passende erreichbare Modellinstanz und verantwortet Wiederholungen sowie den späteren Abruf von Zustand und Ergebnis.

Ausführungsziele werden anhand kompatibler Auswertungsprofile und der geschätzten Zeit bis zum Ergebnis ausgewählt. Priorisierte, begrenzte Warteschlangen, eine Prioritätsanhebung für länger wartende Aufträge und konfigurierbare Ressourcenbudgets regeln die Ausführung. Modelle werden zunächst manuell eingerichtet; bereits eingerichtete Modellinstanzen dürfen über einen begrenzten Wiederherstellungsmechanismus erneut betriebsbereit gemacht werden.

Der laufende Betrieb erfolgt nach Einrichtung ohne Internet und ohne dauerhaft erforderlichen zentralen Verteiler. Erreichbare Gerätegruppen arbeiten bei Netztrennungen weiter. Die erste praktische Auswertung verarbeitet Einzelbilder zu strukturierten OCR-Ergebnissen auf der CPU. Ein Pilot mit drei IPC-Rollen prüft die gemeinsame Modellnutzung und weist unter einer festgelegten Überlastsituation einen Vorteil gegenüber ausschließlich lokaler Bearbeitung nach.

## User Stories

1. Als Anlagenbetreiber möchte ich die Rechenleistung mehrerer Anlagen-IPCs gemeinsam nutzen, damit freie Kapazität auch anderen Anlagen zugutekommt.
2. Als Anlagenbetreiber möchte ich Inferenzaufträge eines ausgelasteten Anlagen-IPCs auf passende andere Geräte verteilen lassen, damit mehr Aufträge rechtzeitig abgeschlossen werden.
3. Als Anlagenbetreiber möchte ich bereitgestellte Modellinstanzen mehreren Anlagen zugänglich machen, damit dieselbe Auswertung nicht auf jedem Anlagen-IPC eingerichtet werden muss.
4. Als Anwendungsentwickler möchte ich vollständige Inferenzaufträge übergeben, damit die Anwendung die Berechnung eines einzelnen Modells nicht selbst über Geräte aufteilen muss.
5. Als Anlagenbetreiber möchte ich den ersten Inferenzverbund innerhalb eines Standorts betreiben, damit die beteiligten Anlagen-IPCs gezielt miteinander vernetzt werden können.
6. Als Anlagenbetreiber möchte ich nach einmaliger Einrichtung ohne Internet und ohne manuelle Einzelzuweisung weiterarbeiten, damit der laufende Betrieb eigenständig bleibt.
7. Als Anlagenbetreiber möchte ich die Verteilung ohne dauerhaft erforderlichen zentralen Verteiler betreiben, damit dessen Verfügbarkeit keine zusätzliche Voraussetzung für alle Aufträge ist.
8. Als Anwendungsentwickler möchte ich Aufträge an meinen eigenen Anlagen-IPC übergeben, damit Zielwahl und Wiederholungen von einer festen zuständigen Stelle verantwortet werden.
9. Als Anwendungsentwickler möchte ich ein bestimmtes versioniertes Auswertungsprofil anfordern, damit das Ergebnis zu der erwarteten Modellversion, Verarbeitung und Datenstruktur passt.
10. Als Anlagenbetreiber möchte ich Modelle und Modellinstanzen zunächst manuell einrichten, damit der zugelassene Modellbestand bewusst festgelegt wird.
11. Als Modellintegrator möchte ich Inferenzsoftware über einen einheitlichen Modelladapter anbinden, damit unterschiedliche Auswertungen dieselbe Verteilung nutzen können.
12. Als Modellintegrator möchte ich das Auswertungsprofil und die Betriebsbereitschaft einer Modellinstanz bereitstellen, damit Aufträge nur an geeignete betriebsbereite Instanzen gelangen.
13. Als Anlagenbetreiber möchte ich eingerichtete Modellinstanzen nach einem Hänger begrenzt automatisch wiederherstellen lassen, damit vorübergehende Störungen selbstständig behoben werden können.
14. Als Anwendungsentwickler möchte ich einen eindeutigen Nichtverfügbarkeitsfehler erhalten, wenn keine passende Modellinstanz erreichbar ist, damit die Anwendung diesen Zustand gezielt behandeln kann.
15. Als Anwendungsentwickler möchte ich jedem Auftrag eine Auftragspriorität niedrig, normal oder hoch geben, damit seine fachliche Dringlichkeit berücksichtigt wird.
16. Als Anlagenbetreiber möchte ich einen Standardwert für die Auftragspriorität je Anwendung konfigurieren, damit häufige Aufträge ohne zusätzliche Einzelentscheidung passend eingeordnet werden.
17. Als Anwendungsentwickler möchte ich innerhalb derselben effektiven Priorität ältere Aufträge zuerst bearbeiten lassen, damit die Reihenfolge nachvollziehbar bleibt.
18. Als Anwendungsentwickler möchte ich die effektive Priorität länger wartender Aufträge anheben lassen, damit sie bei fortlaufendem Eingang höher priorisierter Arbeit weiterhin eine Ausführungschance erhalten.
19. Als Anlagenbetreiber möchte ich laufende Berechnungen bei Eingang höher priorisierter Aufträge weiterlaufen lassen, damit Prioritätswechsel keine bereits laufende Modellberechnung unterbrechen.
20. Als Anwendungsentwickler möchte ich ausführbare Aufträge trotz anderer blockierter Aufträge starten lassen, damit eine beschäftigte Modellinstanz keine unbeteiligte freie Instanz aufhält.
21. Als Anlagenbetreiber möchte ich eigene und fremde Aufträge bei gleicher effektiver Priorität gleich behandeln, damit der Inferenzverbund tatsächlich gemeinsam nutzbar ist.
22. Als Anlagenbetreiber möchte ich die Zahl gleichzeitiger Berechnungen je Anlagen-IPC begrenzen, damit die gesamte Inferenzlast kontrolliert bleibt.
23. Als Modellintegrator möchte ich die Parallelität zusätzlich je Modellinstanz begrenzen, damit deren nachgewiesene Ausführungsfähigkeit eingehalten wird.
24. Als Anwendungsentwickler möchte ich Übertragung, Wartezeit und Ausführung bei der Zielwahl berücksichtigen lassen, damit ein vermeintlich freier IPC nicht allein wegen seiner Auslastungsanzeige ausgewählt wird.
25. Als Anlagenbetreiber möchte ich gemessene Laufzeiten und aktuelle Warteschlangeninformationen für die Zielwahl verwenden, damit die Auswahl auf den beobachteten Betriebsbedingungen beruht.
26. Als Anwendungsentwickler möchte ich eine erneute Zielwahl nach einer ausdrücklichen Aufnahmeablehnung ermöglichen, damit zwischenzeitlich belegte Geräte nicht den gesamten Auftrag verhindern.
27. Als Anlagenbetreiber möchte ich die Anzahl wartender Aufträge begrenzen, damit eine Überlastsituation keine unbegrenzte Warteschlange erzeugt.
28. Als Anlagenbetreiber möchte ich auch die gesamte Eingabedatenmenge wartender Aufträge begrenzen, damit große Bilder innerhalb des verfügbaren Speicherbudgets bleiben.
29. Als Anwendungsentwickler möchte ich einen eindeutigen Überlastungsfehler erhalten, wenn kein Ziel einen Auftrag aufnehmen kann, damit die Anwendung ihre Anlagenreaktion selbst festlegen kann.
30. Als Anlagenbetreiber möchte ich die gesamte Inferenzsoftware innerhalb eines Ressourcenbudgets betreiben, damit andere Anlagenanwendungen ausreichend Ressourcen behalten.
31. Als Anwendungsentwickler möchte ich eine eindeutige Auftragskennung vor dem ersten Absenden vergeben, damit eine verlorene Annahmebestätigung nicht automatisch einen zweiten Auftrag erzeugt.
32. Als Anwendungsentwickler möchte ich bei erneuter Einreichung mit gleicher Kennung und gleichem Inhalt den vorhandenen Auftrag erhalten, damit Verbindungsfehler innerhalb der Aufbewahrung ohne doppelte Auftragserstellung behandelt werden können.
33. Als Anwendungsentwickler möchte ich eine Ablehnung bei gleicher Kennung und anderem Inhalt erhalten, damit die Identität eines bestehenden Auftrags unverändert bleibt.
34. Als Anwendungsentwickler möchte ich die Annahme erst nach dauerhafter lokaler Sicherung bestätigt bekommen, damit bestätigte Aufträge einen Neustart des zuständigen IPCs überstehen können.
35. Als Anwendungsentwickler möchte ich Zustand und Ergebnis anhand der Auftragskennung separat abrufen, damit während der Berechnung keine durchgehend offene Verbindung erforderlich ist.
36. Als Anwendungsentwickler möchte ich nach einer Verbindungsunterbrechung denselben Auftrag wieder abfragen, damit der Zugriff auf eine bereits angenommene Bearbeitung fortgesetzt werden kann.
37. Als Anwendungsentwickler möchte ich eine maximale Zeit für den gesamten Auftrag festlegen, damit Übertragung und Warteschlange in die zeitliche Anforderung eingehen.
38. Als Anwendungsentwickler möchte ich die ursprüngliche Auftragsfrist auch bei Wiederholungen beibehalten, damit ein technischer Fehler die zeitliche Gültigkeit nicht verlängert.
39. Als Anwendungsentwickler möchte ich ein bis zur Frist beim zuständigen IPC dauerhaft gespeichertes Ergebnis als rechtzeitig bearbeitet erkennen, damit ein späterer Abruf den abgeschlossenen Auftrag nicht nachträglich in einen Fristfehler verwandelt.
40. Als Anlagenanwendung möchte ich Ergebniszeitpunkt und Auftragsfrist erhalten, damit ich die weitere Verwendbarkeit des Ergebnisses selbst beurteilen kann.
41. Als Anwendungsentwickler möchte ich einen eindeutigen Fristfehler erhalten, wenn kein rechtzeitiges Ergebnis vorliegt, damit die Anwendung auf fehlende Ergebnisse reagieren kann.
42. Als Anlagenbetreiber möchte ich abgelaufene wartende Aufträge entfernen lassen, damit sie keine neue Ausführungskapazität mehr belegen.
43. Als Modellintegrator möchte ich laufende Berechnungen nach Fristablauf nur über einen unterstützten Abbruch beenden, damit die Ausführungssteuerung die Fähigkeiten der Modellinstanz respektiert.
44. Als Anlagenbetreiber möchte ich Ausführungsplätze erst nach tatsächlichem Ende oder bestätigtem Abbruch freigeben, damit noch laufende Berechnungen nicht als freie Kapazität erscheinen.
45. Als Anwendungsentwickler möchte ich nach einem technischen Fehler oder unklarem Ausgang einen begrenzten weiteren Ausführungsversuch erlauben, damit ein Auftrag innerhalb seiner Restzeit noch erfolgreich werden kann.
46. Als Anlagenbetreiber möchte ich die Zahl der Ausführungsversuche begrenzen, damit Wiederholungen die Überlastung nicht unkontrolliert verstärken.
47. Als Anwendungsentwickler möchte ich ungültige Eingabedaten ohne erneute Ausführung zurückweisen, damit derselbe fachliche Eingabefehler nicht mehrfach berechnet wird.
48. Als Anwendungsentwickler möchte ich trotz möglicher doppelter Berechnung höchstens ein gültiges Ergebnis akzeptieren, damit ein Auftrag für die Anwendung eindeutig abgeschlossen wird.
49. Als Anlagenbetreiber möchte ich gespeicherte Auftragszustände nach dem Neustart ihres zuständigen IPCs wiederherstellen, damit eine Weiterbearbeitung innerhalb der ursprünglichen Frist möglich bleibt.
50. Als Anlagenbetreiber möchte ich bei Ausfall eines IPCs die eigenen Aufträge anderer IPCs weiterbearbeiten lassen, damit sich der Ausfall nicht zwangsläufig auf den ganzen Inferenzverbund auswirkt.
51. Als Anlagenbetreiber möchte ich teilnehmende Anlagen-IPCs ausdrücklich freigeben, damit ein neu angeschlossenes Gerät nicht allein durch seine Netzverbindung Zugang erhält.
52. Als Anlagenbetreiber möchte ich die Identität kommunizierender IPCs gegenseitig prüfen und ihre Verbindung verschlüsseln, damit Aufträge und Bilder nur zwischen berechtigten Geräten ausgetauscht werden.
53. Als Anlagenbetreiber möchte ich jeder aufrufenden Anwendung eine eigene Identität geben, damit ihre Berechtigungen getrennt festgelegt werden können.
54. Als Anlagenbetreiber möchte ich erlaubte Auswertungsprofile und eine maximale Auftragspriorität je Anwendung konfigurieren, damit Anwendungen nur ihre freigegebenen Fähigkeiten nutzen.
55. Als Anwendungsentwickler möchte ich ausschließlich die eigenen Aufträge und Ergebnisse abrufen dürfen, damit die Kenntnis fremder Auftragskennungen keinen Datenzugriff eröffnet.
56. Als Anlagenbetreiber möchte ich bei Netztrennungen jede noch verbundene Gerätegruppe weiterarbeiten lassen, damit erreichbare Kapazität weiterhin nutzbar bleibt.
57. Als Anlagenbetreiber möchte ich Bilder löschen lassen, sobald der Auftrag und seine laufenden Versuche sie nicht mehr benötigen, damit unnötige Eingabedaten keinen Speicher belegen.
58. Als Anwendungsentwickler möchte ich Ergebnisse und Kennungszuordnungen für eine konfigurierbare Dauer wiederfinden, damit Abruf und Wiederholungserkennung einen klaren zeitlichen Rahmen haben.
59. Als Anlagenbetreiber möchte ich bei vollem Speicher neue Aufträge ablehnen, damit laufende Aufträge und bereits zugesagte Aufbewahrungszeiten geschützt bleiben.
60. Als Anlagenbetreiber möchte ich eine lokale gemeinsame Zeitbasis verwenden, damit gespeicherte Auftragsfristen ohne Internet konsistent bewertet werden können.
61. Als Anlagenbetreiber möchte ich gespeicherte Aufträge nach einem Neustart erst bei plausibler Zeit fortsetzen, damit eine unzuverlässige Uhr keine vermeintlich gültigen Restfristen erzeugt.
62. Als Anlagenbetreiber möchte ich einen IPC bei erkannten erheblichen Zeitfehlern für neue Aufträge sperren, damit neue zeitgebundene Bearbeitungen nicht auf dieser Grundlage angenommen werden.
63. Als Anlagenbetreiber möchte ich die Anwendung innerhalb von Siemens Industrial Edge installieren und betreiben, damit sie zur vorgesehenen Edge-Plattform gehört.
64. Als Modellintegrator möchte ich den ersten OCR-Anwendungsfall auf der CPU ausführen können, damit der Pilot keine spezielle GPU-Unterstützung voraussetzt.
65. Als Modellintegrator möchte ich weitere Auswertungsprofile und hardwareabhängige Beschleunigung hinter derselben Modellschnittstelle ergänzen können, damit die Verteilung dafür nicht fachlich neu entworfen werden muss.
66. Als Anlagenbetreiber möchte ich den Verbund über Konfigurationsdateien und eine dokumentierte API einrichten, damit Geräte, Profile und Betriebsgrenzen nachvollziehbar festgelegt sind.
67. Als Anlagenbetreiber möchte ich Modellbereitschaft, Warteschlangen und laufende Versuche abrufen, damit ich Engpässe und Störungen erkennen kann.
68. Als Anlagenbetreiber möchte ich Zielwahl, Wartezeiten, Ausführungszeiten und Fehlergründe nachvollziehen, damit Verteilungsentscheidungen und Fristverletzungen untersuchbar sind.
69. Als Anlagenbetreiber möchte ich Betriebslogs ohne Bildinhalte erhalten, damit die Diagnose keine zusätzliche Ablage der Eingabebilder erzeugt.
70. Als Anlagenbetreiber möchte ich im Pilot zwei kompatible OCR-Ausführungsziele und einen Auftraggeber ohne eigenes OCR-Modell verwenden, damit sowohl gemeinsame Modellnutzung als auch Ausweichverhalten sichtbar werden.
71. Als Entwickler möchte ich eine steuerbar langsame Testauswertung und gezielt erzeugte Störungen verwenden, damit Warteschlangen, Prioritäten, Fristen und Wiederholungen reproduzierbar geprüft werden können.
72. Als Anlagenbetreiber möchte ich verteilte Bearbeitung mit ausschließlich lokaler Bearbeitung desselben festgelegten Auftragsstroms vergleichen, damit der Nutzen unter definierter Überlast messbar wird.
73. Als Anlagenbetreiber möchte ich Produktionslatenzen, Kapazitätsgrenzen und die Auswirkungen auf übrige Anwendungen auf den vorgesehenen Geräten messen, damit der produktive Einsatz anhand tatsächlicher Bedingungen beurteilt wird.

## Implementation Decisions

1. **Plattform und Betriebsumfang:** Die erste Version wird als Siemens Industrial Edge App auf Industrial Edge Devices für einen Standort bereitgestellt. Der laufende Betrieb nach Einrichtung erfolgt ohne Internet und ohne manuelle Zuweisung einzelner Aufträge. Einrichtung, Wartung und Deployment sind davon getrennte Betriebsschritte.

2. **Dezentrale Verantwortung:** Jeder Anlagen-IPC kann Inferenzaufträge annehmen und passende andere IPCs finden. Ein dauerhaft erforderlicher zentraler Verteiler gehört nicht zum Laufzeitmodell. Diese Entscheidung entspricht ADR-0001.

3. **Auftragszuständigkeit:** Die Anwendung übergibt den Auftrag an ihren eigenen zuständigen Anlagen-IPC. Dieser verantwortet Zielwahl, Wiederholungen und Ergebnisabruf. Ein ausführender Anlagen-IPC bearbeitet angenommene Ausführungen und reicht sie nicht eigenständig über weitere IPCs weiter.

4. **Fachliche Module:** Benötigt werden Auftragsverwaltung einschließlich lokaler Sicherung und Ergebnisabruf, Zielwahl, lokale Ausführungssteuerung, Modellanbindung, Verbundkommunikation sowie Konfiguration und Betriebsbeobachtung. Diese Verantwortlichkeiten beschreiben fachliche Grenzen; eine konkrete Aufteilung in Prozesse, Bibliotheken oder Container ist noch nicht ausgewählt.

5. **Auswertungsprofile:** Ein Inferenzauftrag benennt ein bestimmtes versioniertes Auswertungsprofil. Austauschbare Modellinstanzen stimmen in Modellversion, Vor- und Nachverarbeitung sowie Ein- und Ausgabeformat überein. Die alleinige Bezeichnung OCR reicht für Kompatibilität nicht aus.

6. **Modelladapter:** Jede Modellinstanz wird über eine einheitliche lokale Schnittstelle für Auswertungsprofil, Betriebsbereitschaft und Ausführung angebunden. Ein unterstützter Abbruch wird berücksichtigt. Konkrete Protokolle und das vollständige OCR-Auswertungsprofil werden anhand der bestätigten Anforderungen technisch ausgearbeitet.

7. **Manuelle Erstbereitstellung und Wiederherstellung:** Modelle, Adapter und Auswertungsprofile werden zunächst manuell eingerichtet und registriert. Die Verteilung platziert keine zusätzlichen Modelle oder Instanzen automatisch. Eine bereits eingerichtete Modellinstanz darf nach einem Hänger über ihren vorgesehenen Betriebsmechanismus begrenzt wiederhergestellt werden. Erst eine erfolgreiche Bereitschaftsprüfung erlaubt neue Aufträge. Dies ist die ausdrücklich bestätigte Erweiterung der ursprünglich rein manuellen Modellbereitstellung.

8. **Einheit des Auftrags:** Es werden vollständige Inferenzaufträge verteilt. Eine einzelne Modellberechnung wird nicht über mehrere IPCs aufgeteilt. Die erste echte Auswertung verarbeitet Einzelbilder zu strukturierten OCR-Ergebnissen; weitere Auswertungsprofile bleiben über dieselbe Anbindung ergänzbar.

9. **Öffentlicher Auftragsvertrag:** Die Anwendung liefert eine vor dem ersten Absenden vergebene eindeutige Kennung, das gewünschte Auswertungsprofil, Eingabedaten, Auftragspriorität und die zeitliche Anforderung. Die authentifizierte Anwendungsidentität bestimmt die Zugriffsrechte. Zustand und Ergebnis werden separat abgefragt. Die konkrete Darstellung, Endpunktstruktur und das Transportprotokoll sind noch nicht festgelegt.

10. **Wiederholte Einreichung:** Innerhalb der Aufbewahrung führt dieselbe Kennung mit demselben Inhalt zum bestehenden Auftrag. Dieselbe Kennung mit abweichendem Inhalt wird zurückgewiesen. Die Zuordnung wird zusammen mit der Auftragsverwaltung dauerhaft geführt. Die Wiederholungserkennung gilt nur für die konfigurierte Aufbewahrungsdauer, entsprechend ADR-0002.

11. **Dauerhafte Annahme und Wiederanlauf:** Die Annahme an die Anwendung wird erst nach dauerhafter lokaler Sicherung bestätigt. Nach einem Neustart stellt der zuständige IPC gespeicherte Auftragszustände wieder her; die ursprüngliche Frist bleibt unverändert. Eine automatische Übernahme dieser Zuständigkeit durch andere IPCs ist nicht vorgesehen. Die Entscheidung entspricht ADR-0003.

12. **Auftragsfrist:** Die maximale Auftragszeit umfasst Übertragung und Warteschlange ab dem Absenden. Rechtzeitig ist ein Ergebnis, das bis zur Auftragsfrist beim zuständigen IPC dauerhaft gespeichert vorliegt. Ein späterer Abruf ändert einen rechtzeitig abgeschlossenen Auftrag nicht in einen Fristfehler. Ergebniszeitpunkt und Frist bleiben sichtbar; über die weitere Verwendbarkeit entscheidet die Anlage.

13. **Fristablauf:** Ohne rechtzeitiges Ergebnis entsteht ein eindeutiger Fristfehler. Wartende abgelaufene Aufträge werden aus der Ausführungswarteschlange entfernt. Bereits laufende Berechnungen werden nur bei unterstütztem Abbruch beendet; verspätete Ergebnisse werden verworfen. Ein Ausführungsplatz wird erst nach tatsächlichem Ende oder bestätigtem Abbruch freigegeben.

14. **Wiederholte Ausführung:** Nach technischem Fehler oder unklarem Ausgang darf innerhalb der Restzeit ein weiterer Ausführungsversuch erfolgen. Die Höchstzahl ist konfigurierbar und beträgt anfangs zwei Versuche insgesamt. Kennung und ursprüngliche Frist bleiben gleich. Ungültige Eingabedaten werden ohne Wiederholung zurückgewiesen. Vorsorgliche parallele Kopien werden nicht gestartet; bei unklarem Ausgang kann ein vorheriger Versuch noch laufen. Trotz möglicher doppelter Berechnung wird höchstens ein gültiges Ergebnis akzeptiert. Diese Entscheidung entspricht ADR-0002.

15. **Lokale Warteschlange:** Jeder IPC besitzt eine gemeinsame priorisierte Ausführungswarteschlange für seine bereitgestellten Modelle. Gewählt wird der höchstpriorisierte aktuell ausführbare Auftrag. Eine beschäftigte oder nicht bereite Modellinstanz blockiert keine anderen ausführbaren Aufträge.

16. **Prioritätsregeln:** Die Stufen sind niedrig, normal und hoch; je Anwendung gibt es einen konfigurierbaren Standardwert. Innerhalb derselben effektiven Stufe werden ältere Aufträge zuerst bearbeitet. Nach einer konfigurierbaren Wartezeit kann die effektive Priorität schrittweise steigen; die ursprüngliche Priorität bleibt nachvollziehbar. Prioritätsänderungen unterbrechen keine laufende Berechnung und machen abgelaufene Aufträge nicht wieder gültig. Eigene und fremde Aufträge werden bei gleicher effektiver Priorität gleich behandelt.

17. **Parallelität:** Die Zahl gleichzeitiger Berechnungen ist je IPC und zusätzlich je Modellinstanz konfigurierbar begrenzt. Anfangs ist je Modellinstanz eine gleichzeitige Berechnung vorgesehen. Erhöhungen erfolgen anhand von Messungen.

18. **Zielwahl und Aufnahme:** Unter passenden, erreichbaren, betriebsbereiten Instanzen wird nach der geschätzten Zeit bis zum Ergebnis ausgewählt. Berücksichtigt werden gemessene Ausführungs- und Übertragungszeiten sowie aktuelle Warteschlangeninformationen. Das ausführende Gerät prüft seine Aufnahmefähigkeit selbst. Zwischenzeitliche Ablehnungen können eine weitere zulässige Zielwahl auslösen. Existiert nur eine passende aufnahmefähige Instanz, kann deren Warteschlange genutzt werden.

19. **Schätzungen und Fehler:** Eine Annahme bestätigt die Bearbeitung unter den vereinbarten Regeln und garantiert keinen rechtzeitigen Erfolg. Kein erreichbares passendes Profil führt zu einem Nichtverfügbarkeitsfehler; fehlende Aufnahmekapazität zu einem Überlastungsfehler. Ungültige Eingaben, Kennungskonflikte, Fristverletzungen und technische Fehler müssen nach außen unterscheidbar und in den Betriebsinformationen nachvollziehbar sein.

20. **Warteschlangen- und Speichergrenzen:** Wartende Aufträge werden sowohl nach Anzahl als auch nach gesamter Eingabedatenmenge begrenzt. Bei ausgeschöpftem Auftragsspeicher werden neue Aufträge ausdrücklich abgelehnt. Laufende Aufträge und zugesagte Aufbewahrungszeiten bleiben geschützt. Reine Aufnahme- und Verbindungsversuche müssen im technischen Entwurf ebenfalls begrenzt werden; die Grenze der Ausführungsversuche darf dadurch nicht umgangen werden.

21. **Ressourcenbudget:** Die gesamte Inferenzsoftware arbeitet innerhalb eines ausdrücklich konfigurierten Budgets je IPC. Parallelität, Arbeitsspeicher und Auftragsspeicher werden begrenzt; die CPU-Zuteilung wird passend zum Gerät eingerichtet. Die Verteilung erweitert diese Grenzen nicht selbstständig. Die Auswirkungen auf übrige Anlagenanwendungen werden vor Produktion unter Überlast geprüft.

22. **Gerätefreigabe und Netztrennung:** Der Inferenzverbund besteht aus einer ausdrücklich konfigurierten Liste zugelassener IPCs. Nach Freigabe ermitteln die Geräte untereinander erreichbare Modellinstanzen und deren Zustand. Nicht erreichbare Instanzen werden nicht für neue Ausführungen gewählt. Bei Netztrennung arbeitet jede noch verbundene Gruppe mit erreichbaren Instanzen weiter; bestehende Aufträge behalten Zuständigkeit und Frist.

23. **Zugriffe:** IPCs authentifizieren sich gegenseitig und kommunizieren verschlüsselt. Jede Anwendung erhält eine eigene Identität mit erlaubten Auswertungsprofilen und maximal zulässiger Auftragspriorität. Sie darf nur ihre eigenen Aufträge und Ergebnisse abrufen. Eine bekannte Kennung allein berechtigt nicht zum Zugriff. Die Anbindung muss den bestätigten Offlinebetrieb ermöglichen.

24. **Datenlebenszyklus:** Eingabebilder werden gelöscht, sobald der Auftrag und seine laufenden Versuche sie nicht mehr benötigen. Ergebnisse und Kennungszuordnungen bleiben für eine konfigurierbare Dauer erhalten. Danach enden Ergebnisabruf und Wiederholungserkennung. Betriebslogs enthalten keine Bildinhalte.

25. **Zeitbasis:** Eine gemeinsame lokale Zeitbasis über einen lokalen Zeitdienst ist Voraussetzung für die zuverlässige Bewertung gespeicherter Fristen. Nach Neustart werden Aufträge erst bei plausibler Zeitbasis fortgesetzt. Erkannte erhebliche Zeitfehler sperren den betroffenen IPC für neue Aufträge; die Fristen werden nicht neu gestartet. Kriterien und Toleranzen werden technisch festgelegt. Diese Entscheidung entspricht ADR-0004.

26. **Betriebsoberfläche:** Die erste Version bietet Konfigurationsdateien, eine dokumentierte API sowie abrufbare Betriebszustände und Messwerte. Sichtbar sind Modellbereitschaft, Warteschlangen, laufende Versuche, Zielwahl, Warte- und Ausführungszeiten sowie Fehlergründe.

27. **Technische Auswahl:** Sprache, lokaler Auftragsspeicher und OCR-Referenzengine werden nach CPU-Lauffähigkeit, Offlinebetrieb, Industrial-Edge-Paketierbarkeit und Wartbarkeit ausgewählt und begründet. Konkrete Produkte und Bibliotheken sind noch nicht beschlossen. Eine spätere hardwareabhängige Beschleunigung bleibt hinter derselben Modellschnittstelle möglich.

28. **Pilot und Produktionsnachweis:** Der Pilot verwendet drei IPC-Rollen: A und B mit kompatibler OCR-Instanz sowie C als weiteren Auftraggeber ohne eigenes OCR-Modell. Hinzu kommt die steuerbar langsame Testauswertung. Die funktionale Abnahme und der Vergleich unter definierter Überlast sind Teil der Implementierung. Verbindliche Produktionslatenzen und Kapazitätsgrenzen ergeben sich erst aus Messungen auf den vorgesehenen Geräten.

## Testing Decisions

1. **Gemeinsame höchste Prüfgrenze:** Die öffentliche Auftrags-, Ergebnis- und Status-API eines vollständigen Inferenzverbunds ist die primäre Testgrenze. Darüber werden Auftragsverwaltung, Zielwahl, Warteschlangen, lokale Sicherung, Wiederholungen, Zugriffsrechte und Modellanbindung gemeinsam geprüft. Diese Grenze konkretisiert die bereits in Q27 und Q33 bestätigte Prüfung des Drei-IPC-Piloten.

2. **Vorhandene Testmöglichkeiten:** Das Repo enthält bisher keine ausführbare Anwendung und keine vorhandenen Tests. Es gibt deshalb keine vorhandenen Testmodule oder vergleichbare Tests, an die angeknüpft werden kann. Die bestätigte öffentliche API und die ohnehin erforderliche Modelladapterschnittstelle bilden die fachlichen Grenzen für die Implementierung; zusätzliche interne Zugriffe nur für Tests sind nicht vorgesehen.

3. **Gute Tests:** Tests stellen über dokumentierte Eingaben, Zustände, Ergebnisse und Fehler das von Anwendungen und Betreibern beobachtbare Verhalten fest. Sie prüfen keine privaten Funktionen, internen Datenbanktabellen, Containeraufteilungen oder konkrete Schedulingimplementierungen. Ein Wechsel der Sprache oder des lokalen Speichers soll diese fachlichen Erwartungen nicht ändern.

4. **Kontrollierbare Umgebung:** Die steuerbar langsame Testauswertung und gezielt erzeugte Verbindungsabbrüche, Modellfehler sowie Prozessneustarts machen die vereinbarten Fehlerfälle reproduzierbar. Die Testauswertung ersetzt in diesen Fällen die reale Modellberechnung an der bestehenden Adaptergrenze; fachliche Assertions bleiben an der öffentlichen API. Die CPU-basierte OCR-Auswertung erhält zusätzlich reale Integrationsprüfungen.

5. **Ergebnisse und Fehler vollständig prüfen:** Jeder Test prüft den beobachtbaren Abschluss, soweit erforderlich auch den vorherigen Zustand. Erwartet werden korrekte Profilzuordnung, abrufbares Ergebnis oder unterscheidbarer Fehler, ursprüngliche Frist und nachvollziehbare Betriebsinformationen. Warten erfolgt auf beobachtbare Bedingungen mit begrenzter Testdauer.

6. **Gemeinsame Modellnutzung:** C besitzt keine OCR-Instanz. C reicht Einzelbilder ein und erhält über A oder B ein strukturiertes OCR-Ergebnis für das angeforderte Auswertungsprofil. Ein inkompatibles Modell darf nicht als Ersatz gewählt werden.

7. **Zielwahl:** Unter kontrolliert unterschiedlicher Warte- und Übertragungszeit wird das voraussichtlich günstigere passende Ziel genutzt. Ablehnungen wegen zwischenzeitlich erreichter Grenzen werden behandelt. Der Test verlangt keine globale Optimalität unter gleichzeitig wechselnder Last.

8. **Prioritäten und Ausführbarkeit:** Hohe effektive Priorität wird unter ausführbaren Aufträgen bevorzugt. Gleich priorisierte Aufträge behalten ihre Altersreihenfolge. Die konfigurierte Prioritätsanhebung wirkt nachvollziehbar. Eine beschäftigte Modellinstanz hält andere ausführbare Aufträge nicht auf, und höher priorisierte Neuankömmlinge unterbrechen keine laufende Berechnung. Lokale und fremde Aufträge folgen denselben Regeln.

9. **Aufnahme und Ressourcengrenzen:** Anzahl und Eingabedatenmenge wartender Aufträge sowie IPC- und Modellparallelität werden jeweils bis zur Grenze belastet. Volle Warteschlangen oder voller Auftragsspeicher erzeugen den vereinbarten Fehler. Bereits angenommene Aufträge und zugesagte Aufbewahrung bleiben geschützt.

10. **Bestätigung, Wiederholung und Neustart:** Nach dauerhafter Sicherung und verlorener Annahmebestätigung führt eine erneute Einreichung innerhalb der Aufbewahrung zum vorhandenen Auftrag. Abweichender Inhalt mit gleicher Kennung wird abgelehnt. Ein Neustart des zuständigen IPCs erhält Auftrag und ursprüngliche Frist; andere IPCs übernehmen dessen Zuständigkeit nicht automatisch.

11. **Fristen und spätere Abfrage:** Vor Fristablauf beim zuständigen IPC gespeicherte Ergebnisse bleiben bei späterem Abruf als rechtzeitig bearbeitet erkennbar. Verspätete Ergebnisse werden verworfen. Abgelaufene wartende Aufträge starten nicht neu. Nicht beendete oder nicht bestätigt abgebrochene Berechnungen geben keinen Ausführungsplatz vorzeitig frei.

12. **Unklarer Ausgang und Versuchslimit:** Ein ausführender IPC wird nach Annahme unerreichbar. Ein zulässiger weiterer Versuch verwendet dieselbe Auftragskennung und ursprüngliche Frist. Die Höchstzahl von anfangs zwei Ausführungsversuchen bleibt auch nach Neustarts maßgeblich; trotz möglicher doppelter Berechnung wird höchstens ein gültiges Ergebnis akzeptiert. Ungültige Eingaben lösen keinen erneuten Ausführungsversuch aus.

13. **Modellstörung und Netztrennung:** Eine gestörte eingerichtete Instanz wird nur über den vorgesehenen begrenzten Wiederherstellungsmechanismus behandelt und erst nach Bereitschaftsprüfung wieder verwendet. Getrennte Gruppen nutzen ihre erreichbaren Profile weiter. Nicht erreichbare Profile erzeugen Nichtverfügbarkeit und bestehende Aufträge behalten ihre Zuständigkeit.

14. **Identitäten und Rechte:** Nicht freigegebene IPCs und unberechtigte Anwendungen erhalten keinen Zugriff. Erlaubte Profile und maximale Prioritäten werden geprüft. Die Kenntnis einer fremden Kennung eröffnet keinen Auftrag- oder Ergebniszugriff. Authentifizierung und Verschlüsselung zwischen IPCs gehören zur Integrationsabnahme.

15. **Aufbewahrung und Betriebsdaten:** Innerhalb der zugesagten Dauer bleiben Ergebnis und Kennungszuordnung verfügbar. Nach Ablauf ist diese Garantie beendet. Die vereinbarte Entfernung nicht mehr benötigter Bilder und der Ausschluss von Bildinhalten aus Betriebslogs werden geprüft. Dokumentierte Betriebsinformationen dienen der Beobachtung; ein bestimmtes internes Ablageschema ist kein Testvertrag.

16. **Zeitbasis:** Eine unplausible Zeitbasis verhindert nach Neustart die Fortsetzung gespeicherter Aufträge. Erkannte erhebliche Zeitfehler sperren neue Aufträge und erneuern keine Frist. Die technische Umsetzung muss diese Fälle in einer kontrollierten Testumgebung reproduzierbar machen.

17. **Vergleich unter definierter Überlast:** Für denselben festgelegten Auftragsstrom auf A wird ausschließlich lokale Bearbeitung mit erlaubtem Ausweichen auf B verglichen. Last, Profile, Fristen, Ressourcenbudgets und Messdauer werden dokumentiert. Die verteilte Ausführung muss in dieser festgelegten Überlastsituation mehr Aufträge fristgerecht abschließen. Der Vergleich begründet keine pauschale Beschleunigung für jede Lastsituation.

18. **Abnahme auf Zielgeräten:** Industrial-Edge-Paketierung, dauerhafte Datenablage, Wiederanlauf und die verfügbare Ressourcenbegrenzung werden auf den vorgesehenen Geräten geprüft. Vor Produktion werden Latenzen, Kapazitätsgrenzen und die Auswirkungen auf übrige Anlagenanwendungen unter Überlast gemessen. Ohne diese gerätespezifischen Messungen werden keine Produktionsleistungswerte zugesagt.

## Out of Scope

- Standortübergreifende Verteilung in der ersten Version.
- Aufteilung einer einzelnen Modellberechnung über mehrere Anlagen-IPCs.
- Automatisches Herunterladen, erstmaliges Laden oder Platzieren zusätzlicher Modelle und Modellinstanzen. Die begrenzte Wiederherstellung bereits eingerichteter Instanzen bleibt Bestandteil der Lösung.
- Geräteübergreifende Replikation der Auftragsverwaltung und automatische Übernahme der Zuständigkeit eines ausgefallenen IPCs.
- Vorsorgliche parallele Mehrfachausführung eines Auftrags zur Beschleunigung. Überschneidungen nach unklarem Ausgang bleiben entsprechend der Wiederholungsregel zulässig.
- Harte Echtzeitgarantien und universelle GPU-Unterstützung unabhängig vom Gerät.
- Eine zentrale grafische Bedienoberfläche; der erste Betriebsumfang besteht aus Konfiguration, dokumentierter API und abrufbaren Betriebsdaten.
- Entscheidung über Anlagenaktionen bei fehlenden, verspäteten oder inzwischen veralteten Ergebnissen. Diese Verantwortung verbleibt bei der jeweiligen Anlage.
- Unbegrenzte Ergebnisaufbewahrung oder unbegrenzte Erkennung wiederholter Einreichungen.
- Livevideoströme als erster OCR-Anwendungsfall; der Pilot verarbeitet Einzelbilder.
- Modelltraining oder die Optimierung der fachlichen OCR-Erkennungsqualität als eigenständige Funktion dieses Verteilungssystems.

## Further Notes

- Die fachliche Sprache richtet sich nach dem [Projektglossar](../../GLOSSARY.md). Die Spezifikation führt die bestätigten Einzelentscheidungen Q1 bis Q37 zusammen.
- Verbindliche Architekturentscheidungen sind [ADR-0001: dezentrale Auftragsverteilung](../../docs/adr/0001-dezentrale-auftragsverteilung.md), [ADR-0002: Wiederholungen bei unklarem Ausgang](../../docs/adr/0002-wiederholungen-bei-unklarem-ausgang.md), [ADR-0003: lokal gesicherte Auftragszuständigkeit](../../docs/adr/0003-lokal-gesicherte-auftragszustaendigkeit.md) und [ADR-0004: verlässliche Zeitbasis](../../docs/adr/0004-verlaessliche-zeit-fuer-auftragsfristen.md).
- Sprache, Auftragsspeicher, OCR-Referenzengine, konkreter Adaptervertrag, Transportprotokolle und Paketierungsdetails sind noch nicht als Produkte oder Bibliotheken ausgewählt. Ihre Auswahl gehört zur technischen Ausarbeitung innerhalb der festgelegten Kriterien; die Spezifikation behauptet keine bereits vorhandene Implementierung.
- Vor der gerätespezifischen Abnahme müssen konkretes IPC-Modell, Device-OS, verfügbare Ressourcen und repräsentative Produktionsdaten feststehen. Diese Informationen wurden im Interview nicht angegeben.
- Gerätespezifisch zu konfigurieren und zu dokumentieren sind insbesondere Auftragsfristen, Prioritätsstandardwerte und Berechtigungen, Wartezeiten für die Prioritätsanhebung, Parallelität, Warteschlangen- und Speichergrenzen, Ergebnisaufbewahrung, Wiederherstellungsgrenzen sowie Kriterien und Toleranzen für die Zeitbasis.
- Verfahren und Aktualitätsgrenzen des Zustandsaustauschs, Startwerte der Zeitschätzung sowie Grenzen von Aufnahme- und Verbindungsversuchen werden im technischen Entwurf festgelegt und im kontrollierten Pilotbetrieb überprüft. Daraus entstehen keine zusätzlichen Garantien über die vereinbarten Auftragsregeln hinaus.
- Der laufende Offlinebetrieb ist von Einrichtung, Konfiguration und Änderungen am installierten App-Bestand zu unterscheiden. Siemens dokumentiert lokale App-Ausführung ohne dauerhafte administrative Verbindung; die Datenpufferung bleibt Verantwortung der App. Quelle: [Evaluating Elevated Privileges of Industrial Edge Apps, v26.01](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.01/industrial-edge-platform-operation-setup-operate-utilize/security/industrial-edge-components-security-measures/industrial-edge-app-security/evaluating-elevated-privileges-of-industrial-edge-apps?contentId=otq0pbUuk_DSO9WS9i73BA).
- Siemens unterstützt eigene Docker-basierte Apps und dokumentiert externe Kommunikation über exponierte Dienste. Daraus ergibt sich die grundsätzliche Anbindungsmöglichkeit; konkrete Netzwerkfreigaben bleiben Einsatzvoraussetzung. Quellen: [Industrial Edge App, v26.09](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.09/industrial-edge-platform-operation-develop-an-application/developer-guide/industrial-edge-platform/industrial-edge-platform-introduction/industrial-edge-app?contentId=kEEK5hbwvVRE3d4T8Lri3w), [Network Communication, v26.09](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.09/industrial-edge-platform-operation-develop-an-application/developer-guide/industrial-edge-platform/network/network-in-app-level/network-communication?contentId=4PYLT5TRteHRiW_wi5Aqzg).
- Interne App-Volumes sind persistente Docker-Volumes. Deinstallation ist eine dokumentierte Grenze, bei der ein nicht gemeinsam genutztes Volume entfernt wird. Die Haltbarkeit der Auftragsdaten bei abruptem Stromverlust hängt zusätzlich von Speicherimplementierung und Zielgerät ab. Quelle: [Internal Volumes, v25.06](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v25.06/industrial-edge-platform-operation-develop-an-application/developer-guide/industrial-edge-platform/volume-storage/volume-types/internal).
- Dokumentierte Serviceattribute umfassen Speichergrenzen und CPU-Zuordnung; daraus folgt keine allgemeine CPU-Prozentquoten- oder Isolationsgarantie für unbekannte Geräte. Quelle: [Supported Service Attributes, v26.09](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.09/industrial-edge-platform-operation-develop-an-application/application-design/reference/supported-top-level-docker-elements-and-their-attributes/supported-service-attributes?contentId=NVW2IvmKxyIo8KuY7YGcyg).
- Container-Neustartrichtlinien allein belegen keinen Neustart aufgrund eines als ungesund gemeldeten Modellprozesses. Die Modellwiederherstellung benötigt einen ausdrücklichen Mechanismus der eigenen Modellinstanz. Quelle: [Industrial Edge App Development Hints, v26.04](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.04/industrial-edge-platform-operation-develop-an-application/developer-guide/industrial-edge-platform/industrial-edge-app-development-hints).
- Siemens dokumentiert lokalen NTP-Betrieb ohne Internet. Eine maximale Uhrabweichung oder sofortige Synchronisation nach einem Neustart ist damit nicht zugesichert. Quelle: [NTP Server, v26.09](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.09/industrial-edge-platform-operation-setup-operate-utilize/industrial-edge-management/utilize/iem-v2/devices/device-onboarding/device-configuration/procedure/network/ntp-server?contentId=OJL__mEZgO~0XeWX1BUMJQ).
- GPU-Zugriff und Echtzeitfähigkeiten hängen vom Gerät und dessen Software- und Ressourcenkonfiguration ab. Der CPU-Pilot setzt sie nicht voraus. Quellen: [Nvidia GPUs, v26.09](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.09/industrial-edge-platform-operation-build-a-device/device-building/resource-manager/gpu-allocation/nvidia-gpus?contentId=e8eoYnCNzl1hxWAYxT1Dsg), [Real-time Applications, v26.06](https://docs.industrial-operations-x.siemens.cloud/r/en-us/v26.06/industrial-edge-platform-operation-develop-an-application/developer-guide/industrial-edge-platform/resource-manager/real-time-applications?contentId=rrFpqq1codWL~cUlVBVpiQ).
