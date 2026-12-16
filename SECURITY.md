# Security policy

## Never post real identity or financial documents

This repo reads ID cards, passports, invoices and bank statements. When you open an issue, a pull request or a discussion:

- **do not attach** a real ID card, passport, Aadhaar card, bank statement, invoice or any photo of one, even with parts blurred;
- **do not paste** OCR output from a real document: names, ID numbers, dates of birth and MRZ lines are personal data;
- **do** reproduce the problem with the synthetic files in [`test_data/`](test_data/), or make your own with the builders in `arabic_lab.py` and `ocr_lab.py`.

Anything posted in an issue is public and is copied into search engines and archives. Deleting it later does not undo that.

If you find real personal data anywhere in this repository, report it privately (below) instead of opening an issue.

## Reporting a vulnerability

Report privately through GitHub: go to the **Security** tab of this repository and choose **Report a vulnerability**, or open
<https://github.com/DYSTAR14/OCR/security/advisories/new>. Only you and the maintainer can see the report.

Please include what you found, the steps to reproduce it, and which commit you tested.

This is a personal research project maintained in spare time. I aim to reply within 7 days and will tell you what I plan to do about the report.

## Scope

In scope:

- code in this repo that could run commands, write files outside the working folder, or leak data when it reads a crafted image or PDF;
- personal data accidentally committed to the repo;
- a pinned dependency in `requirements.txt` with a known vulnerability that affects how this repo uses it.

Out of scope, please report upstream:

- security bugs in PaddlePaddle itself: follow its [security policy](https://github.com/PaddlePaddle/Paddle/blob/develop/SECURITY.md);
- bugs in PaddleOCR or PaddleX: their own issue trackers, [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR/issues) and [PaddleX](https://github.com/PaddlePaddle/PaddleX/issues);
- wrong OCR results. They are expected sometimes: `read_card()` sends uncertain fields to review for this reason. Open a normal issue, using synthetic data.

## Supported versions

Only the latest commit on `main` gets fixes.
