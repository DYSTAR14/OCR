# Contributing

Thanks for your interest. Bug reports, results on new document types or languages, and fixes are all welcome.

## The one rule: synthetic data only

Never add, attach or paste a real ID card, passport, bank statement or invoice, or OCR output from one. This applies to issues, pull requests and files in the repo. See [SECURITY.md](SECURITY.md) for why and what to do instead.

Test documents in this repo are generated from HTML with known text (see [Test data](README.md#test-data) in the README). If you need a new kind of document, add it to a builder in `arabic_lab.py` or `ocr_lab.py`, using made-up names and numbers.

## Set up

There are two levels, depending on what you change.

**Tests and lint only.** Fast, and needs no GPU, PaddlePaddle or models. This is enough for changes to text checks, MRZ validation, normalisation or metrics.

```bash
python -m pip install -r requirements-dev.txt
pytest
ruff check .
```

**Full OCR.** Needed to run the pipelines or notebooks. Follow [Install](README.md#install) in the README.

## Make a change

1. Open an issue first for anything bigger than a small fix, so we can agree on the approach.
2. Create a branch and keep the pull request to one topic.
3. If you change a pure function (text checks, MRZ, normalisation, metrics), add or update a test in `tests/`.
4. **If your change can affect accuracy**, re-run the relevant test and put the before and after numbers in the pull request. For example, use the Test C cards for `read_card()` (see [Reproduce the results](README.md#reproduce-the-results)). Accepted-and-wrong numbers must stay at 0.
5. Make sure `pytest` and `ruff check .` pass. GitHub Actions runs both on every pull request.

Model files, caches and `output/` folders are in `.gitignore`. Do not commit them.

## Reporting a bug

Use the bug report form. It asks for your PaddleOCR and PaddlePaddle versions, your device (GPU model or CPU) and your OS. Most OCR problems depend on these. Reproduce the problem with a file from `test_data/` when you can.

## License

By contributing, you agree that your contribution is released under the [MIT License](LICENSE) of this repository.

Everyone taking part is expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
