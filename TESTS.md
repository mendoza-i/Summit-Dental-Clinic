# Test results

Tested on 23 December 2026 on a local copy in Chromium. Phone and tablet sizes were emulated, not real devices.

## Automatic: `python tests/test_site.py`

**49 of 49 passed**, on three runs in a row.

| Area | What passed |
|---|---|
| Layout | No sideways scrolling at 320, 360, 390, 768, 1024, 1440, 1920 and 2560 px. Main button shows without scrolling at 390 x 844 and 1366 x 650. |
| Links | All 4 appointment buttons lead to `#request`. Every in-page link has a target. |
| Loading | No console errors or failed files. Every file loads from the site itself. |
| Reading | Lowest text contrast is 5.57:1 (the goal is 4.5:1). Main controls are at least 44 px tall. |
| Keyboard | Tab reaches all 25 stops with a visible focus ring. Arrow keys change the day. |
| Demo mode | The message follows the choices, copying works, and nothing is sent, stored or put in the address. |
| Live mode | Test phone and link values work. Empty, wrong and unsafe values show a message, never a button. |
| No JavaScript | Services, hours and the sample message are still readable. |

## Lighthouse 13.9.1, mobile, local copy

| Performance | Accessibility | Best practices | SEO |
|---|---|---|---|
| 100 | 100 | 100 | 63 |

SEO is 63 because the demo asks search engines to skip it (`noindex`). That was the only SEO check it failed. A live site will score differently from a local copy.

## Problem found and fixed

"Any open day" was not selected when the page opened. It is fixed in `script.js`, and a check now covers it. Putting the bug back made that check fail, as it should.

## Looked at by eye

Screenshots at 320, 390, 768, 900, 1024, 1366, 1440 and 2560 px. This was a self-review by the builder.

## Not tested

- A real phone, Safari or Firefox
- A screen reader
- The live address and its link preview
- A real clinic's phone number or booking page
