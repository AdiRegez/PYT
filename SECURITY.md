# Security / Sicherheit

## English

**Please do not report security problems as a public issue.** Use GitHub's private form instead: on the project page, open the tab *Security* and click *Report a vulnerability*. Only the maintainer sees the report. If you cannot use the form, write to contact@punchyourtime.com.

What helps: the PYT version (*Settings → About PYT*), what you did, what happened, and why you think it is a security problem. Write in English or German.

PYT is a spare-time project. You will get an answer as soon as time allows; there is no guaranteed response time and no bug bounty.

**Supported versions.** Fixes go into the newest version only.

**What PYT promises**, and what therefore counts as a security problem if it does not hold:

- PYT makes no connection to the internet. It sends nothing, downloads nothing and does not look for updates. The three links to the PYT website (footer and “About PYT”) are opened by your browser when you click them, not by PYT.
- The built-in web server only answers on this computer (`127.0.0.1`). It refuses requests that come from other websites or name another host.
- Other websites open in the same browser cannot read or change your times.
- All data stays in the data folder on your computer.

**Outside PYT's reach:** anyone who can sign in to your Windows account, or run programs in it, can read and change the data folder. The files are not encrypted.

## Deutsch

**Bitte melde Sicherheitslücken nicht als öffentliches Issue.** Nimm dafür das vertrauliche Formular von GitHub: auf der Projektseite den Reiter *Security* öffnen und *Report a vulnerability* anklicken. Die Meldung sieht nur der Betreuer. Geht das Formular nicht, schreib an contact@punchyourtime.com.

Was hilft: die PYT-Version (*Einstellungen → Über PYT*), was du getan hast, was geschehen ist und warum du es für eine Sicherheitslücke hältst. Schreib auf Deutsch oder Englisch.

PYT ist ein Freizeitprojekt. Eine Antwort kommt, sobald Zeit ist; eine feste Frist und eine Belohnung gibt es nicht.

**Unterstützte Versionen.** Korrekturen gibt es nur für die neueste Version.

**Was PYT zusagt** und was darum als Sicherheitslücke gilt, wenn es nicht stimmt:

- PYT baut keine Verbindung ins Internet auf. Es sendet nichts, lädt nichts nach und sucht nicht nach Updates. Die drei Verweise auf die Webseite von PYT (Fusszeile und «Über PYT») öffnet dein Browser, wenn du sie anklickst, nicht PYT.
- Der eingebaute Webserver antwortet nur auf diesem Computer (`127.0.0.1`). Anfragen, die von anderen Webseiten kommen oder einen anderen Host nennen, lehnt er ab.
- Andere Webseiten, die im selben Browser offen sind, können deine Zeiten weder lesen noch ändern.
- Alle Daten bleiben im Datenordner auf deinem Computer.

**Ausserhalb der Reichweite von PYT:** Wer sich an deinem Windows-Konto anmelden oder darin Programme ausführen kann, kann den Datenordner lesen und ändern. Die Dateien sind nicht verschlüsselt.
