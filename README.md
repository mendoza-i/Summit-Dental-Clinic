# Summit Dental: a website concept for a Baguio dental clinic

People who need a dentist ask the same things first: do you do this service, when are you open, and is my visit really booked? This one-page site answers those questions, then helps the visitor write a clear appointment request.

**This is a fictional portfolio concept.** There is no real clinic, and nothing is sent or saved.

![Desktop view](screenshots/desktop.png)

<img src="screenshots/phone.png" width="260" alt="Phone view">

## What a clinic owner gets

- Six services explained in plain words, with no diagnosis or promises
- Hours in one table that staff can update
- A request that says clearly: a visit is booked only when your staff confirm it
- No forms that collect names, symptoms or medical history
- A page that works on phones, by keyboard, and without JavaScript

Want one for your clinic? Email Ian Mendoza at ianmendoza590@gmail.com.

---

## Run it on your computer

Open a terminal in this folder:

```
python -m http.server 8000
```

Then go to http://localhost:8000. Press Ctrl+C to stop.

## The files

| File | What it does |
|---|---|
| `index.html` | All the words and the order of the sections |
| `styles.css` | How it looks. Colors are at the top. |
| `script.js` | The day picker, the copy button and the clinic settings |
| `assets/` | Pictures, fonts and the share image |
| `tests/test_site.py` | 49 automatic checks |
| `TESTS.md` | What was tested, and what wasn't |
| `ASSETS.md` | Who made each picture and font |
| `.vercelignore` | Keeps the notes and tests off the live site |

## How the request works

1. Every "Request an appointment" button leads to the same section, `#request`.
2. The visitor picks a day and a time. `script.js` writes the message from those two answers.
3. The visitor copies the message. Nothing leaves the page.
4. In demo mode, a note says there is no clinic to send it to. In live mode, the clinic's own phone or booking link shows there.

## Change things yourself

**A service.** In `index.html`, search for `<h3>Cleaning</h3>`. Edit the heading or the sentence under it.

**The hours.** Edit the table with `id="hours"`. To close a day, add `data-closed` to its row and change the time to "Closed". The day buttons follow the table by themselves.

**A color.** In `styles.css`, change `--teal` near the top. Every button and link follows. Then run the tests, because a lighter color can make text hard to read.

**A picture.** Put the new file in `assets/`, then change `src`, `width`, `height` and `alt` on the `<img>`. Record where it came from in `ASSETS.md`.

## Practice: learn by changing it

1. Close Wednesday. Reload and check that the Wednesday button is gone. Why did one edit change two places?
2. Change `--teal` to `#7cc4c0` and run the tests. Which check fails, and what is it protecting?
3. In `script.js`, set `mode: "live"` and leave the contact empty. What does the visitor see, and why is that better than a dead button?

Undo each change afterwards.

## Run the tests

```
pip install playwright
playwright install chromium
python tests/test_site.py
```

To do one by hand: choose Friday and Morning, press Copy message, then choose Afternoon. The word "Copied" should disappear, because the copied text is now out of date.

## Go live for a real clinic

Do this only with the owner's written approval.

1. In `script.js`, fill in `CLINIC`:

   ```js
   mode: "live",
   contact: { type: "phone", value: "THE CLINIC'S NUMBER", label: "Call the clinic" },
   address: "THE FULL ADDRESS",
   mapUrl: "https://..."
   ```

   For a booking page, use `type: "link"` and an address that starts with `https://`. If the contact is missing or wrong, the page says requests aren't available yet.
2. In `index.html`, replace the demo note inside `id="channel"` and the text in `id="address"` with the real details. Visitors without JavaScript see these.
3. Replace every sample: clinic name, services, hours, dentist profile, answers and the footer. Check each PRC license before you publish it.
4. Remove the `demo-bar`, the "sample" notes and the `noindex` line.
5. Add the clinic's approved privacy notice. Get a privacy review before adding any form that collects patient details.
6. Test the phone number or link together with the owner.

## Put it online

It's a static site, so any static host works. On Vercel: push this folder to GitHub, choose **Add New > Project**, import the repository, pick **Other** as the framework, and leave the build command empty. Afterwards, put your live address in the two `og:image` lines in `index.html`, and open the link on a real phone.

**To undo a bad update:** open the project's Deployments in Vercel and roll back to the last good one, or run `git revert` on the bad commit.

## Limits

- It doesn't book, send, store or track anything.
- It isn't medical advice, and it can't help in an emergency.
- The pictures are illustrations. A real clinic should use its own approved photos.

## Case study

- **Challenge:** Give a patient enough to ask for a visit, without collecting health information.
- **Approach:** One audience, one main action, and a palette from dentistry: enamel white, teal, slate and gum pink. Services sit under one row of teeth, and each drawing shows what the service does.
- **Execution:** Plain HTML, CSS and JavaScript, with no build step. The contact settings refuse to show a button when the details are missing or unsafe.
- **Results:** None yet. This is a concept and no clinic has used it.
