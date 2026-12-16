from typing import Dict, List

# ---------------------------------------------------------------------------
#  Datenbasis (kürzbar/erweiterbar)
# ---------------------------------------------------------------------------
SUBJECTS = [
    "Deutsch",
    "Mathematik",
    "Englisch",
    "Wahlpflichtbereich - Französisch",
    "Wahlpflichtbereich - Spanisch",
    "Wahlpflichtbereich - Darstellen und Gestalten",
    "Wahlpflichtbereich - Natur und Technik",
    "MNT - Projekt Lutherpark",
    "Technisches Werken",
    "Geografie",
    "Chemie",
    "Physik",
    "Biologie",
    "Geschichte",
    "Evangelische Religionslehre",
    "Sport",
    "Werkstätten",
    "Lebenspraxis",
    "Medienbildung und Informatik",
    "Mitarbeit und Verhalten",
    # nur im Halbjahreszeugnis
    "Französisch Schnupperkurs",
    "Kunst",
    "Musik",
]

COMPETENCES: Dict[str, Dict[str, Dict[str, List[str]]]] = {
        "Deutsch": {
            "5": {
                "Texte rezipieren - Lese- und Hörverstehen": [
                    "Ich kann aktiv und sinnentnehmend zuhören.",
                    "Ich kann Informationen aus Texten entnehmen und wiedergeben.",
                    "Ich kann Informationen aus Texten mit Hilfe verschiedener Techniken (z. B. Leseprofi) entnehmen.",
                    "Ich kann die Absicht des Sprechers erkennen.",
                    "Ich kann Textarten an Gattungsmerkmalen und Gestaltungsmittel erkennen.",
                    "Ich kann Inhalt und Aussage von Texten wiedergeben.",
                    "Ich kann die Handlungsmuster von Texten (z. B. Märchen) erkennen.",
                ],
                "Texte produzieren - Sprechen": [
                    "Ich kann mich an Gesprächen und Diskussionen beteiligen.",
                    "Ich kann in Gesprächen Informationen austauschen und meine Meinung einfach begründet äußern.",
                    "Ich besitze Sicherheit im einfachen Berichten und im Beschreiben.",
                    "Ich kann freie Redebeiträge (Vorträge), ggf. mit Stichwortzettel, halten.",
                    "Ich kann Texte / Textpassagen fließend und gestaltend vorlesen (sinnbetont vortragen).",
                    "Ich kann kurze Texte auswendig rezitieren.",
                    "Ich kann Texte szenisch gestalten.",
                ],
                "Texte produzieren - Schreiben": [
                    "Ich kann Texte unter Berücksichtigung bestimmter inhaltlicher und formaler Angaben gliedern, planen und schreiben (z. B. Märchen etc.).",
                    "Ich kann handlungs- und produktorientiert mit Texten umgehen.",
                    "Ich kann eine leserliche Handschrift festigen.",
                ],
                "Sprachreflexion - Wortebene": [
                    "Ich kann einen Grundbestand an Rechtschreibregeln sicher anwenden.",
                    "Ich kann die Wortarten benennen und ihre Merkmale unterscheiden.",
                    "Ich kann die Wortarten in einem Satz erkennen.",
                    "Ich kann Wortbedeutungen erschließen und Wortfamilien nutzen.",
                    "Ich kann die verschiedenen Zeitformen benennen und erkennen.",
                    "Ich kann den eigenen Wortschatz zunehmend erweitern.",
                ],
                "Sprachreflexion - Satzebene": [
                    "Ich kann Grundregeln der Grammatik zunehmend sicher anwenden.",
                    "Ich kenne die Tempora der Verben und kann sie sicher anwenden.",
                    "Ich kenne die Regeln der Zeichensetzung (wörtlichen Rede etc.) und kann sie sicher anwenden.",
                    "Ich kann deklinieren und konjugieren sowie darüber reflektieren.",
                    "Ich kann die Regeln der Groß- und Kleinschreibung anwenden.",
                    "Ich kann Satzarten unterscheiden und bestimmen.",
                    "Ich kann einfache und zusammengesetzte Sätze mit überschaubaren Satzstrukturen unterscheiden und bilden (Haupt- und Nebensätze).",
                ],
                "Sprachreflexion - Textebene": [
                    "Ich kann die sprachlichen und formalen Merkmale eines Textes (z. B. literarische Texte, Sachtexte, Märchen etc.) erkennen, Informationen entnehmen und in ihrer Wirkung beschreiben.",
                ],
            },
            "6": {
                "Texte rezipieren - Lese- und Hörverstehen": [
                    "Ich kann Informationen aus Texten entnehmen und wiedergeben (Lesekompetenz).",
                    "Ich kann Textarten an Gattungsmerkmalen und Gestaltungsmittel erkennen.",
                    "Ich kann Merkmale kurzer literarischer Texte (z.B. Fabeln) nennen.",
                    "Ich kann Inhalt und Aussage von Texten wiedergeben (literarische Texte und Sachtexte).",
                    "Ich kann die eigene Lesefertigkeit zunehmend ausbauen.",
                ],
                "Texte produzieren - Sprechen": [
                    "Ich kann mich an Gesprächen und Diskussionen beteiligen.",
                    "Ich kann Gesprächs- und Diskussionsregeln einhalten.",
                    "Ich kann freie Redebeiträge, ggf. mit Stichwortzettel, leisten.",
                    "Ich kann Texte / Textpassagen fließend und gestaltend vorlesen.",
                ],
                "Texte produzieren - Schreiben": [
                    "Ich kann Texte unter Berücksichtigung bestimmter inhaltlicher und formaler Angaben planen und schreiben (z. B. Fabeln).",
                    "Ich kann handlungs- und produktorientiert mit Texten umgehen (verfassen/ umgestalten/Inhaltsangaben verfassen).",
                ],
                "Sprachreflexion - Wortebene": [
                    "Ich kann einen Grundbestand an Rechtschreibregeln sicher anwenden.",
                    "Ich kann die Wörter in einem Nachschlagewerk eigenständig nachschlagen.",
                    "Ich kann eine Fehleranalyse in Rechtschreibung durchführen.",
                    "Ich kann die Wortarten benennen und anwenden.",
                    "Ich kann den eigenen Wortschatz zunehmend erweitern.",
                ],
                "Sprachreflexion - Satzebene": [
                    "Ich kann einfache und zusammengesetzte Sätze mit überschaubaren Satzstrukturen unterscheiden und bilden.",
                    "Ich kann grammatische Grundregeln zunehmend sicher anwenden.",
                    "Ich kann die Satzglieder benennen und bestimmen.",
                    "Ich kenne die Tempora (Zeitformen) der Verben und kann sie sicher anwenden.",
                    "Ich kann die häufigsten Zeichensetzungsregeln befolgen.",
                    "Ich kann die wörtliche Rede sicher anwenden.",
                    "Ich kann Satzarten unterscheiden und bestimmen.",
                ],
                "Sprachreflexion - Textebene": [
                    "Ich kann die sprachlichen und formalen Merkmale eines Textes erkennen und in ihrer Wirkung beschreiben. (z.B. Merkmale von Fabeln)",
                ],
            },
            "7": {
                "Texte rezipieren - Lese- und Hörverstehen": [
                    "Ich kann Thema, Kernaussagen und Details detailliert wiedergeben sowie die Kommunikationsabsicht deuten.",
                    "Ich kann Textsorten an Gattungsmerkmalen und Gestaltungsmitteln erkennen (z.B. Sachtexte, literarische Texte und Lyrik).",
                    "Ich kann Informationen, Inhalte und Aussagen aus Texten entnehmen und wiedergeben.",
                    "Ich kann Gehörtes und Gelesenes vergegenwärtigen und zu Neuem in Beziehung setzen.",
                ],
                "Texte produzieren - Sprechen": [
                    "Ich kann mich an Gesprächen und Diskussionen sachbezogen beteiligen.",
                    "Ich kann argumentieren und meine eigene Meinung vertreten.",
                    "Ich kann Balladen u. a. Texte ausdrucksvoll vortragen.",
                    "Ich kann Kurzvorträge und Referate adressatengerecht und mit Medieneinsatz halten und Rollen gestaltend vortragen.",
                    "Ich kann Buchvorstellungen gestalten und medial mit PowerPoint umsetzen.",
                    "Ich kann eine mündliche Bewertung von Texten vornehmen.",
                ],
                "Texte produzieren - Schreiben": [
                    "Ich kann Texte unter Berücksichtigung bestimmter inhaltlicher und formaler Angaben planen und schreiben (u. a. Texte zusammenfassen, Inhaltsangaben schreiben).",
                    "Ich kann handlungs- und produktorientiert mit Texten umgehen (z.B. Berichte).",
                    "Ich kann zu einfachen und komplexeren Themen schriftlich begründet Stellung nehmen.",
                    "Ich kann formalisierte Texte wie Briefe oder Protokolle normgerecht schreiben und Texte strukturiert überarbeiten.",
                ],
                "Sprachreflexion - Wortebene": [
                    "Ich kann einen Grundbestand an Rechtschreibregeln sicher anwenden.",
                    "Ich kann die Wortarten erkennen und ihre Eigenschaften benennen.",
                    "Ich kann die Zeitformen unterscheiden und diese auch anwenden.",
                    "Ich kann Fremd- und Fachwörter korrekt verwenden und die Wirkung sprachlicher Mittel reflektieren.",
                ],
                "Sprachreflexion - Satzebene": [
                    "Ich kann grammatische Grundregeln zunehmend sicher anwenden.",
                    "Ich kann Satzglieder erkennen und ihre Eigenschaften benennen.",
                    "Ich kann Haupt- und Nebensätze sinnvoll und angemessen verknüpfen.",
                    "Ich kann komplexe Satzstrukturen analysieren und Interpunktion korrekt anwenden.",
                ],
                "Sprachreflexion - Textebene": [
                    "Ich kann die sprachlichen und formalen Merkmale eines Textes erkennen und in ihrer Wirkung beschreiben (z.B. Merkmale von Balladen).",
                    "Ich kann Informationen recherchieren und die gefundenen Quellen kritisch auswerten.",
                ],
            },
        },
        "Mathematik": {
            "5/6": {
                "Arithmetik / Algebra": [
                    "Ich kann natürliche, gebrochene und negative Zahlen lesen, ordnen und runden.",           # :contentReference[oaicite:0]{index=0}
                    "Ich kann Bruchteile zeichnerisch darstellen sowie kürzen und erweitern.",                    # :contentReference[oaicite:1]{index=1}
                    "Ich kann die vier Grundrechenarten schriftlich, halbschriftlich und im Kopf anwenden.",     # :contentReference[oaicite:2]{index=2}
                    "Ich kann Rechengesetze (Kommutativ-, Assoziativ-, Distributiv) gezielt einsetzen.",          # :contentReference[oaicite:3]{index=3}
                    "Ich kann einfache Terme aufstellen und Gleichungen/​Ungleichungen durch Probieren lösen.",  # :contentReference[oaicite:4]{index=4}
                ],
                "Funktionen": [
                    "Ich kann alltagsbezogene Zuordnungen (z. B. Weg-Zeit) erkennen, beschreiben und darstellen.",# :contentReference[oaicite:5]{index=5}
                    "Ich kann Tabellen, Texte, Diagramme und Graphen zielgerecht wählen und wechseln.",           # :contentReference[oaicite:6]{index=6}
                    "Ich kann Muster bei Zahlen und Figuren erkennen, verbal beschreiben und fortsetzen.",        # :contentReference[oaicite:7]{index=7}
                ],
                "Geometrie": [
                    "Ich kann Grundbegriffe wie Punkt, Strecke und Winkel korrekt verwenden.",                   # :contentReference[oaicite:8]{index=8}
                    "Ich kann Figuren zeichnen, verschieben und spiegeln, auch im Koordinaten­system.",          # :contentReference[oaicite:9]{index=9}
                    "Ich kann Umfang und Flächeninhalt von Quadraten, Rechtecken und zusammengesetzten Figuren berechnen.",  # :contentReference[oaicite:10]{index=10}
                    "Ich kann Würfel, Quader, Pyramiden, Zylinder etc. erkennen, Netze zuordnen und Modelle bauen.",         # :contentReference[oaicite:11]{index=11}
                ],
                "Stochastik": [
                    "Ich kann Daten in Ur- und Strichlisten erfassen, ordnen und in Diagrammen darstellen.",      # :contentReference[oaicite:12]{index=12}
                    "Ich kann Mittelwert, Median, Modalwert und Spannweite bestimmen und vergleichen.",           # :contentReference[oaicite:13]{index=13}
                    "Ich kann einfache Zufallsexperimente durchführen und Wahrscheinlichkeiten als sicher/​unmöglich/​wahrscheinlich beschreiben.",  # :contentReference[oaicite:14]{index=14}
                ],
            },
            "7/8": {
                "Arithmetik / Algebra": [
                    "Ich kann rationale Zahlen darstellen, ordnen, runden und in Potenz­schreibweise angeben.",  # :contentReference[oaicite:15]{index=15}
                    "Ich kann Terme umformen (ausmultiplizieren, Klammern auflösen, zusammenfassen) und Werte berechnen.",  # :contentReference[oaicite:16]{index=16}
                    "Ich kann lineare Gleichungen sowie einfache lineare Gleichungs­systeme lösen.",             # :contentReference[oaicite:17]{index=17}
                    "Ich kann Quadratzahlen, Quadrat- und Kubik­wurzeln bestimmen und nutzen.",                  # :contentReference[oaicite:18]{index=18}
                ],
                "Funktionen": [
                    "Ich kann proportionale und umgekehrt proportionale Zuordnungen erkennen und darstellen.",   # :contentReference[oaicite:19]{index=19}
                    "Ich kann lineare und nicht-lineare Zuordnungen unterscheiden und mit dem Dreisatz rechnen.",# :contentReference[oaicite:20]{index=20}
                    "Ich kann Prozent-, Promille- und Zins­aufgaben analysieren, lösen und grafisch präsentieren.",# :contentReference[oaicite:21]{index=21}
                ],
                "Geometrie": [
                    "Ich kann mit Kongruenz­sätzen Dreiecke konstruieren und kongruente Figuren erkennen.",      # :contentReference[oaicite:22]{index=22}
                    "Ich kann den Satz des Thales und den Satz des Pythagoras anwenden.",                        # :contentReference[oaicite:23]{index=23}
                    "Ich kann Flächen- und Volumen­formeln für Prismen, Zylinder, Kegel und Kugeln anwenden.",   # :contentReference[oaicite:24]{index=24}
                ],
                "Stochastik": [
                    "Ich kann Daten systematisch sammeln, tabellarisch erfassen und mit Kenngrößen auswerten.",  # :contentReference[oaicite:25]{index=25}
                    "Ich kann relative Häufigkeiten bestimmen und den Zusammenhang zur Wahrscheinlichkeit erklären.",  # :contentReference[oaicite:26]{index=26}
                    "Ich kann einstufige Zufallsexperimente planen, durchführen und Wahrscheinlichkeiten mit Laplace-Begriffen beschreiben.",  # :contentReference[oaicite:27]{index=27}
                ],
            },
        },
        "Englisch": {
            "5/6": {
                "Lese- / Hörverstehen": [
                    "Ich kann bekannte Wörter und einfache Sätze verstehen, die sich auf mich, meine Familie oder konkrete Dinge in meinem Alltag beziehen.",
                    "Ich kann Hauptinformationen von alltäglichen Gesprächen, Vorträgen und medialen Beiträgen erfassen.",
                    "Ich kann eine gewisse Anzahl an Wörtern und einfachen Sätzen verstehen, die Themen wie Wohnung, Schule, Speisen, Tiere, Freizeit oder Alltagsaktivitäten betreffen.",
                    "Ich kann Arbeitsanweisungen verstehen und umsetzen.",
                    "Ich kann einfache bzw. kurze Texte lesen und ihnen Detailinformationen zu Themen wie Wetter, Urlaub, Wochenende, Schule, Freizeit, Nachbarschaft oder Tieren entnehmen.",
                    "Ich kann erste englische Operatoren identifizieren und anwenden.",
                    "Ich kann kurze, einfache Briefe, E-Mails oder Blogs verstehen.",
                    "Ich kann ein Buch lesen, den Inhalt verstehen und Fragen zum Text beantworten.",
                ],
                "Schreiben": [
                    "Ich kann kurze Informationen, Mitteilungen, Gedanken und Texte schreiben.",
                    "Ich kann einen Brief in der einfachen Vergangenheit (Simple Past) schreiben.",
                    "Ich kann einfache Sätze schreiben.",
                    "Ich kann einen Steckbrief über mich verfassen.",
                ],
                "Sprechen": [
                    "Ich kann mich in vertrauten Routinesituationen verständigen.",
                    "Ich kann mich vorstellen und Informationen über mich vermitteln.",
                    "Ich kann mich vorstellen, einfache Fragen stellen und beantworten.",
                    "Ich kann einfache Fragen stellen und beantworten.",
                    "Ich kann vorbereitete Präsentationen zu vertrauten Themen vortragen.",
                    "Ich kann Tiere beschreiben.",
                    "Ich kann englische Texte mit guter Aussprache vorlesen.",
                    "Ich kann einen fünfminütigen Vortrag halten und verschiedene Bereiche meines Lebens beschreiben, wie zum Beispiel meine Schule, mein Zimmer, meine Freizeit, meinen Urlaub und meine Zukunft.",
                ],
                "Wortschatz und Sprachmittlung": [
                    "Ich kann mir Vokabeln merken und korrekt in Sätzen anwenden.",
                    "Ich kann neue Vokabeln richtig schreiben.",
                    "Ich kann Vokabeln korrekt übersetzen.",
                    "Ich kann sprachliche Äußerungen und kurze Texte sinngemäß übertragen.",
                ],
                "Grammatische Schwerpunkte": [
                    "Ich kenne die englische Satzstellung und kann korrekte Sätze bilden.",
                    "Ich kann Aussagesätze im Simple Past bilden.",
                    "Ich kenne Fragewörter und kann Fragesätze im Simple Past bilden.",
                    "Ich kann regelmäßige und unregelmäßige Verben unterscheiden und in Sätzen anwenden.",
                    'Ich kann Formen der Verben "be", "have got" und "can" bilden.',
                    "Ich kann Verben verkürzen (Contractions) anwenden.",
                    "Ich kann das Simple Present korrekt anwenden (inklusive -s nach he/she/it).",
                    "Ich kann Fragen und Verneinungen bilden.",
                ],
            },
            "7/8": {
                "Sprechen": [
                    "Ich kann mich auf Englisch zu Alltagsthemen mit persönlichem Bezug äußern.",
                    "Ich kann Dialoge führen, indem ich meine Meinung einfach ausdrücken, Fragen stellen sowie bei Missverständnissen nachfragen kann.",
                ],
                "Hör-/ Seh-/ Leseverständnis": [
                    "Ich habe Audiodateien und Videos zu Inhalten der britischen Landeskunde verfolgt und mein Hörverständnis durch dazugehörige Vokabelübungen und Verständnisfragen schrittweise entwickelt.",
                    "Ich habe vielfältige Texte und Aufgaben zur britischen Landeskunde gelesen.",
                    "Ich habe den Text »Away from Home« gelesen und Verständnisfragen dazu beantwortet.",
                ],
                "Schreiben": [
                    "Ich kann auf Englisch eine E-Mail verfassen und mich schriftlich zu Alltagsthemen wie Schule, Hobbys, Freizeit und Familie schriftlich äußern.",
                ],
                "Wortschatz und Grammatik": [
                    "Ich habe meinen Wortschatz erweitert und komplexere Ausdrücke gelernt.",
                    "Ich kann in meinen Äußerungen Sätze mit because, when und if bilden.",
                    "Ich habe die Strukturen Present Perfect und Relativsätze kennengelernt.",
                ],
            },
        },
        "Wahlpflichtbereich - Französisch": {
            "7/8": {
                "Hör-/ Seh-/ Leseverstehen": [
                    "Ich kann vertraute Wörter und einfache Sätze verstehen, die sich auf mich selbst, meine Familie oder konkrete Dinge in meiner Umgebung beziehen.",
                    "Ich kann kurze, einfache Texte lesen und ihnen Detailinformationen entnehmen.",
                ],
                "Sprechen": [
                    "Ich kenne die französischen Ausspracheregeln.",
                    "Ich kann mich auf einfache Art verständigen und ein kurzes Kontaktgespräch führen.",
                    "Ich kann einfache Fragen stellen und beantworten, sofern es sich um vertraute Dinge handelt.",
                ],
                "Schreiben": [
                    "Ich kann eine kurze, einfache Postkarte oder E-Mail schreiben und dabei Auskunft über meine Person geben.",
                    "Ich kann mir neue Vokabeln merken und orthographisch korrekt wiedergeben.",
                    "Ich kann mein Arbeitsheft selbstständig führen, wobei ich auf Vollständigkeit, Sauberkeit und auf zunehmend nachvollziehbare Korrekturtechnik achte.",
                ],
                "Grammatische Schwerpunkte": [
                    "Ich kann den bestimmten und unbestimmten Artikel korrekt verwenden.",
                    "Ich kann regelmäßige Verben der 1. Gruppe (-er) sowie die unregelmäßigen Verben être und avoir im Präsens und Imperativ konjugieren.",
                    "Ich kann einfache Aussagesätze und Fragesätze bilden.",
                    "Ich kann Kardinal- und Ordinalzahlen bis 60 korrekt verwenden.",
                ],
            }
        },
        "Wahlpflichtbereich - Spanisch": {
            "7/8": {
                "Hör-/ Seh-/ Leseverstehen": [
                    "Ich kann Äußerungen zu vertrauten Themen verstehen und wesentliche Aussagen sowie Detailinformationen entnehmen.",
                    "Ich kann Texte zu vertrauten Themen verstehen und dabei wesentliche Aussagen sowie Detailinformationen entnehmen.",
                    "Ich kann die Bedeutung vertrauter oder bildlich unterstützter Wörter und einfacher Sätze erschließen.",
                ],
                "Sprechen": [
                    "Ich kann in Gesprächen Informationen über mich, meine Umgebung, meine Familie und meine Freunde übermitteln.",
                    "Ich kann mein Viertel und Orte in meinem Viertel vorstellen.",
                    "Ich kann einen situationsadäquaten Wortschatz verwenden und sprachliche Strukturen funktional einsetzen.",
                ],
                "Schreiben": [
                    "Ich kann kurze Texte über mich, meine Umgebung, meine Familie und meine Freunde mit einem passenden Wortschatz verfassen.",
                    "Ich kann in vorgefertigten Texten sinnvolle Ergänzungen vornehmen.",
                ],
                "Wortschatz und Grammatik)": [
                    "Ich verfüge über Wortschatz zu: persönliche Daten, Familie, unmittelbare Umgebung, Zahlen bis 20, Haustiere, Orte in der Stadt, Ortsangaben.",
                    "Ich kann regelmäßige Verben auf -ar, -er, -ir im Präsens konjugieren sowie die unregelmäßigen Verben ser, estar, ir und tener verwenden.",
                    "Ich kann bestimmte und unbestimmte Artikel korrekt einsetzen, den Plural bilden und Adjektive angleichen.",
                ],
            }
        },
        "Wahlpflichtbereich - Darstellen und Gestalten": {
            "7/8": {
                "Darstellendes Spiel": [
                    "Ich kann Elemente der Körpersprache (Mimik, Gestik, Haltung, Bewegung) bewusst einsetzen und zwischen Alltag / Bühne unterscheiden.",
                    "Ich kann Atem- und Stimmbildungstechniken anwenden und meine Stimme auch nonverbal als Gestaltungsmittel nutzen.",
                    "Ich kann kurze lyrische oder epische Texte in dialogische bzw. szenische Formen umgestalten.",
                    "Ich kann Impulse in Impro-Übungen geben und annehmen, Impro-Regeln anwenden und einfache Szenen entwickeln.",
                    "Ich kann Bühnen- und Spielformen (Figuren-, Masken-, Schatten-, Tanz-, Musiktheater …) unterscheiden und erste Inszenierungs­ideen umsetzen.",
                ],  # :contentReference[oaicite:0]{index=0}
                "Musik": [
                    "Ich kann meine Stimme differenziert nutzen (solistisch & chorisch) und einfache Gesangsparts in Szenen einbauen.",
                    "Ich kann Rhythmen schlagen, improvisieren und rhythmische Begleitungen gestalten.",
                    "Ich kann Klänge / Rhythmen in Bewegung oder Tanz umsetzen und einfache Schrittfolgen ausführen.",
                    "Ich kann Musikstücke in ihrer Wirkung auf Personen / Situationen beschreiben und gezielt einsetzen.",
                ],  # :contentReference[oaicite:1]{index=1}
                "Kunst": [
                    "Ich kann Kostüm, Maske oder Puppen nutzen, um Rollen visuell zu charakterisieren.",
                    "Ich kann grundlegende Bühnen- und Raum­formen unterscheiden und einfache Bühnenbilder entwerfen.",
                    "Ich kann Licht als Mittel zur Raum- und Stimmungs­gestaltung erkennen und erproben.",
                    "Ich kann einfache Werbemittel (Plakat, Flyer) für eine Aufführung gestalten.",
                ],  # :contentReference[oaicite:2]{index=2}
            },
        },
        "Wahlpflichtbereich - Natur und Technik": {
            "7/8": {
                "Leben im privaten Haushalt": [
                    "Ich kann Grundsätze gesunder Ernährung nennen und die Angaben auf Lebensmittel- etiketten auswerten.",
                    "Ich kann Lebensmittel nach Inhaltsstoffen und Energiegehalt charakterisieren.",
                    "Ich kann meine eigenen Ernährungs­gewohnheiten beschreiben und unterschiedliche Esskulturen vergleichen.",
                    "Ich kann eine einfache Mahlzeit planen und zubereiten.",
                    "Ich kann Haushaltstechnik im Wandel der Zeit sowie Funktionalität von Kleidung erklären.",
                ],  # :contentReference[oaicite:0]{index=0}
                "Fortbewegung und Mobilität": [
                    "Ich kann Stoff- und Lichtbewegungen bei Pflanzen experimentell nachweisen.",
                    "Ich kann Bewegungs­prinzipien aus der Natur als Vorbild für technische Fortbewegung erläutern.",
                    "Ich kann die geschichtliche Entwicklung von Verkehrsmitteln und Verkehrsnetzen beschreiben.",
                    "Ich kann umwelt­bewusste Antriebe (Elektro, Hybrid, Brennstoff­zelle) charakterisieren.",
                    "Ich kann Funktionsmodelle zur Fortbewegung planen, bauen und deren Funktion erklären.",
                ],  # :contentReference[oaicite:1]{index=1}
                "Versorgung & Entsorgung – Elektroenergie": [
                    "Ich kann fossile, regenerative, alternative und Kern-Energieträger benennen und zuordnen.",
                    "Ich kann die Umwandlung von Primär- in Sekundär­energie und wesentliche Stufen der Strom­übertragung beschreiben.",
                    "Ich kann Aufbau und Wirkungsweise von Windkraftanlage, Wasserkraftanlage oder Solarzelle erklären.",
                    "Ich kann ein Modell einer Elektroenergie­versorgung planen und aufbauen.",
                ],  # :contentReference[oaicite:2]{index=2}
                "Versorgung & Entsorgung – Wasser": [
                    "Ich kann weltweite Wasser­vorkommen und Wasser­verbrauch darstellen und unterscheiden.",
                    "Ich kann den Weg des Wassers von der Quelle bis zum Verbraucher sowie die Stufen der Abwasser­reinigung erklären.",
                    "Ich kann Regenwasser­aufbereitung beschreiben und eigene Beiträge zum sparsamen Wasser­umgang formulieren.",
                ],  # :contentReference[oaicite:3]{index=3}
            },
        },
        "MNT - Projekt Lutherpark": {
            "5/6": {
                "Naturwissenschaftliches Denken und Arbeiten": [
                    "Ich kann Sachverhalte aus meinem Alltag den Bereichen Mensch, Natur und Technik zuordnen.",
                    "Ich kann den Weg naturwissenschaftlichen Arbeitens (Fragen – Vermuten – Beobachten/Experimentieren – Auswerten) an Beispielen erläutern.",
                    "Ich kann Messgeräte wie Thermometer, Waage oder Bandmaß sachgerecht benutzen.",
                ],
                "Samenpflanzen und Stoffkonzepte": [
                    "Ich kann Bau, Fortpflanzung und Entwicklung von Samenpflanzen beschreiben (Vielfalt – gleicher Grundaufbau).",
                    "Ich kann Keimungs- und Wachstumsbedingungen experimentell untersuchen.",
                    "Ich kann Stoffe an ihren Eigenschaften erkennen, Stoffgemische trennen und Umwandlungen (z. B. Verbrennung) beschreiben.",
                ],
                "Wirbeltiere und Bewegung": [
                    "Ich kann Bau, Ernährung, Atmung, Fortpflanzung und Fortbewegung verschiedener Wirbeltiere vergleichen.",
                    "Ich kann Kräfte, Auftrieb, Strömungen und einfache Bewegungen experimentell untersuchen und erklären.",
                    "Ich kann Verbrennung als Stoffumwandlung mit Energie­freisetzung beschreiben.",
                ],
                "Gesundheit, Wärme und Energie": [
                    "Ich kann Maßnahmen zur Gesunderhaltung (Ernährung, Haltung, Hygiene, Suchtprävention) begründen.",
                    "Ich kann das Hebelgesetz anwenden und Beispiele aus Alltag/Technik erläutern.",
                    "Ich kann Wärme, Wärmeübertragung und Wärmedämmung erklären und geeignete Materialien nennen.",
                ],
                "Lebensraum, Umwelt und Technik": [
                    "Ich kann einen Lebensraum untersuchen, typische Pflanzen/Tiere bestimmen und ihre Anpassungen erklären.",
                    "Ich kann einfache mikroskopische Präparate anfertigen und beschreiben.",
                    "Ich kann Eingriffe des Menschen in die Natur bewerten und Umweltschutz­maßnahmen begründen.",
                    "Ich kann den Weg ‚vom Rohstoff zum Endprodukt‘ an einem Beispiel nachvollziehen und technische Regelkreise erläutern.",
                ],
            },
        },
        "Technisches Werken": {
            "5/6": {
                "Werkstoff Holz": [
                    "Ich kann wichtige Eigenschaften von Holz (Härte, Stabilität, Quellen, Schwinden) experimentell untersuchen und begründen.",  # :contentReference[oaicite:0]{index=0}
                    "Ich kann Hartholz- und Weichholzarten vergleichen und geeignete Verwendungen ableiten.",  # :contentReference[oaicite:1]{index=1}
                    "Ich kann Maßnahmen zum Schutz des Werkstoffs Holz auswählen und begründen.",  # :contentReference[oaicite:2]{index=2}
                    "Ich kann einen Gebrauchsgegenstand planen (Skizze, Ablaufplan, Stückliste) und anhand dieser Unterlagen fertigen.",  # :contentReference[oaicite:3]{index=3}
                    "Ich kann Trenn-, Füge- und Beschichtungsverfahren (Sägen, Feilen, Bohren, Kleben, Schrauben, Streichen) fachgerecht anwenden.",  # :contentReference[oaicite:4]{index=4}
                    "Ich kann den hergestellten Gegenstand nach funktionalen, ökonomischen und ökologischen Kriterien bewerten.",  # :contentReference[oaicite:5]{index=5}
                ],
                "Weitere Werkstoffe (Metall, Kunststoff, Ton, Textil, Lebensmittel)": [
                    "Ich kann typische Eigenschaften der Werkstoffe Metall, Kunststoff, Ton, Textil und Lebensmittel experimentell ermitteln.",  # :contentReference[oaicite:6]{index=6}
                    "Ich kann geeignete Fertigungsverfahren (z. B. Biegen, Nieten, Nähen, Mischen, Backen) auswählen und durchführen.",  # :contentReference[oaicite:7]{index=7}
                    "Ich kann Werkzeuge und Maschinen sicher bedienen und deren Funktionsweise erklären.",  # :contentReference[oaicite:8]{index=8}
                    "Ich kann Planungsunterlagen erstellen und einen Gebrauchsgegenstand aus mindestens zwei unterschiedlichen Werkstoffen herstellen.",  # :contentReference[oaicite:9]{index=9}
                    "Ich kann Produkte hinsichtlich Funktion, Gestaltung, Materialeinsatz und Umweltverträglichkeit beurteilen.",  # :contentReference[oaicite:10]{index=10}
                ],
                "Technischer Modellbau": [
                    "Ich kann Realobjekte und Modelle anhand charakteristischer Merkmale unterscheiden.",  # :contentReference[oaicite:11]{index=11}
                    "Ich kann die Wirkung einfacher Getriebe und Antriebe sowie Grundschaltungen erläutern und experimentell nachweisen.",  # :contentReference[oaicite:12]{index=12}
                    "Ich kann Montage- und Schaltpläne lesen und daraus Modelle bzw. Schaltungen aufbauen.",  # :contentReference[oaicite:13]{index=13}
                    "Ich kann eigene Modell-Konstruktionen planen, fertigen, präsentieren und nach technischen sowie ökologischen Kriterien bewerten.",  # :contentReference[oaicite:14]{index=14}
                ],
            },
        },
        "Medienbildung und Informatik": {
            "5/6": {
                "Informatiksysteme kompetent nutzen": [
                    "Ich kann die Bestandteile eines Computers nennen und ihre Aufgaben beschreiben (Hardware / Software / Netzwerk).",  # :contentReference[oaicite:0]{index=0}
                    "Ich kann das EVAS-Prinzip erklären (Eingabe – Verarbeitung – Ausgabe – Speicherung).",  # :contentReference[oaicite:1]{index=1}
                    "Ich kann sichere Passwörter erstellen und die Folgen unsicherer Passwörter beurteilen.",  # :contentReference[oaicite:2]{index=2}
                ],
                "Algorithmen in Informatikprojekten": [
                    "Ich kann Abläufe analysieren und daraus einfache Algorithmen in einer grafischen Programmierumgebung (z. B. Scratch) umsetzen.",  # :contentReference[oaicite:3]{index=3}
                    "Ich kann Programmparameter verändern und beobachten, wie sich der Ablauf ändert.",  # :contentReference[oaicite:4]{index=4}
                    "Ich kann Wiederholungsstrukturen einsetzen, um wiederkehrende Sequenzen zu verkürzen.",  # :contentReference[oaicite:5]{index=5}
                ],
                "Bilder und Grafiken gestalten": [
                    "Ich kann erklären, wie eine Rastergrafik aus Pixeln aufgebaut ist und wie Auflösung und Dateigröße zusammenhängen.",  # :contentReference[oaicite:6]{index=6}
                    "Ich kann Bilder aufnehmen, importieren und mit geeigneten Werkzeugen bearbeiten (z. B. zuschneiden, retuschieren, filtern).",  # :contentReference[oaicite:7]{index=7}
                    "Ich kann Bildmanipulationen erkennen, bewerten und deren Auswirkungen kritisch reflektieren.",  # :contentReference[oaicite:8]{index=8}
                ],
                "Präsentationen unter Beachtung des Urheberrechts": [
                    "Ich kann gezielt Informationen recherchieren und ihre Zuverlässigkeit bewerten.",  # :contentReference[oaicite:9]{index=9}
                    "Ich kann Präsentationsfolien adressatengerecht gestalten (klare Struktur, passende Medien, Barrierefreiheit).",  # :contentReference[oaicite:10]{index=10}
                    "Ich kann Bilder und Texte rechtssicher nutzen und Quellen korrekt angeben.",  # :contentReference[oaicite:11]{index=11}
                ],
                "Texte strukturieren und gestalten": [
                    "Ich kann umfangreiche Texte mit Format­vorlagen strukturieren und gestalten.",  # :contentReference[oaicite:12]{index=12}
                    "Ich kann Objekt- und Absatzattribute anpassen (Schrift, Abstände, Aufzählungen).",  # :contentReference[oaicite:13]{index=13}
                    "Ich kann Zitate und Quellen normgerecht einfügen und Rechtschreib­prüfungen nutzen.",  # :contentReference[oaicite:14]{index=14}
                ],
                "In der vernetzten Welt kommunizieren": [
                    "Ich kann Suchmaschinen mit Filtern/Operatoren gezielt nutzen und die Qualität von Treffern einschätzen.",  # :contentReference[oaicite:15]{index=15}
                    "Ich kann sicher in Netzwerken kommunizieren (Passwortschutz, Netiquette, Datenschutz).",  # :contentReference[oaicite:16]{index=16}
                    "Ich kann Cybermobbing und Fakenews erkennen und Strategien zum Umgang damit entwickeln.",  # :contentReference[oaicite:17]{index=17}
                ],
                "Projektarbeit – Multimedia": [
                    "Ich kann Audio- oder Videodateien aufnehmen, schneiden und mit Effekten bearbeiten.",  # :contentReference[oaicite:18]{index=18}
                    "Ich kann Aufnahme­techniken (Sprechtechnik, Kameraführung) benennen und anwenden.",  # :contentReference[oaicite:19]{index=19}
                    "Ich kann mein Multimedia-Projekt planen, durchführen und präsentieren.",  # :contentReference[oaicite:20]{index=20}
                ],
                "Projektarbeit – Computerspiele": [
                    "Ich kann reale und virtuelle Identitäten unterscheiden und mein Spielverhalten reflektieren.",  # :contentReference[oaicite:21]{index=21}
                    "Ich kann zu einfachen Spielsituationen Varianten entwickeln und diskutieren.",  # :contentReference[oaicite:22]{index=22}
                ],
                "Projektarbeit – Informatik historisch": [
                    "Ich kann wichtige Stationen der Informatik­geschichte beschreiben (z. B. Entwicklung des Rechners, bedeutende Persönlichkeiten).",  # :contentReference[oaicite:23]{index=23}
                    "Ich kann historische Geräte/Quellen recherchieren und mein Wissen präsentieren.",  # :contentReference[oaicite:24]{index=24}
                ],
            },
        },
        "Geografie": {
            "5/6": {
                "Die Erde als Planet und Lebensraum": [
                    "Ich kann erläutern, was das Fach Geografie untersucht und warum Raumbezüge wichtig sind.",  # :contentReference[oaicite:0]{index=0}
                    "Ich kann Gestalt, Rotation und Revolution der Erde sowie die unterschiedliche Beleuchtung erklären.",  # :contentReference[oaicite:1]{index=1}
                    "Ich kann beschreiben, wie Menschen in verschiedenen Klimazonen leben.",  # :contentReference[oaicite:2]{index=2}
                ],
                "Leben mit Naturrisiken": [
                    "Ich kann Küstenformen und ihre Dynamik erklären und Schutzmaßnahmen ableiten.",  # :contentReference[oaicite:3]{index=3}
                    "Ich kann Vulkanausbrüche und Erdbeben als Gefährdungen erklären.",  # :contentReference[oaicite:4]{index=4}
                    "Ich kann Flussdynamik und Hochwassergefahren beschreiben und Schutzmaßnahmen nennen.",  # :contentReference[oaicite:5]{index=5}
                    "Ich kann Wetterextreme und Massenbewegungen analysieren und deren Folgen für Menschen erläutern.",  # :contentReference[oaicite:6]{index=6}
                ],
                "Wirtschaftliches Handeln – Ökonomie vs. Ökologie": [
                    "Ich kann regenerative und nicht regenerative Energieerzeugung vergleichen.",  # :contentReference[oaicite:7]{index=7}
                    "Ich kann ökologische mit konventioneller Land- und Forstwirtschaft vergleichen.",  # :contentReference[oaicite:8]{index=8}
                    "Ich kann sanften Tourismus und Massentourismus gegenüberstellen.",  # :contentReference[oaicite:9]{index=9}
                    "Ich kann unterschiedliche Verkehrskonzepte beschreiben.",  # :contentReference[oaicite:10]{index=10}
                ],
                "Stadt- und Landleben": [
                    "Ich kann die räumliche Organisation sowie Lebensweisen in Städten und ländlichen Regionen vergleichen.",  # :contentReference[oaicite:11]{index=11}
                    "Ich kann Merkmale von Metropolen nennen und Stadt-Umland-Beziehungen erklären.",  # :contentReference[oaicite:12]{index=12}
                    "Ich kann Siedlungen als Ergebnis ihrer Entwicklung beschreiben und Ideen für lebenswerte Räume diskutieren.",  # :contentReference[oaicite:13]{index=13}
                ],
            },
            "7/8": {
                "Die Erde als Naturraum": [
                    "Ich kann den inneren Aufbau der Erde und plattentektonische Prozesse beschreiben.",  # :contentReference[oaicite:14]{index=14}
                    "Ich kann klimabestimmende Faktoren erklären.",  # :contentReference[oaicite:15]{index=15}
                    "Ich kann Wechselwirkungen zwischen Klima und Vegetation in verschiedenen Zonen beschreiben.",  # :contentReference[oaicite:16]{index=16}
                ],
                "Tourismus und Freizeit": [
                    "Ich kann weltweite Reiseströme und Tourismusarten erläutern.",  # :contentReference[oaicite:17]{index=17}
                    "Ich kann Tourismuskonzepte auf Nachhaltigkeit prüfen und beurteilen.",  # :contentReference[oaicite:18]{index=18}
                    "Ich kann Beispiele touristischer Entwicklung vergleichen und die Kommerzialisierung von Lebenswelten diskutieren.",  # :contentReference[oaicite:19]{index=19}
                ],
                "Landwirtschaft und Ernährungssicherung": [
                    "Ich kann verschiedene Formen landwirtschaftlicher Nutzung beschreiben.",  # :contentReference[oaicite:20]{index=20}
                    "Ich kann Ursachen und Folgen nicht angepasster Nutzung beurteilen und alternative Konzepte erklären.",  # :contentReference[oaicite:21]{index=21}
                    "Ich kann die Rolle globaler Nahrungsmittelkonzerne und Konsumenten diskutieren.",  # :contentReference[oaicite:22]{index=22}
                ],
                "Energetische Ressourcen": [
                    "Ich kann Entstehung, Förderung und Transport von Kohle und Erdöl erklären.",  # :contentReference[oaicite:23]{index=23}
                    "Ich kann Umweltfolgen fossiler Energiegewinnung diskutieren und regenerative vs. nicht regenerative Energieträger bewerten.",  # :contentReference[oaicite:24]{index=24}
                    "Ich kann soziale und wirtschaftliche Veränderungen durch Erdölförderung in verschiedenen Regionen vergleichen.",  # :contentReference[oaicite:25]{index=25}
                ],
            },
        },
        "Chemie": {
            "7/8": {
                "Chemie – eine Naturwissenschaft": [
                    "Ich kann die Chemie als Naturwissenschaft kennzeichnen und ihre Bedeutung für Alltag, Technik und Umwelt erläutern.",  # :contentReference[oaicite:0]{index=0}
                    "Ich kann Stoffe an Eigenschaften erkennen, Gefahrenpiktogramme deuten und Sicherheitsvorschriften einhalten.",  # :contentReference[oaicite:1]{index=1}
                    "Ich kann chemische Reaktionen von physikalischen Vorgängen über Stoff- und Energieumwandlung unterscheiden.",  # :contentReference[oaicite:2]{index=2}
                    "Ich kann den energetischen Verlauf von Reaktionen als exotherm oder endotherm beschreiben und den Einfluss eines Katalysators erklären.",  # :contentReference[oaicite:3]{index=3}
                    "Ich kann einfache Versuchsprotokolle anfertigen und Experimente fachgerecht durchführen.",  # :contentReference[oaicite:4]{index=4}
                ],
                "Sauerstoff und Oxidation": [
                    "Ich kann den Anteil von Sauerstoff im Stoffgemisch Luft angeben.",  # :contentReference[oaicite:0]{index=0}
                    "Ich kann die Verbrennung als chemische Reaktion mit Sauerstoff (Oxidation) kennzeichnen und das Reaktionsprodukt als Oxid bezeichnen.",  # :contentReference[oaicite:1]{index=1}
                    "Ich kann Reaktionsgleichungen (Wort- und Formelgleichungen) für Oxidationsreaktionen formulieren.",  # :contentReference[oaicite:2]{index=2}
                    "Ich kann die Bedingungen für das Entstehen eines Feuers nennen sowie Maßnahmen des Brandschutzes und der Brandbekämpfung ableiten",  # :contentReference[oaicite:3]{index=3}
                ],
                "Atombau – Periodensystem": [
                    "Ich kann Atome mit Kugel-, Kern-Hülle- und Schalenmodell beschreiben und Bauteilchen nennen.",  # :contentReference[oaicite:5]{index=5}
                    "Ich kann Ordnungsprinzipien des PSE erklären und Valenzelektronen angeben.",  # :contentReference[oaicite:6]{index=6}
                    "Ich kann Lewis-Formeln für Hauptgruppenelemente zeichnen und Ion, Molekül sowie Oktettregel erklären.",  # :contentReference[oaicite:7]{index=7}
                    "Ich kann Stoffmenge, molare Masse und Masse berechnen.",  # :contentReference[oaicite:8]{index=8}
                ],
                "Molekülsubstanzen (O2, H2, H2O)": [
                    "Ich kann Bau, Eigenschaften und Verwendung von Sauerstoff, Wasserstoff und Wasser erläutern.",  # :contentReference[oaicite:9]{index=9}
                    "Ich kann Oxidation als Verbrennung beschreiben, Wort- und Formelgleichungen aufstellen und die Glimmspan- bzw. Knallgasprobe erklären.",  # :contentReference[oaicite:10]{index=10}
                    "Ich kann das Wassermolekül als Dipol deuten und daraus besondere Eigenschaften ableiten.",  # :contentReference[oaicite:11]{index=11}
                ],
                "Metalle und Metalloxide": [
                    "Ich kann Aufbau, Eigenschaften und Verwendung von Metallen und Legierungen erklären und Metallbindung beschreiben.",  # :contentReference[oaicite:12]{index=12}
                    "Ich kann Metalloxide als Ionenverbindungen deuten, Oxidation / Reduktion formulieren und das Hochofen-Verfahren skizzieren.",  # :contentReference[oaicite:13]{index=13}
                    "Ich kann Korrosion erklären und Schutzmaßnahmen begründen.",  # :contentReference[oaicite:14]{index=14}
                ],
                "Säuren, Basen, Neutralisation (Salze)": [
                    "Ich kann saure und basische Lösungen anhand von Nachweisen, pH-Wert und elektrischer Leitfähigkeit charakterisieren.",  # :contentReference[oaicite:15]{index=15}
                    "Ich kann Entstehung starker Säuren / Basen durch Oxide beschreiben und Dissoziationsgleichungen aufstellen.",  # :contentReference[oaicite:16]{index=16}
                    "Ich kann Neutralisations- und Fällungsreaktionen erklären, Wort-/Ionengleichungen formulieren und Anwendungsbeispiele nennen.",  # :contentReference[oaicite:17]{index=17}
                    "Ich kann Formeln von Salzen aus Ionenladungen erstellen und Eigenschaften ableiten.",  # :contentReference[oaicite:18]{index=18}
                ],
                "Systematisierung": [
                    "Ich kann Teilchen-, Bindungs- und Stoffarten miteinander vergleichen (Atom, Molekül, Ion / EP-, Metall-, Ionenbindung / Metalle, Molekül-, Ionen­substanzen).",  # :contentReference[oaicite:19]{index=19}
                    "Ich kann Merkmale chemischer Reaktionen (Stoff-/Energie­umwandlung, Bindungsumbau) erläutern.",  # :contentReference[oaicite:20]{index=20}
                ],
            },
        },
        "Physik": {
            "7/8": {
                "Kraft, Druck und mechanische Energie": [
                    "Ich kann Masse, Volumen und Dichte messen, grafisch darstellen und die Dichte eines Körpers experimentell bestimmen.",
                    "Ich kann Reibungs- und Gewichtskraft messen, Kraftarten unterscheiden und Kräfte vektoriell darstellen.",
                    "Ich kann Druck berechnen und Druck in Flüssigkeiten/Gasen mithilfe des Teilchenmodells erklären.",
                    "Ich kann mechanische Arbeit, Leistung sowie potenzielle und kinetische Energie berechnen und den Energie­erhaltungssatz anwenden.",
                ],  # :contentReference[oaicite:0]{index=0}

                "Geladene Körper, Stromkreise und elektrische Größen": [
                    "Ich kann Ladungsarten durch Kraftwirkungen charakterisieren und das elektrische Feld beschreiben.",
                    "Ich kann Stromkreise mit Schaltzeichen skizzieren, aufbauen und Reihen- bzw. Parallelschaltungen unterscheiden.",
                    "Ich kann Stromstärke und Spannung messen und den elektrischen Widerstand berechnen.",
                    "Ich kann Leitungsvorgänge in Metallen, Gasen und Halbleitern an Beispielen erklären.",
                ],  # :contentReference[oaicite:1]{index=1}

                "Temperatur, Wärme und Zustandsänderungen": [
                    "Ich kann Temperatur messen, Temperaturskalen vergleichen und den absoluten Nullpunkt erklären.",
                    "Ich kann Wärme als Energieform beschreiben, die spezifische Wärmekapazität nutzen und die Wärmegleichung anwenden.",
                    "Ich kann Aggregatzustands­änderungen mit dem Teilchenmodell erklären und Umwandlungs­wärmen experimentell nachweisen.",
                ],  # :contentReference[oaicite:2]{index=2}

                "Lichtausbreitung und Bildentstehung": [
                    "Ich kann Lichtquellen, beleuchtete Körper und geradlinige Lichtausbreitung beschreiben sowie Schattenbildung darstellen.",
                    "Ich kann Reflexion und Brechung experimentell untersuchen, Reflexions- und Brechungsgesetz anwenden.",
                    "Ich kann Sammellinsen charakterisieren, Strahlengänge zeichnen und Bildentstehung für optische Geräte erklären.",
                ],  # :contentReference[oaicite:3]{index=3}
            },
        },
        "Biologie": {
            "7/8": {
                "Wirbellose in ihren Lebensräumen": [
                    "Ich kann Wirbellose anhand ihres Stützsystems eindeutig von Wirbeltieren abgrenzen.",
                    "Ich kann äußere Merkmale von Weichtieren, Ringelwürmern und Gliederfüßern beschreiben und Vertreter diesen Tiergruppen zuordnen.",
                    "Ich kann die Rolle von Wirbellosen in Nahrungsketten sowie als Bestäuber oder Krankheitsüberträger erläutern.",
                    "Ich kann Eingriffe des Menschen in Lebensräume von Wirbellosen bewerten und geeignete Schutz-­maßnahmen begründen.",
                    "Ich kann Bau, Atmung, Fortbewegung und Entwicklung der Insekten (z. B. Metamorphose, Insektenstaat) erklären.",
                ],  # :contentReference[oaicite:0]{index=0}

                "Zellen als Lebensbausteine": [
                    "Ich kann die grundlegenden Merkmale des Lebens nennen.",
                    "Ich kann Aufbau und Funktion pflanzlicher und tierischer Zellen beschreiben und einander gegenüberstellen.",
                    "Ich kann erläutern, wie Zellbau und Ernährungsweise (autotroph / heterotroph) zusammenhängen.",
                    "Ich kann Bakterien von Eukaryoten abgrenzen und ihre Bedeutung als Zersetzer, Produzenten oder Krankheitserreger erklären.",
                    "Ich kann anhand der Grünalgen den Übergang vom Einzeller zum Vielzeller darstellen.",
                ],  # :contentReference[oaicite:1]{index=1}

                "Biologie des Menschen": [
                    "Ich kann die hormonell gesteuerten Veränderungen der Pubertät – einschließlich Menstruationszyklus – beschreiben.",
                    "Ich kann Sexualität, unterschiedliche Geschlechtsidentitäten sowie Verhütungs- und Präventions­möglichkeiten erklären.",
                    "Ich kann Aufbau und Arbeitsweise des Nervensystems inklusive Reiz-Reaktions-Kette darlegen.",
                    "Ich kann Verdauungs-, Atmungs-, Blut-, Kreislauf-, Ausscheidungs- und Abwehrsystem in Bau und Funktion erläutern und ihr Zusammenwirken erklären.",
                    "Ich kann Maßnahmen zu Gesunderhaltung (Ernährung, Bewegung, Sucht­prävention, Impfungen) begründen.",
                ],  # :contentReference[oaicite:2]{index=2}
            },
        },
        "Geschichte": {
            "5/6": {
                "Erste Begegnung mit dem Unterrichtsfach Geschichte": [
                    "Ich kann Lebens- und Familiengeschichten als Teil der Geschichte erkennen.",
                    "Ich kann Zeugnisse der Vergangenheit von gegenwärtigen Objekten unterscheiden.",
                    "Ich kann einfache Zeitbegriffe (Jahr, Jahrhundert) anwenden und die Funktion von Zeitleisten erklären.",
                ],  # :contentReference[oaicite:0]{index=0}
                "Kind sein – heute und in der Vergangenheit": [
                    "Ich kann vergleichen, wie Kinder in verschiedenen Zeiten lebten, lernten und arbeiteten.",
                    "Ich kann Konstanten und Veränderungen des Alltagslebens benennen (Wohnen, Kleidung, Freizeit).",
                ],  # :contentReference[oaicite:1]{index=1}
                "Lebensbedingungen und Lebensweisen – Dauer und Wandel": [
                    "Ich kann erklären, wie Umwelt und Technik den Alltag von Menschen in Vor- und Frühgeschichte, Hochkulturen und Antike prägten.",
                    "Ich kann Sesshaftwerdung und Staatenbildung als historische Zäsuren beschreiben.",
                ],  # :contentReference[oaicite:2]{index=2}
                "Aufstieg und Fall einer Großmacht – Das Römische Reich": [
                    "Ich kann die Ausbreitung und Verwaltung des Römischen Reiches skizzieren.",
                    "Ich kann Beispiele römischer Spuren in Europa nennen (Sprache, Recht, Architektur).",
                    "Ich kann Ursachen des Zerfalls des Weströmischen Reiches erklären.",
                ],  # :contentReference[oaicite:3]{index=3}
                "Welt- und Menschenbilder": [
                    "Ich kann mythische und religiöse Vorstellungen früher Kulturen beschreiben.",
                    "Ich kann erklären, wie Kulturbegegnungen zwischen Christen, Juden und Muslimen verliefen.",
                ],  # :contentReference[oaicite:4]{index=4}
            },
            "7/8": {
                "Europa im Mittelalter": [
                    "Ich kann mittelalterliche Lebenswelten (Kloster, Burg, Stadt, Dorf) vergleichen.",
                    "Ich kann Machtstrukturen und Konflikte zwischen weltlicher und geistlicher Herrschaft erklären.",
                    "Ich kann Begegnungen und Konflikte zwischen Christen, Juden und Muslimen beschreiben.",
                ],  # :contentReference[oaicite:5]{index=5}
                "Welt- und Menschenbilder – Eine „neue“ Zeit bricht an": [
                    "Ich kann zentrale Ideen des Humanismus und der Renaissance erläutern.",
                    "Ich kann Auswirkungen der Entdeckungsfahrten auf Europa und die ‚Neue Welt‘ erklären.",
                    "Ich kann Ursachen und Folgen der Reformation zusammenfassen.",
                ],  # :contentReference[oaicite:6]{index=6}
                "Formen der Herrschaft – Absolutismus": [
                    "Ich kann Merkmale des französischen Absolutismus beschreiben.",
                    "Ich kann aufgeklärten Absolutismus an einem Beispiel erläutern.",
                ],  # :contentReference[oaicite:7]{index=7}
                "Französische Revolution – Ideen und Auswirkungen": [
                    "Ich kann die Ziele der Aufklärung und ihre Umsetzung in der Französischen Revolution erklären.",
                    "Ich kann politische Veränderungen durch Napoleon und den Wiener Kongress beschreiben.",
                ],  # :contentReference[oaicite:8]{index=8}
                "Nation und Nationalstaat – Deutschland im 19. Jh.": [
                    "Ich kann liberale und nationale Bewegungen sowie den Reichseinigungs­prozess darstellen.",
                    "Ich kann Politik und Gesellschaft im Deutschen Kaiserreich charakterisieren.",
                ],  # :contentReference[oaicite:9]{index=9}
                "Wirtschaft und Gesellschaft – Dauer und Wandel": [
                    "Ich kann Wirtschaftsformen vom Mittelalter bis zur Industrialisierung vergleichen.",
                    "Ich kann soziale Folgen der Industrialisierung für Arbeit, Wohnen, Familie und Umwelt erklären.",
                ],  # :contentReference[oaicite:10]{index=10}
                "Konflikte und Konfliktlösungen – Imperialismus und Erster Weltkrieg": [
                    "Ich kann Motive und Methoden des Imperialismus beschreiben.",
                    "Ich kann Ursachen, Verlauf und Folgen des Ersten Weltkriegs erläutern.",
                    "Ich kann die Friedensordnung von Versailles beurteilen und ihre Bedeutung für Europa erklären.",
                ],  # :contentReference[oaicite:11]{index=11}
            },
        },
        "Evangelische Religionslehre": {
            "5/6": {
                "Die Frage nach gelingendem menschlichen Leben": [
                    "Ich kann erklären, dass jeder Mensch im christlichen Glauben als einmaliges Geschöpf Gottes gilt und daraus Menschenwürde erwächst.",
                    "Ich kann aus den Zehn Geboten Regeln für ein gelingendes Miteinander ableiten.",
                    "Ich kann Beispiele biblischer Gottes­zuwendung nennen und diakonisches Handeln als menschliche Antwort darauf einordnen.",
                ],  # :contentReference[oaicite:0]{index=0}
                "Die Frage nach der Vielfalt der Religionen": [
                    "Ich kann Grundzüge jüdischen Glaubens (Gottesbild, Heilige Orte, Schrift) beschreiben.",
                    "Ich kann wichtige Stationen der jüdischen Geschichte erläutern und Spuren jüdischen Lebens in Deutschland erkennen.",
                    "Ich kann Feste, Rituale und Symbole im Judentum mit christlichen vergleichen.",
                ],  # :contentReference[oaicite:1]{index=1}
                "Die Frage nach Gott": [
                    "Ich kann eigene Gottesvorstellungen formulieren und mit alttestamentlichen sowie neutestamentlichen Gottesbildern vergleichen.",
                    "Ich kann Entstehung, Aufbau und Verbreitung der Bibel erläutern und Bibelstellen selbständig auffinden.",
                    "Ich kann aus den Schöpfungstexten die Verantwortung des Menschen für Natur und Umwelt ableiten.",
                ],  # :contentReference[oaicite:2]{index=2}
                "Die Frage nach Jesus Christus": [
                    "Ich kann das Leben Jesu in Grundzügen nacherzählen und Gleichnisse als Botschaften für ein gelingendes Miteinander deuten.",
                    "Ich kann zeigen, wie Jesu Wirken in seine jüdische Umwelt eingebettet war.",
                    "Ich kann Gleichnisse methodisch erschließen und Kernaussagen formulieren.",
                ],  # :contentReference[oaicite:3]{index=3}
                "Die Frage nach der Kirche in Geschichte und Gegenwart": [
                    "Ich kann die Entstehung des frühen Christentums bis zur Konstantinischen Wende beschreiben.",
                    "Ich kann kirchliche Feiertage erklären und in den Jahresfestkreis einordnen.",
                    "Ich kann Ausdrucksformen des Glaubens (Gebet, Gottesdienst) deuten und selbst gestalten.",
                ],  # :contentReference[oaicite:4]{index=4}
            },
            "7/8": {
                "Die Frage nach gelingendem menschlichen Leben": [
                    "Ich kann biblische Geschichten als Beispiele göttlicher Zuwendung deuten und auf heutige Konflikte übertragen.",
                    "Ich kann Bedeutung und Grenzen von Familie, Freundschaft, Liebe und Medien kritisch reflektieren.",
                    "Ich kann Konfliktpotenziale erkennen und Lösungswege aus christlicher Perspektive entwickeln.",
                    "Ich kenne die Bedeutung der christlichen Feiertage.",
                ],  # :contentReference[oaicite:5]{index=5}
                "Die Frage nach der Vielfalt der Religionen": [
                    "Ich kann Entstehung und Grundzüge des Islam erläutern und Gemeinsamkeiten mit Christentum und Judentum benennen.",
                    "Ich kann muslimische Glaubenspraxis (Feste, Symbole, Heilige Schrift) beschreiben.",
                    "Ich kann Möglichkeiten des Zusammenlebens mit Muslimen in Deutschland reflektieren und vorurteilsbewusst diskutieren.",
                ],  # :contentReference[oaicite:6]{index=6}
                "Die Frage nach Gott": [
                    "Ich kann eigene Erfahrungen von Gerechtigkeit/​Ungerechtigkeit mit prophetischen Botschaften (Amos) verknüpfen.",
                    "Ich kann biblische Metaphern zur Gerechtigkeit Gottes deuten und kreativ umsetzen.",
                    "Ich kann das evangelische Verständnis der Rechtfertigung durch Gott erklären.",
                ],  # :contentReference[oaicite:7]{index=7}
                "Die Frage nach Jesus Christus": [
                    "Ich kann Gleichnisse und Wunder als Reich-Gottes-Botschaften erschließen.",
                    "Ich kann ihre Bedeutung für Menschen zur Zeit Jesu und für heutiges Handeln erläutern.",
                    "Ich kann Aufbau und Aussageabsicht von Wundergeschichten analysieren.",
                ],  # :contentReference[oaicite:8]{index=8}
                "Die Frage nach der Kirche in Geschichte und Gegenwart": [
                    "Ich kann mittelalterliche Frömmigkeitsformen erklären und die reformatorische ‚Entdeckung‘ Luthers beschreiben.",
                    "Ich kann Gemeinsamkeiten und Unterschiede der Konfessionen darstellen und den ökumenischen Auftrag erläutern.",
                    "Ich kann kirchengeschichtliche Ereignisse chronologisch einordnen und an Lernorten der Reformation erkunden.",
                ],  # :contentReference[oaicite:9]{index=9}
            },
        },
        "Sport": {
            "5-7": {
                "Gesundheit und Fitness": [
                    "Ich kann meinen Puls vor / nach Belastung messen und Veränderungen erklären.",
                    "Ich kann Aufwärm- und Dehnübungen selbst anleiten und Verletzungsrisiken benennen.",
                    "Ich kann 12 Minuten ohne Pause in einem für mich passenden Tempo laufen.",
                    "Ich kann Übungen aus dem Bereich Koordination und Kondition bewältigen.",
                ],
                "Sportspiele": [
                    "Ich kann in vereinfachten Zielschussspielen (z. B. 4-gegen-4 Fußball) Ball annehmen, führen und kontrolliert abspielen.",
                    "Ich kann grundlegende Regeln und Fair-Play-Regeln wiedergeben und einhalten.",
                    "Ich kann einfache Spielzüge beobachten und den Mitspielern konstruktiv Rückmeldung geben.",
                    "Ich kann grundlegende Spielfertigkeiten ausführen und grundlegende taktische Situationen lösen.",
                    "Ich kann den Basketball annehmen, führen, kontrollieren und abgeben.",
                    "Ich kann ein Zielwurfspiel unter vereinfachten Bedingungen spielen (4 mit/gegen 4).",
                    "Ich kann Bewegungsabläufe beschreiben.",
                    "Ich kann einfache Spielregeln wiedergeben.",
                    "Ich kann einfache taktische Handlungen beschreiben.",
                    "Ich kann den Volleyball annehmen, führen, kontrollieren und abgeben.",
                    "Ich kann den Ball gezielt zu meinem Partner spielen.",
                    "Ich kann ein Zielschuss unter vereinfachten Bedingungen spielen (4 mit/gegen 4).",
                    "Ich kann ein Rückschlagspiel unter vereinfachten Bedingungen 1 gegen 1 spielen.",
                    "Ich kann grundlegende koordinative Anforderungen erfüllen.",
                    "Ich kann einfache Komplexübungen und Spielformen präzise und sicher bewältigen.",
                    "Ich kann Bewegungsabläufe von erlernten Spielfertigkeiten beschreiben.",
                ],
                "Gerätturnen": [
                    "Ich kann Übungen aus mindestens drei Elementen an zwei Geräten präsentieren.",
                    "Ich kann Grundtätigkeiten (z. B. Stützen, Springen, Rollen, Schwingen, Hängen, Balancieren und Klettern) an verschiedenen Geräten ausführen.",
                    "Ich kann zwei Stützsprünge über den Kasten (Hocke, Grätsche) sicher ausführen.",
                    "Ich kann beim Helfen / Sichern die wichtigsten Griff- und Stütztechniken anwenden.",
                    "Ich kann verschiedene Turnübungen sicher und konzentriert ausführen.",
                    "Ich kann meinen Körper gezielt anspannen und kontrollieren.",
                    "Ich kann auf Geräten balancieren und mein Gleichgewicht halten.",
                    "Ich kann Bewegungsabläufe koordinieren und zunehmend flüssig ausführen.",
                    "Ich kann Sicherheitsregeln beim Turnen beachten.",
                    "Ich kann mit anderen zusammenarbeiten und Hilfestellungen annehmen.",
                    "Ich kann neue Bewegungsaufgaben mutig ausprobieren.",
                    "Ich kann meine eigenen Leistungen einschätzen und verbessern.",
                    "Ich kann verschiedene Turngeräte sachgerecht nutzen.",
                    "Ich kann eine kurze Kür mit mehreren Übungen planen, absolvieren und präsentieren.",
                ],
                "Leichtathletik": [
                    "Ich kann 50 m aus dem Tiefstart sprinten und den Startablauf beschreiben.",
                    "Ich kann aus der Absprungzone weit springen und meine Weite messen.",
                    "Ich kann Schlagball aus dem Stand zielgenau werfen und meine Technik verbessern.",
                    "Ich kann eine vereinfachte Sprungtechnik nach einem rhythmischen Anlauf beim Hochsprung ausführen.",
                    "Ich kann in Spiel- und Wettbewerbsformen schnell und ausdauernd laufen.",
                    "Ich kann schnell auf ein Startsignal reagieren und eine vorgegebene Strecke in maximaler Schnelligkeit absolvieren.",
                    "Ich kann nach vorherigem Anlauf aus einer Absprungzone weit und hoch springen.",
                ],
                "Schwimmen": [
                    "Ich kann 15 Minuten ausdauernd Brust schwimmen.",
                    "Ich kann bis zu 10 m weit tauchen und einen Gegenstand heraufholen.",
                    "Ich kann Baderegeln nennen und mein Verhalten im Wasser danach ausrichten.",
                ],
                "Rangeln und Raufen": [
                    "Ich kann die vereinbarten Regeln und Rituale beim Rangeln und Raufen einhalten.",
                    "Ich kann respektvoll und fair mit meinem Partner bzw. meiner Partnerin umgehen.",
                    "Ich kann meine Kraft kontrolliert und angemessen einsetzen.",
                    "Ich kann versuchen, das Gleichgewicht meines Gegenübers durch geeignete Bewegungen zu brechen.",
                    "Ich kann mein eigenes Gleichgewicht halten und auf Zug- und Druckbewegungen reagieren.",
                    "Ich kann einfache Strategien anwenden, um meinen Partner bzw. meine Partnerin kontrolliert in die Rückenlage zu bringen.",
                    "Ich kann mich sicher und koordiniert in Bodenkampfsituationen bewegen.",
                    "Ich kann rollen, drehen, ausweichen und mich am Boden geschickt fortbewegen.",
                    "Ich kann günstige Bewegungsmöglichkeiten erkennen und für mich nutzen.",
                    "Ich kann fair gewinnen und verlieren.",
                    "Ich kann Rücksicht auf andere nehmen und Verantwortung für mein Handeln übernehmen.",
                    "Ich kann mein Verhalten reflektieren und die Einhaltung von Regeln einschätzen.",
                ],
            },
        },
        "Werkstätten": {
            "5/6": {
                "Technisches Werken": [
                    "Werkstatt",
                ], # :contentReference[oaicite:1]{index=1}
                "Musik": [
                    "Werkstatt",
                ], # :contentReference[oaicite:2]{index=2}
                "Kunst": [
                    "Werkstatt",
                ], # :contentReference[oaicite:3]{index=3}
                "Sport": [
                    "Werkstatt",
                ], # :contentReference[oaicite:4]{index=4}
            },
        },
        "Mitarbeit und Verhalten": {
            "5/6": {
                "Mitarbeit": [
                    "Mitarbeit",
                ], # :contentReference[oaicite:1]{index=1}
                "Verhalten": [
                    "Verhalten",
                ], # :contentReference[oaicite:2]{index=2}
            },
            "7/8": {
                "Mitarbeit": [
                    "Mitarbeit",
                ], # :contentReference[oaicite:3]{index=3}
                "Verhalten": [
                    "Verhalten",
                ], # :contentReference[oaicite:4]{index=4}
            },
        },
    }

