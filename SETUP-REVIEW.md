# Prüfwerkzeug unter Windows einrichten

Diese Anleitung richtet den Arbeitsplatz zum Korrigieren und Freigeben ein und hilft bei Fehlern. Was die Knöpfe und Status bedeuten, steht in der [README](README.md#correct-and-approve) und kürzer unten. Ein API-Schlüssel und Bilddaten sind nicht nötig, denn die Faksimiles kommen über das Internet von [GAMS](https://gams.uni-graz.at/).

## Einmalig einrichten

1. [Git](https://git-scm.com/download/win) mit den Standardeinstellungen installieren.
2. [Python](https://www.python.org/downloads/) 3.11 oder 3.12 installieren und im Installer „Add python.exe to PATH“ ankreuzen.
3. Ein neues PowerShell-Fenster öffnen und den eigenen Namen setzen. Er steht in jedem Commit und wird als Prüfname vorgeschlagen.

   ```powershell
   git config --global user.name "Vorname Nachname"
   git config --global user.email "mail@example.at"
   ```

4. Einen Ordner außerhalb von OneDrive anlegen und das Repository holen.

   ```powershell
   mkdir $HOME\Repos
   cd $HOME\Repos
   git clone https://github.com/chpollin/szd-htr-ocr-pipeline.git
   cd szd-htr-ocr-pipeline
   ```

5. Die Umgebung anlegen und die Pakete installieren.

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

Die Befehle rufen Python immer über `.\.venv\Scripts\python.exe` auf. So ist keine Aktivierung der Umgebung nötig, und die Pakete landen am richtigen Ort.

## Schreibrechte klären

Korrigieren geht ohne Schreibrechte. Zum Hochladen gibt es zwei Wege.

- Die Projektleitung trägt das eigene GitHub-Konto unter Settings, Collaborators mit der Rolle Write ein. Die Einladung muss innerhalb von sieben Tagen angenommen werden.
- Ohne Schreibrechte auf der [Projektseite](https://github.com/chpollin/szd-htr-ocr-pipeline) „Fork“ wählen und in Schritt 4 den eigenen Fork klonen. Mit `git remote add upstream https://github.com/chpollin/szd-htr-ocr-pipeline.git` wird das Original eingetragen, der neue Stand kommt dann mit `git pull upstream main`. Nach dem Hochladen bietet GitHub „Compare & pull request“ an.

## Bei jeder Sitzung

Im Ordner `szd-htr-ocr-pipeline` starten:

```powershell
git pull
.\.venv\Scripts\python.exe pipeline\serve.py
```

Der Server nennt seine Adresse und den vorgeschlagenen Namen:

```
SZD-HTR Prüfserver: http://localhost:8000
  Korrekturen und Freigaben gehen nach ...\results
  Vorgeschlagener Name: Vorname Nachname
  Beenden mit Strg+C
```

Das Fenster bleibt offen, im Browser <http://localhost:8000> öffnen. Über dem Katalog muss die Zeile „Arbeitsbereich“ stehen. Fehlt sie, ist die öffentliche Seite offen oder der Server läuft nicht, und es lässt sich nichts bearbeiten.

Mit dem Hochladen werden Prüfnamen, Änderungsverläufe, Rückfragen und Antworten öffentlich. Persönliche Nachrichten gehören deshalb außerhalb des Prüfwerkzeugs in die direkte Korrespondenz.

1. Beim ersten Mal unter „Prüfname festlegen“ den eigenen Namen bestätigen. Auf einem gemeinsam genutzten Rechner vor jeder Sitzung prüfen, ob der richtige Name dort steht.
2. Objekt öffnen, „Bearbeiten“ wählen und Seite für Seite am Faksimile korrigieren.
3. „Speichern“ legt den Text der Seite ab, ebenso das Blättern und das Verlassen der Bearbeitung. Das ist keine Freigabe.
4. „Approve“ sagt aus, dass das ganze Objekt am Faksimile gegengelesen ist. „GT Verify“ sagt aus, dass der Text zeichengenau stimmt.
5. „Rückfrage“ markiert eine Stelle für jemanden, der die Handschrift kennt.

## Korrekturen hochladen

Den Server mit Strg+C beenden. Dann jeden Befehl einzeln ausführen, bei einer Fehlermeldung anhalten und im ersten Commit das Objekt nennen:

```powershell
git commit -m "Correct o_szd.161: pages 1 and 2" results
git pull --rebase
.\.venv\Scripts\python.exe pipeline\publish.py
git commit -m "Renew viewer data and exports" results docs
git push
```

Der erste Befehl hält die Korrekturen fest, der zweite holt den Stand der anderen, der dritte überträgt beides in die Dateien der öffentlichen Seite und in die Exporte. Nach dem Hochladen erscheinen sie dort nach einigen Minuten. Arbeiten mehrere Personen gleichzeitig, vorher absprechen, wer welche Objekte bearbeitet.

## Wenn etwas nicht geht

| Meldung oder Beobachtung | Abhilfe |
|---|---|
| `python` wird nicht erkannt, oder der Microsoft Store öffnet sich | Python-Installer erneut starten, „Modify“, „Add to PATH“, danach ein neues Fenster öffnen |
| „Ausführung von Skripts ist deaktiviert“ | Betrifft nur das Aktivieren der Umgebung. Die Befehle dieser Anleitung kommen ohne aus |
| pip meldet „Zugriff verweigert“ oder `WinError 5` | Den Befehl aus Schritt 5 genau so verwenden, nicht als Administrator und nicht mit `--user` |
| `ModuleNotFoundError` | Befehle mit `.\.venv\Scripts\python.exe` starten; nach einem `git pull` gegebenenfalls Schritt 5 wiederholen |
| Port 8000 ist belegt | `.\.venv\Scripts\python.exe pipeline\serve.py --port 5501`, dann <http://localhost:5501> |
| Faksimiles bleiben leer | Internetverbindung prüfen und <https://gams.uni-graz.at> aufrufen |
| „Objekt wurde inzwischen geändert“ | Jemand oder ein anderes Fenster hat dasselbe Objekt geändert. Der eigene Text bleibt im Feld und im Browser. Ihn kopieren, „Seite zurücksetzen“ wählen, in den neuen Stand einarbeiten und speichern |
| Korrekturen fehlen im Katalog der öffentlichen Seite | `publish.py` ausführen, danach Commit und Push |
| `git push` meldet „rejected“ und „fetch first“ | Jemand hat inzwischen hochgeladen. Die Befehle ab `git pull --rebase` wiederholen |
| `git commit` meldet „nothing to commit“ | Es gibt nichts Neues festzuhalten. Mit dem nächsten Befehl weitermachen |
| `git push` meldet „403“ oder „permission denied“ | Schreibrechte fehlen, siehe oben |
| `git pull` meldet „CONFLICT“ | Zwei Personen haben dasselbe Objekt geändert. Den Rebase mit `git rebase --abort` abbrechen, die eigenen Korrekturen bleiben im Commit erhalten. Dann die Projektleitung fragen, oder nach der [README](README.md#publish-corrections) auflösen |
