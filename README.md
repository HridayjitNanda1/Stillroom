# Stillroom

A photo library and non-destructive editor built with Streamlit. Find a photo by describing it, try a look, then drag across the image to compare the result with the original.

<p>
  <img width="24%" src="assets/samples/outdoor_portrait_creator.jpg" alt="Outdoor portrait in warm light">
  <img width="24%" src="assets/samples/tropical_beach_sunset.jpg" alt="Palm trees at sunset">
  <img width="24%" src="assets/samples/artisanal_coffee_workspace.jpg" alt="Notebook and latte">
  <img width="24%" src="assets/samples/golden_retriever_park.jpg" alt="Golden retriever in the park">
</p>

## Run locally

Use Python 3.10 or later. From a terminal with your virtual environment active, run

```sh
git clone https://github.com/HridayjitNanda1/Stillroom.git
cd Stillroom
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address printed by Streamlit. The four sample photos and their saved edits work offline. No JavaScript build step or API keys are required.

## Try a first edit

1. In **Library**, search for `beach` or select a quick search. Switch to list view for captions and tags. The color strip under each photo comes from its current version.
2. Select the photo to open **Editor**. Choose **Vintage film** or describe a change such as “make the light warmer.” Every edit creates a new version.
3. Choose **Compare** and drag the divider. **Side by side** displays both images in full. **Download** saves the current version.
4. Open **History** to inspect edits and restore a previous version. Subsequent edits start from the restored version. Later versions stay available.
5. Use **Prompt lab** to see how a scene description and an instruction combine into a prompt without saving a photo.

**Import photo** accepts PNG, JPEG and WebP images. The three-dot menu on a photo opens its details, download, history and deletion controls.

## Processing and storage

- **Local engine** uses Pillow and NumPy filters, keyword rules and local search. It can adjust color and contrast or simulate a studio backdrop. It cannot generate new objects.
- **Cloud providers** are optional. Open the settings control in the top right to choose OpenAI, Azure OpenAI or Gemini configuration. Alternatively, copy `.env.example` to `.env` and supply your own values. Keep secrets out of Git. See the [model and prompt guide](docs/API_AND_PROMPTS.md) for which requests go to each service.
- **Library data** lives under `data/`. Back up the whole directory to preserve images, thumbnails and `metadata.json` together. The library is shared by sessions on the same server. Use a trusted environment and persistent storage. Never commit private uploads to a public repository.
- **Reset sample library** erases the current library and recreates the four examples. Use it only after making a backup.

## Development

The interface is in `app.py` and `assets/`. The Python engines in `backend/` handle indexing, captions, image processing, prompt generation and storage. The [prompt notebook](notebooks/prompt_engineering.ipynb) contains additional examples.

Run the regression tests with `python -m unittest discover -s tests -v`. They use a temporary library and require no cloud account.
