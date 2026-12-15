/*
  alarm.js: plays a sound when a new alarm comes in.

  How it works:
  1. Every few seconds the script asks the address /alarms.json. Which
     problems trigger a sound (hard and offline) is decided by app.py.
     Here we only compare.
  2. Every alarm has a fixed key, e.g. "pc-1|ram_percent|hard". If a key is
     new, i.e. it did not exist at the last request, the script shows a
     hint and plays a sound.
  3. Browsers only play sounds after you have clicked on the page
     (autoplay block). That is why there is the "Sound on/off" button.
  4. Only with mock data: the "Test alarm" button lets the server create a
     made-up alarm. That way you can demonstrate the sound.

  Naming: camelCase is usual in JavaScript (playSound), snake_case in
  Python (play_sound).
*/

// "use strict" makes JavaScript stricter: typos in variable names lead to
// an error message instead of silently creating a new variable.
"use strict";

// Keys of the alarms at the last request. null means: there was no request
// yet. A Set is a collection without duplicate entries.
let knownKeys = null;

// The AudioContext creates sounds. It is only created when the button is
// clicked, because the browser would mute it before that.
let audioContext = null;
let soundOn = false;

// The tones of the alarm: pitch in hertz and start in seconds.
// Falling sounds like "error", rising rather like "done".
// If you want to change the sound, only change this list.
const ALARM_TONES = [
  { frequency: 659, start: 0 }, // e''
  { frequency: 494, start: 0.18 }, // b', lower
];
const FADE_SECONDS = 0.6;

function playSound() {
  // A short "dong-dong" like an error message. Made by the browser itself,
  // without a sound file.
  if (!soundOn) {
    return;
  }
  const now = audioContext.currentTime;
  for (const tone of ALARM_TONES) {
    // An oscillator creates a vibration with a fixed pitch,
    // the GainNode controls the volume.
    const oscillator = audioContext.createOscillator();
    const volume = audioContext.createGain();
    // "triangle" sounds softer than "square" and fuller than "sine"
    // (a pure whistle).
    oscillator.type = "triangle";
    oscillator.frequency.value = tone.frequency;

    const begin = now + tone.start;
    const end = begin + FADE_SECONDS;
    // Loud at once, then quickly quieter, like a struck bell.
    // An exponential curve cannot end at 0, so 0.001: so quiet that you
    // cannot hear it any more.
    volume.gain.setValueAtTime(0.3, begin);
    volume.gain.exponentialRampToValueAtTime(0.001, end);

    oscillator.connect(volume);
    volume.connect(audioContext.destination); // destination = speakers
    oscillator.start(begin);
    oscillator.stop(end);
  }
}

function showHint(newAlarms) {
  // Text like "pc-1 – Disk 95.5 % (hard limit 90 %); srv-2 – offline for 6 min"
  const parts = newAlarms.map(
    (alarm) => alarm.hostname + " – " + alarm.text
  );
  // textContent instead of innerHTML: if a hostname contains e.g. <script>,
  // it is shown as text and not run. As in Jinja2.
  document.getElementById("new-alarms-text").textContent = parts.join("; ");
  document.getElementById("new-alarms").hidden = false;
}

function findNewAlarms(alarms) {
  // Returns the alarms whose key was missing at the last request.
  const currentKeys = new Set(alarms.map((alarm) => alarm.key));
  let newAlarms = [];
  if (knownKeys !== null) {
    // At the first request nothing is "new": what was already there when
    // the page loaded is in the problem list.
    newAlarms = alarms.filter((alarm) => !knownKeys.has(alarm.key));
  }
  // If a problem disappears and comes back later, it is new again and it
  // beeps again.
  knownKeys = currentKeys;
  return newAlarms;
}

async function pollAlarms(url) {
  // async/await: fetch() waits for the answer of the server without the
  // page freezing in the meantime.
  try {
    const response = await fetch(url);
    if (!response.ok) {
      console.warn("Could not fetch alarms:", response.status);
      return;
    }
    const data = await response.json();
    const newAlarms = findNewAlarms(data.alarms);
    if (newAlarms.length > 0) {
      showHint(newAlarms);
      playSound();
    }
  } catch (error) {
    // E.g. server stopped. Do not give up: next time it may work again.
    // The message is in the browser console (F12).
    console.warn("Server unreachable:", error);
  }
}

async function triggerTestAlarm(testUrl, alarmUrl) {
  // Only for demonstrations: the server creates a made-up alarm. After that
  // everything runs as with a real alarm through /alarms.json.
  try {
    // method "POST": this changes something on the server (see app.py).
    await fetch(testUrl, { method: "POST" });
  } catch (error) {
    console.warn("Could not trigger the test alarm:", error);
    return;
  }
  // Ask at once instead of waiting for the next request.
  await pollAlarms(alarmUrl);
}

function toggleSound(button) {
  soundOn = !soundOn;
  if (soundOn && audioContext === null) {
    // Here, inside the click, the browser may allow the sound.
    audioContext = new AudioContext();
  }
  button.textContent = soundOn ? "🔔 Sound on" : "🔕 Sound off";
  button.setAttribute("aria-pressed", String(soundOn));
  // Test tone when switching on: you hear at once whether the speakers are on.
  playSound();
}

function start() {
  const button = document.getElementById("sound-button");
  const url = button.dataset.url; // from data-url in the HTML
  const seconds = Number(button.dataset.seconds);

  button.hidden = false;
  button.addEventListener("click", () => toggleSound(button));

  // The test alarm button only exists with mock data. If it is missing,
  // getElementById returns null and we skip this part.
  const testButton = document.getElementById("test-alarm-button");
  if (testButton !== null) {
    testButton.hidden = false;
    testButton.addEventListener("click", () =>
      triggerTestAlarm(testButton.dataset.url, url)
    );
  }

  pollAlarms(url); // once at once, so that we know what is already there
  setInterval(() => pollAlarms(url), seconds * 1000);
}

start();
