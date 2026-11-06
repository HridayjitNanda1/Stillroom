"""Stillroom — a photo library with non-destructive editing."""
from base64 import b64encode
from html import escape
from io import BytesIO
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.config import BASE_DIR, GEMINI_API_KEY, OPENAI_API_BASE, OPENAI_API_KEY, PRESET_EDITS
from backend.edit_engine import EditEngine, synthesize_prompt_with_llm
from backend.search_engine import SearchEngine
from backend.storage import StorageManager
from backend.vision_captioner import analyze_image
from seed_sample_data import seed_library

ASSETS = BASE_DIR / "assets"
PAGES = ["Library", "Editor", "History", "Prompt lab"]
ENGINES = {"local": "Local engine", "openai": "OpenAI", "gemini": "Google Gemini"}
SORTS = ["Recent", "Oldest", "Title A–Z", "Most edits"]
PRESETS = {
    "remove_background": ("Studio cutout", "content_cut"),
    "golden_hour": ("Golden hour", "wb_twilight"),
    "cyberpunk_neon": ("Neon glow", "blur_on"),
    "enhance_clarity": ("Clarity", "contrast"),
    "vintage_film": ("Vintage film", "camera_roll"),
    "noir_monochrome": ("Noir", "monochrome_photos"),
    "watercolor_art": ("Watercolor", "brush"),
}
IDEAS = {
    "Cutout": "Remove background and isolate the subject on a studio backdrop",
    "Trees": "Add lush green autumn trees in the background",
    "Sunset": "Change the lighting to warm sunset colors",
    "Neon": "Apply neon lighting with electric cyan and magenta reflections",
}


def asset(name):
    return (ASSETS / name).read_text(encoding="utf-8")


MARK = asset("mark.svg")
st.set_page_config(page_title="Stillroom · Photo studio", page_icon=MARK, layout="wide")
st.html(ASSETS / "style.css")
shell = st.components.v2.component(
    "stillroom_library", html='<div id="stillroom"></div>',
    css=asset("library.css"), js=asset("library.js"),
)
comparison = st.components.v2.component(
    "stillroom_compare", css=asset("compare.css"), js=asset("compare.js"),
    html="""<div class="compare">
      <img alt="Current edit"><img alt="Original photo"><div class="split"></div>
      <span>Original</span><b></b>
      <input type="range" min="0" max="100" value="50" aria-label="Reveal original photo">
    </div>""",
)

state = st.session_state
for name, initial in {
    "page": "Library", "query": "", "view": "grid", "order": "Recent",
    "photo_id": None, "mode": "openai" if OPENAI_API_KEY else "local",
    "openai": "", "gemini": "", "endpoint": OPENAI_API_BASE, "prompts": {},
}.items():
    state.setdefault(name, initial)

storage = StorageManager()
photos = storage.get_all_images()
catalog = {photo["id"]: photo for photo in photos}
if state.photo_id not in catalog:
    state.photo_id = next(iter(catalog), None)


def navigate(page, photo_id=None):
    if photo_id in catalog:
        state.photo_id = photo_id
    state.page = page


def credentials():
    # Never include credentials in component data or browser-visible defaults.
    return {
        "openai_key": state.openai or OPENAI_API_KEY,
        "gemini_key": state.gemini or GEMINI_API_KEY,
    }


def handle_action():
    event = state.workspace.action
    action, value = event["action"], event.get("value")
    if action in PAGES:
        navigate(action, value)
    elif action in ("import", "settings", "options"):
        state.dialog = (action, value)
    elif action in ("grid", "list"):
        state.view = action
    elif action == "sort" and value in SORTS:
        state.order = value
    elif action == "search":
        state.query = value.strip()


def image_path(version, thumbnail=False):
    key = "thumbnail_path" if thumbnail else "image_path"
    path = BASE_DIR / version[key].replace("\\", "/")
    if thumbnail and not path.is_file():
        return image_path(version)
    return path


@st.cache_data(max_entries=120, show_spinner=False)
def preview(path: Path, modified: int, size: int):
    """Return a browser-sized preview and colors sampled from its pixels."""
    with Image.open(path) as image:
        image.draft("RGB", (size, size))
        frame = ImageOps.exif_transpose(image).convert("RGB")
        frame.thumbnail((size, size), Image.Resampling.LANCZOS)
    palette = []
    if size <= 720:
        quantized = frame.resize((64, 64)).quantize(colors=5)
        colors = quantized.getpalette()
        for _, i in sorted(quantized.getcolors(), reverse=True):
            palette.append(bytes(colors[3*i:3*i+3]).hex())
    buf = BytesIO()
    frame.save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + b64encode(buf.getvalue()).decode(), palette


