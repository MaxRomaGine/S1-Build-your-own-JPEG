# Exercise 10 - AI Code Review

We asked ChatGPT to review `first_seminar.py`, suggest improvements and create tests.
We kept the original file and made a separate `first_seminar_AI.py` to compare both versions.

## Prompts used

1. "per el ai code review, creo un altre .py? i aquest t el passo i el canvies tot perque sigui el ai review?"
2. "doncs avanti, passa'm els files sencers de .md i .py i fare copy paste de cadascun d ells"

The AI used our uploaded repository and the seminar instructions as context.

## Code review

| AI suggestion | Decision | Why |
|---|---|---|
| Move demo code into `main()` | Accepted | The original runs FFmpeg and creates images during import, making tests difficult. |
| Validate 8x8 blocks, zigzag length and JPEG quality | Accepted | Invalid inputs should give clear errors instead of failing later. |
| Separate Mini-JPEG, PSNR, DWT saving and FFmpeg into functions | Accepted | Easier to test and reuse without copying code. |
| Use paths relative to the script | Accepted | It works even when launched from another folder. |
| Fix Lanczos scaling by passing `flags=lanczos` to `scale` | Accepted | Makes the interpolation algorithm explicit in the FFmpeg filter. |
| Implement Huffman coding in our Mini-JPEG | Rejected | It is optional and not necessary for exercises 1-9. |
| Replace all simple loops with NumPy tricks | Rejected | The original loops are easy to understand; speed is not critical here. |
| Replace our RLE with a complete JPEG entropy coder | Rejected | The exercise specifically asks for a simple RLE encoder and decoder. |

## Tests

The AI generated `test_seminar.py` using `pytest`. It tests the methods of
`ColorTranslator`, `JPEGBlock`, `RLE` and `WaveletCodec`, plus the Mini-JPEG,
PSNR, image saving and FFmpeg helper functions.

Run from the project directory:

```bash
source .venv/bin/activate
python -m pip install pytest
python -m pytest -v test_seminar.py
```

In the AI's local environment, **31 tests passed and 2 were skipped** because PyWavelets was not installed.

We then ran the tests on our Mac, where all dependencies were installed, and obtained **33 passed in 0.26s**, with no failures or skipped tests.

## What if a test fails?

We should check whether the test is wrong or whether the code has a real bug.
We should not accept every AI suggestion automatically. For example, a test
that expects an RLE pair count to be equal to a compressed byte size would be
wrong: pairs and bytes are different things.

The AI version is an educational refactor, **not** a complete JPEG encoder.
The original `first_seminar.py` is preserved for comparison.
