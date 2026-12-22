/* The chat helper. It is automatic: it matches words and reads its answers
   from the page, so when the page changes, the answers change too.
   It isn't AI, it costs nothing to run, and it can't make up a price. */

const chat = { box: $("chat"), log: $("chat-log"), replies: $("chat-replies"), input: $("chat-input"), started: false };

/* ---------- Answers, read from the page ---------- */
const faq = (topic) => document.querySelector(`[data-topic="${topic}"] p`).textContent;
const services = [...document.querySelectorAll(".smile li")].map((item) => ({
  name: item.querySelector("h3").textContent,
  about: item.querySelector("p").textContent
}));

/* ---------- Topics: the button, the words people type, and the answer.
   Order matters. The first topic that matches wins, so safety comes first.
   A word matches from its start, so "clean" also finds "cleaning". ---------- */
const TOPICS = [
  {
    id: "health",
    words: ["pain", "hurt", "ache", "toothache", "masakit", "sakit", "sumasakit", "bleed", "dugo", "dumudugo", "swell", "swollen", "maga", "namamaga", "infect", "nana", "fever", "lagnat", "allerg", "medicine", "gamot", "antibiotic", "pregnan", "buntis", "emergency", "urgent", "accident", "aksidente"],
    answer: () => "I'm an automatic helper, so I can't advise on symptoms or medicine. A dentist needs to look. " + faq("urgent").replace("Don't wait for a reply here.", "If it's an emergency, don't wait.")
  },
  { id: "price", button: "How much is it?", words: ["price", "cost", "fee", "how much", "magkano", "hm", "presyo", "bayad", "singil", "rate"], answer: () => faq("price") },
  { id: "hmo", button: "Do you take my HMO?", words: ["hmo", "insurance", "maxicare", "medicard", "intellicare", "philhealth", "plan", "card"], answer: () => faq("hmo") },
  { id: "change", words: ["cancel", "resched", "change", "move my", "palit", "ilipat"], answer: () => faq("change") },
  { id: "book", button: "Request an appointment", words: ["book", "appoint", "request", "sched", "reserve", "pa-appoint", "magpa", "slot", "available"], start: () => askDay() },
  { id: "hours", button: "When are you open?", words: ["open", "hour", "close", "time", "bukas", "sarado", "oras", "sunday", "linggo", "saturday", "sabado", "today", "ngayon", "holiday"], answer: () => `${openStatus().text}. Our hours: ${hoursSummary().join("; ")}.` },
  { id: "where", button: "Where are you?", words: ["where", "address", "location", "saan", "nasaan", "map", "direction", "park", "find you"], answer: () => $("address").textContent },
  { id: "first", button: "What happens at a first visit?", words: ["first visit", "first time", "expect", "unang", "checkup", "check-up", "check up"], answer: () => faq("first") },
  { id: "dentist", words: ["dentist", "doctor", "dr", "doktor", "who", "sino", "license", "credential"], answer: () => `${document.querySelector(".name strong").textContent}. You can see her full profile in the Dentist section.`, link: ["See the profile", "#dentist"] },
  { id: "confirm", words: ["confirm", "sure", "booked"], answer: () => faq("confirm") },
  { id: "services", button: "What services do you have?", words: ["service", "offer", "serbisyo", "what do you do", "treatment"], answer: () => `We offer ${services.map((s) => s.name.toLowerCase()).join(", ")}. Tap one to read more.`, replies: () => services.map((s) => [s.name, () => answerService(s)]) }
];

/* What people call each service. The key is the service's heading on the page. */
const NICKNAMES = {
  "Cleaning": ["clean", "linis", "tartar", "plaque", "prophylaxis"],
  "Fillings": ["fill", "pasta", "cavity", "cavities", "sira", "butas"],
  "Extractions": ["extract", "bunot", "remove", "wisdom"],
  "Orthodontic consultation": ["brace", "ortho", "align", "crooked", "retainer", "sungki"],
  "Dentures": ["denture", "pustiso", "false teeth", "missing"],
  "Dental consultation": ["consult"]
};

/* ---------- Showing messages. textContent keeps typed text as plain text. ---------- */
function say(text, who = "bot") {
  const bubble = Object.assign(document.createElement("p"), { className: who, textContent: text });
  chat.log.append(bubble);
  chat.log.scrollTop = who === "bot" ? bubble.offsetTop - chat.log.offsetTop - 60 : chat.log.scrollHeight;
}

