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

## What the result means

A recognized generator label in metadata is a clue, not proof: metadata can be
edited or copied. If no label is found, the image's origin is still unknown;
many tools remove metadata, and some image generators do not add it. Octa IO
cannot determine whether an image is AI-generated from metadata alone.

## Tests

```powershell
python -m unittest discover -s tests
```