def photo_preview(version, size=720):
    path = image_path(version)
    if not path.is_file():
        path = image_path(version, thumbnail=True)
    if not path.is_file():
        return "", []
    return preview(path, path.stat().st_mtime_ns, size)


def library_data():
    query = state.query
    if query == "edited":
        rows = [(p, 0, []) for p in photos if len(p["versions"]) > 1]
    elif query:
        rows = SearchEngine().search(query, photos, top_k=len(photos))
    else:
        rows = [(p, 0, []) for p in photos]
    if state.order == "Oldest":
        rows.sort(key=lambda r: r[0]["created_at"])
    elif state.order == "Title A–Z":
        rows.sort(key=lambda r: r[0]["title"].casefold())
    elif state.order == "Most edits":
        rows.sort(key=lambda r: len(r[0]["versions"]), reverse=True)
    cards = []
    for photo, score, reasons in rows:
        version = storage.get_active_version(photo)
        url, palette = photo_preview(version)
        cards.append({
            "id": photo["id"], "title": photo["title"], "url": url, "palette": palette,
            "size": f'{photo["width"]} × {photo["height"]}', "count": len(photo["versions"]),
            "version": version["version_number"], "caption": photo.get("caption", ""),
            "tags": photo.get("tags", [])[:5], "match": round(score * 100),
            "reasons": " · ".join(reasons),
        })
    return {
        "photos": cards, "total": len(photos), "versions": sum(len(p["versions"]) for p in photos),
        "view": state.view, "sort": state.order, "sorts": SORTS, "query": query,
    }


def download(version):
    path = image_path(version)
    if path.is_file():
        st.download_button(
            "Download", path.read_bytes(), file_name=path.name,
            mime=guess_type(path.name)[0] or "application/octet-stream",
            icon=":material/download:", key="save_" + version["version_id"] + state.page,
            on_click="ignore", width="stretch",
        )


@st.dialog("Import photo")
def import_photo():
    upload = st.file_uploader("Choose a photo", type=["png", "jpg", "jpeg", "webp"])
    title = st.text_input("Title (optional)", placeholder="Use the filename or automatic title")
    analyze = st.checkbox("Suggest a title, caption and tags", value=True)
    if analyze:
        st.caption(f"Image analysis uses {ENGINES[state.mode]}.")
    if st.button("Add to library", type="primary", disabled=not upload, width="stretch"):
        try:
            with st.spinner("Reading your photo…"), Image.open(upload) as image:
                image.load()
                info = analyze_image(
                    image, provider=state.mode, filename=upload.name,
                    base_url=state.endpoint, **credentials(),
                ) if analyze else {}
                record = storage.add_original_image(
                    pil_image=image, filename=upload.name, title=title.strip() or info.get("title"),
                    caption=info.get("caption"), tags=info.get("tags"), objects=info.get("objects"),
                    dominant_colors=info.get("dominant_colors"),
                )
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            st.error("Couldn’t read this image. Try a smaller JPEG, PNG or WebP.")
            return
        state.photo_id = record["id"]
        state.query = ""
        state.order = "Recent"
        state.page = "Library"
        st.rerun()


@st.dialog("Photo options")
def options(photo):
    st.subheader(photo["title"])
    st.write(photo.get("caption", ""))
    if st.button("Open in editor", type="primary", width="stretch"):
        navigate("Editor", photo["id"])
        st.rerun()
    if st.button("View history", width="stretch"):
        navigate("History", photo["id"])
        st.rerun()
    download(storage.get_active_version(photo))
    with st.expander("Delete photo"):
        st.warning("This permanently deletes the original and every saved version.")
        if st.button("Delete all versions", key="delete_" + photo["id"]):
            storage.delete_image(photo["id"])
            st.rerun()


@st.dialog("Studio settings")
def settings():
    st.caption("Local editing works offline. Cloud processing sends requests to your selected provider.")
    mode = st.selectbox("Processing engine", list(ENGINES), index=list(ENGINES).index(state.mode),
                        format_func=ENGINES.get)
    with st.expander("API keys and endpoint", expanded=mode != "local"):
        st.caption("Leave a field blank to use its server configuration.")
        openai = st.text_input("OpenAI or Azure key", value=state.openai, type="password").strip()
        endpoint = st.text_input("OpenAI or Azure base URL", value=state.endpoint).strip().rstrip("/")
        gemini = st.text_input("Gemini key", value=state.gemini, type="password").strip()
    if st.button("Save settings", type="primary", width="stretch"):
        try:
            url = urlsplit(endpoint)
        except ValueError:
            st.error("Enter a valid endpoint URL.")
            return
        if mode == "openai" and not (openai or OPENAI_API_KEY):
            st.error("Enter an OpenAI or Azure API key.")
        elif mode == "gemini" and not (gemini or GEMINI_API_KEY):
            st.error("Enter a Gemini API key.")
        elif endpoint and endpoint != OPENAI_API_BASE and not openai:
            st.error("Enter your own key to use a custom endpoint.")
        elif endpoint and not (url.hostname and (url.scheme == "https" or
                                  (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}))):
            st.error("Use an HTTPS endpoint or a local server.")
        else:
            state.update(mode=mode, openai=openai, gemini=gemini, endpoint=endpoint)
            st.rerun()
    with st.expander("Reset sample library"):
        st.warning("Resetting replaces every photo and version in this library with four samples.")
        confirm = st.checkbox("I understand that the current library will be erased")
        if st.button("Replace library with samples", disabled=not confirm):
            seed_library()
            state.update(page="Library", query="", prompts={})
            st.rerun()


