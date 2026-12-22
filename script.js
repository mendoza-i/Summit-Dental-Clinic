/* Summit Dental: the page's own script. The chat is in chat.js.
   The page can be read without JavaScript. This file adds the opening status,
   the day and time picker, the copy button, the corner buttons and the
   clinic's real contact in live mode. */

/* ==========================================================
   CLINIC SETTINGS: the part you edit for a real client.
   "demo" = write the message, with no way to send it.
   "live" = show the clinic's own contact button.
   Read "Go live" in README.md before changing this.
   ========================================================== */
const CLINIC = {
  mode: "demo",
  contact: {
    type: "",    // "phone" or "link"
    value: "",   // the clinic's phone number, or a page address that starts with https://
    label: ""    // the words on the button, such as "Call the clinic"
  },
  address: "",   // the full street address
  mapUrl: ""     // a map link that starts with https://
};

const $ = (id) => document.getElementById(id);

/* ---------- Checks: return a safe link, or null when something is wrong ---------- */
function safeWebLink(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" && url.hostname.includes(".") ? url.href : null;
  } catch {
    return null;
  }
}

function contactLink({ type, value }) {
  if (type === "link") return safeWebLink(value);
  if (type === "phone") {
    const digits = value.replace(/[\s()-]/g, "");
    return /^\+?\d{7,15}$/.test(digits) ? "tel:" + digits : null;
  }
  return null;
}

/* ---------- The message: built from the two choices ---------- */
function writeMessage() {
  const choice = new FormData($("picker"));
  const day = choice.get("day") ? "on a " + choice.get("day") : "on any open day";
  const time = choice.get("time") ? " " + choice.get("time") : "";
  $("message").textContent =
    `Hello Summit Dental. I'd like to request an appointment ${day}${time}. ` +
    "Which times are free? I understand it's booked only when you confirm.";
  $("copy-status").textContent = ""; // an old "Copied" would be wrong now
}

/* ---------- Hours: read from the table, so they are written only once ---------- */
const HOURS = [...document.querySelectorAll("#hours tr")].map((row) => ({
  day: row.dataset.day,
  text: row.cells[1].textContent,
  closed: "closed" in row.dataset
}));
const openDays = HOURS.filter((row) => !row.closed).map((row) => row.day);

/* Joins days with the same hours: "Monday to Saturday, 9:00 AM to 5:00 PM" */
function hoursSummary(rows = HOURS) {
  const groups = [];
  for (const row of rows) {
    const last = groups.at(-1);
    if (last && last.text === row.text) last.to = row.day;
    else groups.push({ from: row.day, to: row.day, text: row.text });
  }
  return groups.map((g) => (g.from === g.to ? g.from : `${g.from} to ${g.to}`) + ", " + g.text.replace("Closed", "closed"));
}

/* "9:00 AM" becomes 540, the minutes since midnight */
function minutes(clock) {
  const [, hour, minute, half] = clock.match(/(\d+):(\d+) (AM|PM)/);
  return (Number(hour) % 12) * 60 + Number(minute) + (half === "PM" ? 720 : 0);
}

/* Is the clinic open right now, in Baguio's time zone? */
function openStatus(now = new Date()) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", {
    timeZone: "Asia/Manila", weekday: "long", hour: "2-digit", minute: "2-digit", hourCycle: "h23"
  }).formatToParts(now).map((part) => [part.type, part.value]));
  const today = HOURS.findIndex((row) => row.day === parts.weekday);
  const time = Number(parts.hour) * 60 + Number(parts.minute);

  for (let ahead = 0; ahead <= 7; ahead++) {
    const row = HOURS[(today + ahead) % 7];
    if (row.closed) continue;
    const [opens, closes] = row.text.split(" to ");
    if (ahead === 0 && time >= minutes(closes)) continue;
    if (ahead === 0 && time >= minutes(opens)) return { open: true, text: `Open now until ${closes}` };
    return { open: false, text: `Opens ${ahead === 0 ? "today" : ahead === 1 ? "tomorrow" : row.day} at ${opens}` };
  }
  return { open: false, text: "Closed for now" };
}

