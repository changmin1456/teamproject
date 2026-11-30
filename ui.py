import numpy as np
import streamlit as st
from PIL import ImageDraw

from cropper import crop_objects_to_png


CATEGORY_CLASSES = {
    "전체": None,
    "자전거": "bicycle",
    "사람": "person",
    "자동차": "car",
}
CLASS_LABELS = {"bicycle": "자전거", "person": "사람", "car": "자동차"}

PAGE_STYLE = """
<style>
    .block-container {
        max-width: 1400px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1 {
        font-size: 32px;
        font-weight: 700;
    }

    div.stButton > button {
        border-radius: 8px;
        height: 45px;
        font-weight: 600;
    }
</style>
"""


def render_upload():
    st.set_page_config(page_title="객체 탐지 스튜디오", page_icon="📷", layout="wide")
    st.markdown(PAGE_STYLE, unsafe_allow_html=True)
    st.title("📷 객체 탐지 스튜디오")
    return st.file_uploader(
        "분석할 이미지를 업로드하세요.",
        type=["jpg", "jpeg", "png"],
        max_upload_size=10,
    )


def select_category(category):
    st.session_state.selected_category = category


def render_category_buttons():
    selected_category = st.session_state.selected_category
    columns = st.columns(len(CATEGORY_CLASSES))

    for column, category in zip(columns, CATEGORY_CLASSES):
        button_type = "secondary"
        if category == selected_category:
            button_type = "primary"

        column.button(
            category,
            key=f"category_{category}",
            type=button_type,
            width="stretch",
            on_click=select_category,
            args=(category,),
        )

    return CATEGORY_CLASSES[selected_category]


def render_results(image, selected_objects):
    annotated_image = image.copy()
    draw = ImageDraw.Draw(annotated_image)
    line_width = max(2, min(image.size) // 220)

    for detected_object in selected_objects:
        left, top, right, bottom = detected_object["box"]
        draw.rectangle(
            (left, top, right - 1, bottom - 1),
            outline="#19dc82",
            width=line_width,
        )

    st.markdown(f"**{st.session_state.selected_category} · {len(selected_objects)}개**")
    st.image(annotated_image, caption="탐지 결과", width="stretch")

    if not selected_objects:
        st.info("탐지된 객체가 없습니다")
        return

    st.subheader("추출 미리 보기")
    columns = st.columns(3)
    image_pixels = np.asarray(image)
    label_counts = {}
    preview_index = 0

    # 객체 하나씩 잘라 각 PNG와 해당 객체의 이름을 함께 표시합니다.
    for detected_object in selected_objects:
        png_images = crop_objects_to_png(image_pixels, [detected_object["box"]])
        if not png_images:
            continue

        name = detected_object["name"]
        label = CLASS_LABELS.get(name, name)
        count = label_counts.get(label, 0) + 1
        label_counts[label] = count

        column = columns[preview_index % len(columns)]
        column.image(png_images[0], caption=f"{label} {count}", width="stretch")
        preview_index += 1