def title(text):
    st.html(f'<h1 class="section-title">{escape(text)}</h1>')


def selected_photo():
    if not catalog:
        st.info("Import a photo from the library to get started.")
        st.button("Go to library", on_click=navigate, args=("Library",))
        return None

    def label(photo_id):
        photo = catalog[photo_id]
        version = storage.get_active_version(photo)["version_number"]
        return f'{photo["title"]}  ·  v{version}'

    def select():
        state.photo_id = state.picker

    # Keep navigation and the photo picker synchronized after edits and restores.
    state.picker = state.photo_id
    st.selectbox("Selected photo", list(catalog), format_func=label, key="picker",
                 label_visibility="collapsed", on_change=select)
    return catalog[state.photo_id]


def save_edit(photo, version, preset=None, instruction=None):
    engine = EditEngine()
    args = dict(engine_mode=state.mode, **credentials())
    with st.spinner("Making a new version…"), Image.open(image_path(version)) as source:
        if preset:
            edited, prompt, model = engine.apply_preset(source, preset, base_url=state.endpoint, **args)
            label = PRESET_EDITS[preset]["label"]
            edit_type, notes = "preset", f"Preset {label}: {prompt[:80]}"
        else:
            result = engine.apply_custom_instruction(
                source, instruction, image_caption=photo.get("caption", ""),
                objects_list=photo.get("objects", []), base_url=state.endpoint, **args,
            )
            edited, prompt, model = result["edited_image"], result["engineered_prompt"], result["model_used"]
            label, edit_type, notes = instruction, "custom_prompt", f'Category: {result["edit_category"]}'
        updated = storage.add_version(photo["id"], edited, label, edit_type, model, notes)
    if updated:
        state.prompts[updated["current_version_id"]] = prompt
        state.notice = f'Saved version {len(updated["versions"]) - 1}'
    st.rerun()


def editor():
    with st.container(key="editor_bar"):
        heading, picker = st.columns([1, 1], vertical_alignment="center")
        with heading:
            title("Editor")
        with picker:
            photo = selected_photo()
    if not photo:
        return
    version = storage.get_active_version(photo)
    number = version["version_number"]
    if not image_path(version).is_file():
        st.error("This version is missing. Choose another photo or restore a version from History.")
        return
    canvas, controls = st.columns([1.7, 1], gap="large")
    with canvas:
        view, save = st.columns([2, 1], vertical_alignment="center")
        with view:
            mode = st.segmented_control(
                "Preview", ["Current", "Compare", "Side by side"], default="Current",
                label_visibility="collapsed",
            )
        with save:
            download(version)
        original = photo["versions"][0]
        if mode == "Compare":
            comparison(data={"current": photo_preview(version, 1600)[0],
                             "original": photo_preview(original, 1600)[0], "version": number})
        elif mode == "Side by side":
            for col, item, caption in zip(st.columns(2), [original, version], ["Original", f"Version {number}"]):
                with col:
                    st.image(str(image_path(item)), caption=caption, width="stretch")
        else:
            with st.container(key="canvas"):
                st.image(str(image_path(version)), width="stretch")
        st.caption(f'v{number}  ·  {version["prompt"]}  ·  {photo["width"]} × {photo["height"]}  ·  {photo["created_at"][:10]}')
        with st.expander("Photo details", icon=":material/info:"):
            st.write(photo.get("caption", ""))
            for label, key in [("Subjects", "objects"), ("Colors", "dominant_colors"), ("Tags", "tags")]:
                if photo.get(key):
                    st.markdown(f"**{label}**")
                    st.write(" · ".join(photo[key]))
    with controls, st.container(border=True, key="control_panel"):
        st.subheader("Describe an edit")
        field = "prompt_" + photo["id"]
        instruction = st.text_area(
            "Edit instructions", placeholder="Give the light a warm, golden glow…",
            label_visibility="collapsed", height=94, key=field,
        )
        with st.container(horizontal=True, gap="xsmall", key="ideas"):
            for name, example in IDEAS.items():
                st.button(name, key="idea_" + name, on_click=state.__setitem__, args=(field, example))
        if st.button("Apply edit", type="primary", width="stretch", icon=":material/auto_awesome:"):
            if instruction.strip():
                save_edit(photo, version, instruction=instruction.strip())
            else:
                st.warning("Describe the change you want first.")
        st.divider()
        st.subheader("One-click looks")
        preset_cols = st.columns(2)
        for index, (key, (name, icon)) in enumerate(PRESETS.items()):
            if preset_cols[index % 2].button(name, key="look_" + key, width="stretch",
                                             help=PRESET_EDITS[key]["description"], icon=f":material/{icon}:"):
                save_edit(photo, version, preset=key)
        st.caption("Each edit saves a separate version.")
        st.button("View history", icon=":material/history:", width="stretch", on_click=navigate, args=("History",))
        if version["version_id"] in state.prompts:
            with st.expander("Generated prompt"):
                st.text(state.prompts[version["version_id"]])


