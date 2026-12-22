# Test results

Version 4, tested on 23 December 2026 on a local copy in Chromium. Phone and tablet sizes were emulated, not real devices.

## Automatic: `python tests/test_site.py`

**83 of 83 passed**, on two runs in a row after the last change.

| Area | What passed |
|---|---|
| Layout | No sideways scrolling and no cut-off text at 320, 360, 390, 768, 1024, 1440, 1920 and 2560 px. Main button shows without scrolling at 390 x 844 and 1366 x 650. |
| Links | Every appointment button and the big coral band lead to `#request`. Every in-page link has a target. |
| Loading | No console errors or failed files. Every file loads from the site itself. |
| Reading | Lowest text contrast is 4.97:1 (the goal is 4.5:1). Main controls are at least 44 px tall. |
| Keyboard | Tab reaches every control with a visible focus ring. Arrow keys change the day. |
| Request | The message follows the choices, copying works, and nothing is sent, stored or put in the address. |
| Chat | Answers price, hours, location, HMO, services and booking, with Taglish questions. Health questions go to a dentist. Typed code stays plain text. Escape closes it. |
| Back to top | Hidden at first, shows after scrolling, and returns to the top on phone and desktop. |
| Open status | Right before, during and after hours, and on a Saturday night. |
| Motion | The hero moves. "Pause animations" and the device's reduced motion setting both stop it. |
| Live mode | Test phone and link values work. Empty, wrong and unsafe values show a message, never a button. |
| No JavaScript | Services, hours and the sample message are still readable. |

## Color balance, measured from a full-page screenshot at 1475 px

| | Light (goal 60%) | Teal and dark (goal 30%) | Coral and pink (goal 10%) |
|---|---|---|---|
| Version 1 | 70.3% | 28.3% | 1.4% |
| Version 2 | 61.5% | 29.9% | 8.6% |
| Version 3 | 65.8% | 25.5% | 8.7% |
| Version 4 | 65.6% | 25.8% | 8.6% |

Version 2 had the right total, but the dark teal sat in one place: it filled 60.3% of the first screen and felt heavy. Version 3 brought that down to 25.4%. Version 4 makes that background plain white, with darker text.

Version 1 was measured at 1440 px. The last column includes the pink in the pictures.

## Lighthouse 13.9.1, mobile, local copy

| Performance | Accessibility | Best practices | SEO |
|---|---|---|---|
| 100 | 100 | 100 | 63 |

SEO is 63 because the demo asks search engines to skip it (`noindex`). That was the only SEO check it failed. A live site will score differently from a local copy.

## Problems found and fixed

| Problem | Check that now covers it |
|---|---|
| "Any open day" was not selected at the start | Both questions start with an answer selected |
| The pictures ignored the reduced motion setting | Nothing moves when the device asks for less motion |
| The clinic name was cut off at 320 px | No text is cut off, at every width |

## Not tested

- A real phone, Safari or Firefox
- A screen reader
- The live address and its link preview
- A real clinic's phone number or booking page