/* Each reply is [words, what to do]. "What to do" is a function or a #link. */
function offer(replies) {
  chat.replies.replaceChildren(...replies.map(([words, action, main]) => {
    const isLink = typeof action === "string";
    const item = document.createElement(isLink ? "a" : "button");
    item.textContent = words;
    if (main) item.className = "go";
    if (isLink) {
      item.href = action;
      item.addEventListener("click", () => closeChat(false));
    } else {
      item.type = "button";
      item.addEventListener("click", () => {
        if (!main || main === "ask") say(words, "you");
        action();
        // The tapped button is gone, so move the keyboard to the first new one.
        chat.replies.firstElementChild?.focus({ preventScroll: true });
      });
    }
    return item;
  }));
  chat.replies.scrollTop = 0;
}

const topic = (id) => TOPICS.find((t) => t.id === id);
const askButton = (id) => [topic(id).button, () => answer(topic(id)), id === "book" ? "ask" : ""];

function mainButtons(except) {
  return ["book", "price", "hours", "services", "where", "hmo", "first"].filter((id) => id !== except).map(askButton);
}

/* ---------- Answering ---------- */
function answer(found) {
  if (found.start) return found.start();
  say(found.answer());
  const extra = found.replies ? found.replies() : [];
  if (found.link) extra.push(found.link);
  offer(extra.length ? [askButton("book"), ...extra] : mainButtons(found.id));
}

function answerService(service) {
  say(service.about);
  offer(mainButtons());
}

function matches(text, words) {
  return words.some((word) => text.includes(" " + word));
}

function answerTyped(typed) {
  const text = " " + typed.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, " ").replace(/\s+/g, " ");
  const early = TOPICS.slice(0, 5).find((t) => matches(text, t.words)); // safety, price, HMO, change, book
  const service = services.find((s) => matches(text, NICKNAMES[s.name] || [s.name.toLowerCase()]));
  const found = early || (service ? null : TOPICS.find((t) => matches(text, t.words)));

  if (found) return answer(found);
  if (service) return answerService(service);
  say("I don't have an answer for that. Request an appointment and ask the staff, or try one of these.");
  offer(mainButtons());
}

/* ---------- Writing an appointment request inside the chat ---------- */
function askDay() {
  say("Which day suits you?");
  offer(["", ...openDays].map((day) => [day || "Any open day", () => askTime(day)]));
}

function askTime(day) {
  say("Morning or afternoon?");
  offer([["Any time", ""], ["Morning", "in the morning"], ["Afternoon", "in the afternoon"]].map(([words, time]) => [words, () => showRequest(day, time)]));
}

function showRequest(day, time) {
  choose(day, time);
  say("Here's your message:");
  say($("message").textContent);
  say("It isn't a booking yet. " + faq("confirm").split(". ").pop());
  offer([
    ["Copy message", async () => {
      await copyMessage();
      say($("copy-status").textContent);
    }, "copy"],
    ["Change the day", askDay],
    ["Ask something else", () => { say("Sure. What would you like to know?"); offer(mainButtons()); }]
  ]);
}

/* ---------- Opening and closing ---------- */
function openChat() {
  chat.box.hidden = false;
  $("dock").hidden = true;
  $("chat-open").setAttribute("aria-expanded", "true");
  if (!chat.started) {
    chat.started = true;
    say("Hi! I'm an automatic helper for Summit Dental. Tap a question or type your own. Nothing you type is sent or saved, but please leave out health details.");
    offer(mainButtons());
  }
  chat.replies.firstElementChild?.focus({ preventScroll: true });
}

function closeChat(returnFocus = true) {
  chat.box.hidden = true;
  $("dock").hidden = false;
  $("chat-open").setAttribute("aria-expanded", "false");
  if (returnFocus) $("chat-open").focus({ preventScroll: true });
}

$("chat-open").addEventListener("click", openChat);
$("chat-close").addEventListener("click", () => closeChat());
chat.box.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeChat();
});
$("chat-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const typed = chat.input.value.trim();
  if (!typed) return;
  chat.input.value = "";
  say(typed, "you");
  answerTyped(typed);
});
