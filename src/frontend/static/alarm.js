/*
  alarm.js: spielt einen Ton, wenn ein neuer Alarm hereinkommt.

  Ablauf:
  1. Alle paar Sekunden fragt das Skript die Adresse /alarme.json ab.
     Welche Probleme einen Ton auslösen (hard und offline), entscheidet
     app.py. Hier wird nur verglichen.
  2. Jeder Alarm hat einen festen Schlüssel, z. B. "pc-1|ram_prozent|hard".
     Ist ein Schlüssel neu, den es bei der letzten Abfrage noch nicht gab,
     zeigt das Skript einen Hinweis an und spielt einen Ton.
  3. Browser spielen Töne erst, nachdem man auf der Seite geklickt hat
     (Autoplay-Sperre). Darum gibt es den Knopf "Ton an/aus".
  4. Nur mit Mock-Daten: Der Knopf "Testalarm" lässt den Server einen
     erfundenen Alarm anlegen. So kann man den Ton vorführen.

  Schreibweise: In JavaScript ist camelCase üblich (spieleTon), in Python
  snake_case (spiele_ton). Die Wörter sind trotzdem deutsch.
*/

// "use strict" macht JavaScript strenger: Tippfehler in Variablennamen
// führen zu einer Fehlermeldung statt still eine neue Variable anzulegen.
"use strict";

// Schlüssel der Alarme bei der letzten Abfrage. null heißt: Es gab noch
// keine Abfrage. Ein Set ist eine Menge ohne doppelte Einträge.
let bekannteSchluessel = null;

// Der AudioContext erzeugt Töne. Er entsteht erst beim Klick auf den Knopf,
// weil der Browser ihn vorher stumm schalten würde.
let audioKontext = null;
let tonAn = false;

// Die Töne des Alarms: Tonhöhe in Hertz und Beginn in Sekunden.
// Absteigend klingt nach "Fehler", aufsteigend eher nach "geschafft".
// Wer den Klang ändern will, ändert nur diese Liste.
const ALARM_TOENE = [
  { frequenz: 659, beginn: 0 }, // e''
  { frequenz: 494, beginn: 0.18 }, // h', tiefer
];
const AUSKLINGEN_SEKUNDEN = 0.6;

function spieleTon() {
  // Ein kurzes "Dong-dong" wie bei einer Fehlermeldung. Erzeugt vom Browser
  // selbst, ohne Tondatei.
  if (!tonAn) {
    return;
  }
  const jetzt = audioKontext.currentTime;
  for (const ton of ALARM_TOENE) {
    // Ein Oszillator erzeugt eine Schwingung mit fester Tonhöhe,
    // der GainNode regelt die Lautstärke.
    const oszillator = audioKontext.createOscillator();
    const lautstaerke = audioKontext.createGain();
    // "triangle" (Dreieck) klingt weicher als "square" (Rechteck) und
    // voller als "sine" (Sinus, ein reiner Pfeifton).
    oszillator.type = "triangle";
    oszillator.frequency.value = ton.frequenz;

    const anfang = jetzt + ton.beginn;
    const ende = anfang + AUSKLINGEN_SEKUNDEN;
    // Sofort laut, dann schnell leiser, wie bei einer angeschlagenen Glocke.
    // Ein exponentieller Verlauf kann nicht bei 0 enden, darum 0.001:
    // so leise, dass man es nicht mehr hört.
    lautstaerke.gain.setValueAtTime(0.3, anfang);
    lautstaerke.gain.exponentialRampToValueAtTime(0.001, ende);

    oszillator.connect(lautstaerke);
    lautstaerke.connect(audioKontext.destination); // destination = Lautsprecher
    oszillator.start(anfang);
    oszillator.stop(ende);
  }
}