def history():
    left, right = st.columns(2, vertical_alignment="center")
    with left:
        title("Version history")
    with right:
        photo = selected_photo()
    if not photo:
        return
    st.caption("Restore any version without losing later edits.")
    for version in reversed(photo["versions"]):
        active = version["version_id"] == photo["current_version_id"]
        with st.container(border=True):
            thumb, info, buttons = st.columns([1.25, 4, 1.4], vertical_alignment="center")
            with thumb:
                path = image_path(version, thumbnail=True)
                if path.is_file():
                    st.image(str(path), width="stretch")
            with info:
                number = version["version_number"]
                parent = version.get("parent_version_id")
                origin = f'  ·  from {parent.rsplit("_", 1)[-1]}' if parent else ""
                st.subheader(f'Version {number}{"  ·  Current" if active else ""}')
                st.write(version["prompt"])
                stamp = version["timestamp"][:16].replace("T", " ")
                st.caption(f'{stamp} UTC  ·  {version["edit_type"]}  ·  {version["model_used"]}{origin}')
            with buttons:
                if active:
                    st.button("Open editor", type="primary", on_click=navigate, args=("Editor",), width="stretch")
                elif st.button("Restore", key="restore_" + version["version_id"], width="stretch"):
                    storage.revert_to_version(photo["id"], version["version_id"])
                    state.notice = f"Restored version {number}"
                    st.rerun()
                download(version)


def lab():
    title("Prompt lab")
    st.write("Test an editing instruction before you change a photo.")
    left, right = st.columns(2, gap="large")
    with left, st.container(border=True):
        context = st.text_area("Scene description", value="A woman in an autumn park, backlit by the evening sun.")
        request = st.text_input("Edit instruction", value="Add a bicycle leaning against the park bench")
        if st.button("Build prompt", type="primary", icon=":material/auto_awesome:", width="stretch"):
            if not request.strip():
                st.warning("Enter an instruction first.")
            else:
                with st.spinner("Building your prompt…"):
                    state.result = synthesize_prompt_with_llm(
                        request, context, provider=state.mode, base_url=state.endpoint, **credentials(),
                    )
    with right:
        if "result" in state:
            result = state.result
            st.subheader(result.get("edit_category", "Generated prompt"))
            st.write(result.get("summary_of_changes", ""))
            st.code(result.get("engineered_prompt", ""), language=None, wrap_lines=True)
            st.caption("Avoid")
            st.write(result.get("negative_prompt", ""))
        else:
            st.subheader("How it works")
            st.write("1. The photo’s caption describes the subject, light and setting.")
            st.write("2. The selected engine combines your instruction with that context to write a detailed prompt.")
            st.write("3. In the editor, each result is saved alongside the original.")
            st.caption("Local mode uses filters for changes like lighting and color. It can’t generate new objects.")
    with st.expander("Model and prompt guide"):
        st.markdown((BASE_DIR / "docs/API_AND_PROMPTS.md").read_text(encoding="utf-8"))


data = {"page": state.page, "pages": PAGES, "engine": ENGINES[state.mode], "mark": MARK}
if state.page == "Library":
    data.update(library_data())
shell(data=data, key="workspace", on_action_change=handle_action)
if "notice" in state:
    st.toast(state.pop("notice"), icon=":material/check_circle:")
if state.page != "Library":
    {"Editor": editor, "History": history, "Prompt lab": lab}[state.page]()
if "dialog" in state:
    action, target = state.pop("dialog")
    if action == "import":
        import_photo()
    elif action == "settings":
        settings()
    elif target in catalog:
        options(catalog[target])
