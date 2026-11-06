# Stillroom model and prompt guide

## 1. From import to edit

When automatic analysis is enabled, the selected engine suggests a caption, title, tags, objects and colors. The library searches these descriptions and titles using local TF-IDF ranking, keyword matches and related words. You can search without sending queries to a provider.

For a custom edit, Stillroom combines the instruction with the saved caption and objects. Prompt lab lets you inspect that step on its own. Presets use predefined prompts and filters.

## 2. Processing options

| Engine | Analysis and prompt writing | Image output |
| --- | --- | --- |
| Local | File and color analysis, instruction matching | Pillow and NumPy filters |
| OpenAI | Vision and prompt requests using the configured chat endpoint | The existing DALL-E 3 integration requests a new image from the prompt. If generation fails, local filters run. |
| Azure OpenAI | Vision and prompt requests use the configured Azure base URL | Image requests use the same base URL. If the endpoint cannot generate images, local filters run. |
| Gemini | Gemini handles analysis and custom prompt writing | Local filters render the image |

Cloud analysis sends a resized photo to the chosen service. Prompt writing can send the caption, objects and instruction. Local mode keeps those steps on the Streamlit server. Local cutout uses a soft mask, and local object requests fall back to detail enhancement.

## 3. Prompt examples

The following examples illustrate the two stages. The actual templates live in backend/prompt_templates.py.

### Stage 1: Vision Scene Analysis Prompt
```text
System: You are an expert computer vision and image cataloging AI.
Analyze the provided image with high precision and provide a structured JSON response:
- title: evocative 3-5 word title
- caption: 2-3 sentence visual description detailing subject pose, environment, lighting, and color palette
- tags: 8-14 semantic keywords for search
- objects: prominent entities
- dominant_colors: palette description
- mood: emotional aesthetic
- suggested_edits: 2-3 visual enhancements
```

### Stage 2: Edit Instruction Synthesizer Prompt
The user's casual instruction is combined with the extracted visual context from Stage 1:
```text
IMAGE CONTEXT:
- Visual Description: {image_caption}
- Prominent Elements: {objects_list}

USER EDIT REQUEST:
"{user_instruction}"

TASK:
Synthesize an optimal Generative AI image editing prompt that faithfully applies 
the user's edit request while preserving subject continuity and natural lighting.
```

### Stage 3: Engineered Output Structure
The synthesizer returns a strict JSON object:
- `engineered_prompt`: The complete, optically coherent generation prompt specifying lens, lighting, geometry, and placement.
- `negative_prompt`: Undesired artifacts (blur, distortion, duplicate subjects).
- `edit_category`: Classification (Background Removal, Object Insertion, Object Removal, Color/Lighting, Style).
- `summary_of_changes`: Concise 1-sentence user explanation.

---

## 4. Curated 1-Click Preset Engineering

For instant productivity, the platform provides curated master prompts that guarantee stunning visual aesthetics:

1. **Studio Cutout (`remove_background`)**:
   > *"Professional commercial studio cutout. The primary subject from the original image is flawlessly extracted and isolated against a clean, modern studio background with a gentle neutral gradient, soft ambient floor shadow, crisp rim lighting, pristine edges, and studio photography lighting."*

2. **Golden Hour Warmth (`golden_hour`)**:
   > *"Remastered with cinematic golden hour sunset lighting. Warm, radiant 2800K amber sunlight sweeping across the scene from the side, delicate lens flare, golden rim lighting defining silhouettes, rich warm color tones, deep cinematic contrast, and natural atmospheric glow."*

3. **Cyberpunk Neon (`cyberpunk_neon`)**:
   > *"Reimagined as a striking neo-Tokyo cyberpunk scene. Dark moody atmosphere illuminated by electric cyan and vivid magenta neon lighting tubes, subtle reflections on damp asphalt surfaces, glowing holographic accents, high dynamic contrast, cinematic sci-fi tone."*

4. **Ultra Clarity & Contrast (`enhance_clarity`)**:
   > *"Masterwork ultra-high-definition photographic enhancement. Crisp micro-contrast, perfectly balanced dynamic range between highlights and shadows, true-to-life vibrant color grading, pristine texture definition, no digital noise, clean 8k medium-format aesthetic."*

5. **Vintage 1970s Film (`vintage_film`)**:
   > *"Authentic vintage 1970s analog 35mm film photography. Gentle organic film grain, warm nostalgic Kodachrome color palette, slightly faded deep blacks, delicate warm cream highlights, subtle chromatic aberration, and a soft perimeter vignette."*

6. **Dramatic Noir B&W (`noir_monochrome`)**:
   > *"Dramatic black and white fine-art photography. High chiaroscuro contrast, deep velvety blacks, brilliant crisp silver highlights, razor-sharp edge definition, dramatic emotional shadow play, and rich mid-tone gradation."*

7. **Ethereal Watercolor (`watercolor_art`)**:
   > *"Expressive handmade watercolor and ink fine-art illustration. Soft pigment bleeding across textured cold-press watercolor paper, delicate ink outlines, pastel luminous washes, spontaneous brush splatters, fluid artistic composition."*

---

## 5. Version history

Each photo begins at v0. Every edit creates a new image and thumbnail with its own prompt, timestamp, engine name and parent version. Restoring a saved version changes which version is current without discarding later work. Compare overlays the original on the active version. Side by side shows both frames.