function showStatus() {
  const status = openStatus();
  const short = (text) => text.replaceAll(":00", "").replaceAll(/([A-Z]\w\w)\w*day/g, "$1") // "Monday, 9:00 AM" becomes "Mon, 9 AM"
    .replace(/\d.*/, (time) => time.replaceAll(" ", "\u00a0")); // keeps "9 AM to 5 PM" on one line
  $("open-now").textContent = status.text.replaceAll(":00", "").replace(/(\d+) (AM|PM)/g, "$1\u00a0$2");
  $("open-now").classList.toggle("is-open", status.open);
  $("hours-short").textContent = short(hoursSummary(HOURS.filter((row) => !row.closed))[0]);
}

function addDays() {
  for (const day of ["", ...openDays]) {
    const label = document.createElement("label");
    const input = Object.assign(document.createElement("input"), { type: "radio", name: "day", value: day, defaultChecked: day === "" });
    const text = document.createElement("span");
    text.textContent = day || "Any open day";
    label.append(input, text);
    $("days").append(label);
  }
}

/* The chat uses this to fill in the same form */
function choose(day, time) {
  for (const [name, value] of [["day", day], ["time", time]]) {
    for (const input of $("picker").elements[name]) input.checked = input.value === value;
  }
  writeMessage();
}

const COPIED = CLINIC.mode === "live"
  ? "Copied. Now send it to the clinic."
  : "Copied. This demo has no clinic inbox, so nothing was sent.";

async function copyMessage() {
  try {
    await navigator.clipboard.writeText($("message").textContent);
    $("copy-status").textContent = COPIED;
    return true;
  } catch {
    // Some browsers block copying, so select the text for the visitor instead.
    getSelection().selectAllChildren($("message"));
    $("copy-status").textContent = "Your browser blocked copying. The message is selected, so copy it by hand.";
    return false;
  }
}

/* ---------- Corner buttons and motion ---------- */
function showDock() {
  $("dock").classList.toggle("scrolled", scrollY > 300);
}

function setStill(still) {
  document.documentElement.classList.toggle("still", still);
  // The moving pictures stop when their address ends in #still.
  for (const img of document.querySelectorAll("img[data-moves], .contour")) {
    img.src = img.getAttribute("src").replace("#still", "") + (still ? "#still" : "");
  }
  $("motion").textContent = still ? "Play animations" : "Pause animations";
}

/* ---------- Live mode: show real contact details, or say they're missing ---------- */
function button(text, href) {
  const link = Object.assign(document.createElement("a"), { className: "button", href, textContent: text });
  if (href.startsWith("https:")) link.rel = "noopener noreferrer";
  return link;
}

function paragraph(text) {
  return Object.assign(document.createElement("p"), { textContent: text });
}

function showLiveDetails() {
  $("channel").hidden = false;
  const { contact, address, mapUrl } = CLINIC;
  const href = contactLink(contact);

  if (href) {
    const words = contact.label || (contact.type === "phone" ? "Call the clinic" : "Open the clinic's contact page");
    const shown = contact.type === "phone" ? ` The number is ${contact.value}.` : "";
    $("channel").replaceChildren(
      paragraph("Contact the clinic to send your request." + shown + " The staff will confirm if the time is free."),
      button(words, href)
    );
  } else {
    // Fail closed: a missing or wrong contact never becomes a dead button.
    $("channel").replaceChildren(
      paragraph("Online requests aren't available yet. Please ask at the clinic during opening hours.")
    );
  }

  $("address").textContent = address || "The clinic hasn't confirmed its address for this page yet.";
  const map = address && safeWebLink(mapUrl);
  if (map) {
    const link = Object.assign(document.createElement("a"), { className: "text-link", href: map, textContent: "Get directions" });
    link.rel = "noopener noreferrer";
    $("directions").replaceChildren(link);
    $("directions").hidden = false;
  }
}

/* ---------- Start ---------- */
showStatus();
setInterval(showStatus, 60000);
addDays();
$("picker").addEventListener("change", writeMessage);
$("picker").addEventListener("submit", (event) => event.preventDefault());
$("copy").addEventListener("click", copyMessage);
$("picker").reset();
writeMessage();
$("picker").hidden = false;
$("copy").hidden = false;
$("motion").addEventListener("click", () => setStill(!document.documentElement.classList.contains("still")));
$("motion").hidden = false;
if (matchMedia("(prefers-reduced-motion: reduce)").matches) setStill(true); // the visitor's device asks for less motion
addEventListener("scroll", showDock, { passive: true });
showDock();
$("dock").hidden = false;
document.body.classList.add("docked");
if (CLINIC.mode === "live") showLiveDetails();