function zeigeHinweis(neueAlarme) {
  // Text wie "pc-1 – Festplatte 95,5 % (Hardlimit 90 %); srv-2 – offline seit 6 Min."
  const teile = neueAlarme.map(
    (alarm) => alarm.rechnername + " – " + alarm.text
  );
  // textContent statt innerHTML: Steht im Rechnernamen z. B. <script>,
  // wird das als Text angezeigt und nicht ausgeführt. Wie in Jinja2.
  document.getElementById("neue-alarme-text").textContent = teile.join("; ");
  document.getElementById("neue-alarme").hidden = false;
}

function findeNeueAlarme(alarme) {
  // Gibt die Alarme zurück, deren Schlüssel bei der letzten Abfrage fehlte.
  const aktuelleSchluessel = new Set(alarme.map((alarm) => alarm.schluessel));
  let neueAlarme = [];
  if (bekannteSchluessel !== null) {
    // Bei der ersten Abfrage ist nichts "neu": Was schon beim Laden der
    // Seite da war, sieht man in der Problemliste.
    neueAlarme = alarme.filter(
      (alarm) => !bekannteSchluessel.has(alarm.schluessel)
    );
  }
  // Ist ein Problem verschwunden und kommt später wieder, ist es dann
  // wieder neu und es piept erneut.
  bekannteSchluessel = aktuelleSchluessel;
  return neueAlarme;
}

async function frageAlarmeAb(adresse) {
  // async/await: fetch() wartet auf die Antwort des Servers, ohne dass die
  // Seite in der Zeit einfriert.
  try {
    const antwort = await fetch(adresse);
    if (!antwort.ok) {
      console.warn("Alarme konnten nicht abgefragt werden:", antwort.status);
      return;
    }
    const daten = await antwort.json();
    const neueAlarme = findeNeueAlarme(daten.alarme);
    if (neueAlarme.length > 0) {
      zeigeHinweis(neueAlarme);
      spieleTon();
    }
  } catch (fehler) {
    // Z. B. Server gestoppt. Nicht abbrechen: Beim nächsten Mal klappt es
    // vielleicht wieder. Die Meldung steht in der Browser-Konsole (F12).
    console.warn("Server nicht erreichbar:", fehler);
  }
}

async function loeseTestalarmAus(testAdresse, alarmAdresse) {
  // Nur zum Vorführen: Der Server legt einen erfundenen Alarm an. Danach
  // läuft alles wie bei einem echten Alarm über /alarme.json.
  try {
    // method "POST": Damit ändert sich etwas auf dem Server (siehe app.py).
    await fetch(testAdresse, { method: "POST" });
  } catch (fehler) {
    console.warn("Testalarm konnte nicht ausgelöst werden:", fehler);
    return;
  }
  // Sofort nachfragen, statt bis zur nächsten Abfrage zu warten.
  await frageAlarmeAb(alarmAdresse);
}

function schalteTon(knopf) {
  tonAn = !tonAn;
  if (tonAn && audioKontext === null) {
    // Hier, im Klick, darf der Browser den Ton freigeben.
    audioKontext = new AudioContext();
  }
  knopf.textContent = tonAn ? "🔔 Ton an" : "🔕 Ton aus";
  knopf.setAttribute("aria-pressed", String(tonAn));
  // Probeton beim Einschalten: So hört man sofort, ob die Lautsprecher an sind.
  spieleTon();
}

function starte() {
  const knopf = document.getElementById("ton-knopf");
  const adresse = knopf.dataset.adresse; // aus data-adresse im HTML
  const sekunden = Number(knopf.dataset.sekunden);

  knopf.hidden = false;
  knopf.addEventListener("click", () => schalteTon(knopf));

  // Den Testalarm-Knopf gibt es nur mit Mock-Daten. Fehlt er, liefert
  // getElementById null, und wir überspringen diesen Teil.
  const testKnopf = document.getElementById("testalarm-knopf");
  if (testKnopf !== null) {
    testKnopf.hidden = false;
    testKnopf.addEventListener("click", () =>
      loeseTestalarmAus(testKnopf.dataset.adresse, adresse)
    );
  }

  frageAlarmeAb(adresse); // einmal sofort, damit bekannt ist, was schon da ist
  setInterval(() => frageAlarmeAb(adresse), sekunden * 1000);
}

starte();
