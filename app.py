import os
from math import ceil, floor
from threading import Lock

import streamlit as st
from PIL import Image, ImageOps

from ui import render_category_buttons, render_results, render_upload


@st.cache_resource
def load_model():
    # 실행 중 라이브러리 자동 설치를 끕니다.
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")
    from ultralytics import YOLO

    model = YOLO("yolo11n.pt")
    return model, Lock()


def detect_objects(image):
    model_image = image
    if max(image.size) > 1600:
        model_image = image.copy()
        model_image.thumbnail((1600, 1600))

    model, model_lock = load_model()
    with model_lock:
        results = model.predict(model_image, conf=0.20, imgsz=960, device="cpu", verbose=False)

    result = results[0]
    detected_objects = []
    # 축소 이미지에서 찾은 좌표를 원본 이미지 기준으로 되돌립니다.
    scale_x = image.width / model_image.width
    scale_y = image.height / model_image.height
    coordinates = result.boxes.xyxy.tolist()
    class_ids = result.boxes.cls.tolist()

    for box, class_id in zip(coordinates, class_ids):
        x1, y1, x2, y2 = box
        left = max(0, floor(x1 * scale_x))
        top = max(0, floor(y1 * scale_y))
        right = min(image.width, ceil(x2 * scale_x))
        bottom = min(image.height, ceil(y2 * scale_y))

        if left < right and top < bottom:
            detected_objects.append({
                "name": result.names[int(class_id)],
                "box": (left, top, right, bottom),
            })

    return detected_objects


def analyze_upload(uploaded_file):
    try:
        with Image.open(uploaded_file, formats=["JPEG", "PNG"]) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
    except (OSError, Image.DecompressionBombError, ImportError):
        return None, [], "이미지를 읽을 수 없습니다. 정상적인 JPG 또는 PNG 파일을 선택하세요."

    try:
        with st.spinner("사진에서 객체를 찾는 중입니다."):
            detected_objects = detect_objects(image)
    except (OSError, RuntimeError):
        return image, [], "탐지를 실행하지 못했습니다. 모델 파일과 인터넷 연결을 확인하세요."

    return image, detected_objects, None


uploaded_file = render_upload()

if uploaded_file is None:
    st.session_state.pop("current_upload", None)
    st.stop()

current_upload = st.session_state.get("current_upload")
if current_upload is None or current_upload["file_id"] != uploaded_file.file_id:
    image, detected_objects, error = analyze_upload(uploaded_file)
    current_upload = {
        "file_id": uploaded_file.file_id,
        "image": image,
        "objects": detected_objects,
        "error": error,
    }
    st.session_state.current_upload = current_upload
    st.session_state.selected_category = "전체"

if current_upload["error"] is not None:
    st.error(current_upload["error"])
    st.stop()

selected_class = render_category_buttons()
selected_objects = []
for detected_object in current_upload["objects"]:
    if selected_class is None or detected_object["name"] == selected_class:
        selected_objects.append(detected_object)

render_results(current_upload["image"], selected_objects)
