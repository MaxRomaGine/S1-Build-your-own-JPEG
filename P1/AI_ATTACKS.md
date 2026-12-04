# AI_ATTACKS.md

## Exercise 10 – AI as Attacker

The API was tested with different inputs and workloads to identify potential security and robustness issues. The tests were performed against the Dockerized application.

### 1. Corrupt image upload

- **Attack:** Upload a text file instead of a valid image to `POST /image/resize`.
- **Did it work?** No. The API returned `400 Bad Request` with the message `Invalid or unsupported image.`
- **Fix:** No changes required. The existing image validation handled the invalid input correctly.

### 2. Path traversal filename

- **Attack:** Upload a valid image using the filename `../../etc/passwd`.
- **Did it work?** No path traversal was demonstrated. The API returned `200 OK` and processed the image normally.
- **Fix:** No changes required. The endpoint processes the uploaded file contents and does not use the supplied filename to construct a filesystem path.

### 3. Oversized file upload

- **Attack:** Upload a 30 MB file to `POST /image/resize`.
- **Did it work?** Initially, the application rejected the invalid file with `400 Bad Request`, but there was no explicit maximum upload size.
- **Fix:** Added a 10 MB upload limit in `load_image()`. Files exceeding the limit are now rejected with `413 Payload Too Large`.
- **Verification:** The 30 MB upload returned `413`, while a normal image returned `200`.
- **Commit:** `46c9186` – Add upload size limit to image endpoints.

### 4. Image with excessive dimensions

- **Attack:** Upload a valid 10,000 × 10,000 pixel image and then an image measuring 10,001 × 10,000 pixels.
- **Did it work?** The first image was accepted with `200 OK`. The second was rejected with `400 Bad Request`.
- **Fix:** No changes required. The existing `MAX_IMAGE_PIXELS = 100_000_000` validation correctly enforced the pixel limit.

### 5. Concurrent requests

- **Attack:** Send 100 simultaneous requests to `POST /image/resize`.
- **Did it work?** No failure was observed. All 100 requests returned `200 OK`.
- **Fix:** No changes required for this tested workload.

## Summary

The tests confirmed that the API already handled corrupt images, excessive image dimensions, path traversal filenames and the tested concurrent workload safely.

The main issue identified was the absence of an explicit upload-size limit. A maximum upload size of 10 MB was added and verified. The change was committed as `46c9186`.

The tests demonstrate the behaviour under the specific inputs and workload described above; they do not establish protection against every possible attack.
