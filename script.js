/* Summit Dental: the only JavaScript on the site.
   The page works without it. This file adds the day and time picker,
   the copy button, and the clinic's real contact in live mode. */

/* ==========================================================
   CLINIC SETTINGS: the part you edit for a real client.
   "demo" = show a preview, with no way to send anything.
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

/* The day choices come from the hours table, so the hours are written only once. */
function addDays() {
  const openDays = [...document.querySelectorAll("#hours tr:not([data-closed])")].map((row) => row.dataset.day);
  for (const day of ["", ...openDays]) {
    const label = document.createElement("label");
    const input = Object.assign(document.createElement("input"), { type: "radio", name: "day", value: day, defaultChecked: day === "" });
    const text = document.createElement("span");
    text.textContent = day || "Any open day";
    label.append(input, text);
    $("days").append(label);
  }
}

async function copyMessage() {
  try {
    await navigator.clipboard.writeText($("message").textContent);
    $("copy-status").textContent = "Copied. Nothing has been sent.";
  } catch {
    // Some browsers block copying, so select the text for the visitor instead.
    getSelection().selectAllChildren($("message"));
    $("copy-status").textContent = "Your browser blocked copying. The message is selected, so copy it by hand.";
  }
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
addDays();
$("picker").addEventListener("change", writeMessage);
$("picker").addEventListener("submit", (event) => event.preventDefault());
$("copy").addEventListener("click", copyMessage);
$("picker").reset();
writeMessage();
$("picker").hidden = false;
$("copy").hidden = false;
if (CLINIC.mode === "live") showLiveDetails();