# ---------------------------------------------------------------------------
#  Halbjahreszeugnis: eigener, kurzer Katalog. Jede Zeile des Zeugnisses ist
#  ein Thema mit Note; alle gelten immer als ausgewählt. Die Themen liegen im
#  Block HJ_BLOCK und sind nur in *_hj-Datenbanken sichtbar.
# ---------------------------------------------------------------------------
HJ_BLOCK = "Halbjahr"

# Fächer, die es nur im Halbjahreszeugnis gibt
HJ_ONLY_SUBJECTS = {"Französisch Schnupperkurs", "Kunst", "Musik"}


def hj_subjects(grade_level: str) -> List[str]:
    """The HJ-only subjects taught in this year group ("5", "6", "7")."""
    return ["Kunst", "Musik"] + (["Französisch Schnupperkurs"] if grade_level == "6" else [])

HJ_TOPICS: Dict[str, List[str]] = {
    "Deutsch": [
        "Texte lesen und verstehen",
        "Texte schreiben",
        "Rechtschreib- und Grammatikregeln beherrschen",
    ],
    "Mathematik": [
        "mathematisch argumentieren",
        "Probleme mathematisch lösen",
        "mathematische Darstellungen verwenden",
        "mit mathematischen Symbolen und Elementen umgehen",
    ],
    "Englisch": [
        "sich mündlich äußern",
        "kurze Texte verstehen",
        "Wörter, Wortgruppen und kurze Texte schreiben",
    ],
    "Wahlpflichtbereich - Französisch": ["Französisch"],
    "Wahlpflichtbereich - Spanisch": ["Spanisch"],
    "Wahlpflichtbereich - Darstellen und Gestalten": ["Darstellen und Gestalten"],
    "Wahlpflichtbereich - Natur und Technik": ["Natur und Technik"],
    "Französisch Schnupperkurs": ["Französisch Schnupperkurs"],
    "MNT - Projekt Lutherpark": ["Mensch-Natur-Technik"],
    "Technisches Werken": ["Technisches Werken"],
    "Medienbildung und Informatik": ["Medienbildung und Informatik"],
    "Chemie": ["Chemie"],
    "Physik": ["Physik"],
    "Biologie": ["Biologie"],
    "Geografie": ["Geographie"],
    "Geschichte": ["Geschichte"],
    "Evangelische Religionslehre": ["Religion"],
    "Kunst": ["Kunst"],
    "Musik": ["Musik"],
    "Sport": ["Sport"],
    "Werkstätten": ["Technisches Werken", "Sport"],
    "Mitarbeit und Verhalten": [
        "respektvoller Umgang mit Anderen",
        "regelkonformes Verhalten",
        "Reflexionsfähigkeit",
        "Mitarbeit",
        "Arbeitsruhe",
        "selbstständiges Arbeiten/ Arbeitsorganisation",
    ],
}

# In diesen Fächern dürfen Lehrkräfte pro Klasse Zeilen umformulieren und
# ergänzen. Der eigene Text ist eine CustomCompetence an der Zeile; eine
# Zusatzzeile erscheint erst, wenn die Klasse ihr einen Text gegeben hat.
# Zwei je Fach: mit dreien passt das Zeugnis nicht mehr auf vier Seiten.
HJ_EDITABLE = ("Deutsch", "Mathematik", "Englisch")
HJ_SPARE_ROWS = ("Zusatzzeile 1", "Zusatzzeile 2")

for _subject in HJ_EDITABLE:
    HJ_TOPICS[_subject] = HJ_TOPICS[_subject] + list(HJ_SPARE_ROWS)

for _subject, _topics in HJ_TOPICS.items():
    COMPETENCES.setdefault(_subject, {})[HJ_BLOCK] = {t: [t] for t in _topics}
