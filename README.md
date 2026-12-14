# Octa IO

Octa IO is a small, offline image-metadata checker. It looks for embedded text
that names known image-generation tools and shows the readable metadata it
finds. It does not inspect image pixels or run a machine-learning model.

## Run locally

1. Install Python 3.10 or newer.
2. From this folder, install the one dependency:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Start the app:

   ```powershell
   python app.py
   ```

4. Open <http://127.0.0.1:8000> in your browser. Stop the app with Ctrl+C.

The server binds only to `127.0.0.1`. Images are processed in memory and are
not saved or sent to an external service. Files over 20 MB and images over 40
million pixels are rejected.

## Evaluate your 20 sample images

Copy your labeled examples into these folders:

```text
datasets/
  ai_generated/   # 10 AI-generated sample images
  real/           # 10 real sample images
```

In the app, select **Evaluate sample folders**. Octa IO will check each image's
metadata and compare its generator-label clue with the folder label. It reports
the match rate, AI-folder detection rate, real-folder false-positive rate, and
per-image results. Supported file types are PNG, JPEG, WebP, TIFF, GIF, and BMP.
The evaluation currently checks up to 100 images in each folder.

This evaluates the existing metadata rules against your examples; it does not
train an AI model. Results on only 10 examples per folder are a small
demonstration, not a measure of real-world accuracy. An image without a
generator label is **not** necessarily real.

## What the result means

A recognized generator label in metadata is a clue, not proof: metadata can be
edited or copied. If no label is found, the image's origin is still unknown;
many tools remove metadata, and some image generators do not add it. Octa IO
cannot determine whether an image is AI-generated from metadata alone. The app
does not save or send these images to an external service.

## Tests

```powershell
python -m unittest discover -s tests
```
