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
