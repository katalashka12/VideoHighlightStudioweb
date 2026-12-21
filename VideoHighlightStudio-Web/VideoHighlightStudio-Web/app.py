from __future__ import annotations

import json
import tempfile
import zipfile
from pathlib import Path
from io import BytesIO

import streamlit as st

from video_highlight.analyzer import analyze
from video_highlight.export import write_results, export_clips

st.set_page_config(
    page_title="Video Highlight Studio",
    page_icon="🎬",
    layout="wide",
)

st.title("🎬 Video Highlight Studio")
st.caption("Загрузи видео, выбери триггеры и получи таймкоды и короткие клипы.")

with st.sidebar:
    st.header("Настройки анализа")
    sensitivity = st.slider("Чувствительность", 0.10, 0.95, 0.65, 0.05)
    min_duration = st.number_input("Минимальная длительность события (сек.)", 0.1, 30.0, 0.25, 0.05)
    merge_gap = st.number_input("Объединять события ближе (сек.)", 0.0, 30.0, 1.0, 0.1)
    before = st.number_input("Буфер до события (сек.)", 0.0, 60.0, 2.0, 0.5)
    after = st.number_input("Буфер после события (сек.)", 0.0, 60.0, 3.0, 0.5)
    export_video = st.checkbox("Создать отдельные видеофрагменты", value=True)
    reencode = st.checkbox("Перекодировать фрагменты (точнее границы)", value=False)

uploaded = st.file_uploader(
    "Выбери видеофайл",
    type=["mp4", "mov", "mkv", "avi", "webm"],
)

st.subheader("Триггеры")
c1, c2, c3 = st.columns(3)
with c1:
    volume = st.checkbox("Всплески громкости", value=True)
with c2:
    scene = st.checkbox("Смена сцен", value=True)
with c3:
    ml = st.checkbox("Крик, смех, аплодисменты, музыка (ML)", value=False)

st.info(
    "ML-режим требует скачанных весов AST AudioSet. В этой веб-версии он выключен по умолчанию; "
    "сначала можно проверить базовые детекторы громкости и смены сцен."
)

if uploaded is not None:
    st.video(uploaded)
    st.write(f"Файл: **{uploaded.name}** · {uploaded.size / (1024 * 1024):.1f} MB")

    if st.button("🔎 Анализировать видео", type="primary", use_container_width=True):
        triggers = []
        if volume:
            triggers.append("volume")
        if scene:
            triggers.append("scene")
        if ml:
            triggers.extend(["scream", "laugh", "applause", "music", "squeal"])

        if not triggers:
            st.warning("Выбери хотя бы один триггер.")
            st.stop()

        suffix = Path(uploaded.name).suffix or ".mp4"
        progress = st.status("Подготавливаю видео и запускаю анализ…", expanded=True)

        try:
            with tempfile.TemporaryDirectory(prefix="vhs_web_") as tmp:
                tmp_path = Path(tmp)
                video_path = tmp_path / f"input{suffix}"
                video_path.write_bytes(uploaded.getvalue())

                progress.write("Анализирую аудио и/или видеокадры…")
                events = analyze(
                    str(video_path),
                    triggers,
                    sensitivity=float(sensitivity),
                    merge_gap=float(merge_gap),
                    min_duration=float(min_duration),
                    model_dir="models/ast-audioset",
                )

                st.session_state["events"] = events
                st.session_state["source_name"] = uploaded.name
                st.session_state["clip_zip"] = None

                if export_video and events:
                    progress.write("Экспортирую найденные фрагменты…")
                    clips_dir = tmp_path / "clips"
                    clip_paths = export_clips(
                        str(video_path), events, str(clips_dir),
                        before=float(before), after=float(after),
                        reencode=bool(reencode),
                    )
                    memory_file = BytesIO()
                    with zipfile.ZipFile(memory_file, "w", zipfile.ZIP_DEFLATED) as archive:
                        for clip in clip_paths:
                            archive.write(clip, arcname=Path(clip).name)
                    st.session_state["clip_zip"] = memory_file.getvalue()

                progress.update(label="Анализ завершён", state="complete", expanded=False)

        except Exception as exc:
            progress.update(label="Не удалось завершить анализ", state="error")
            st.exception(exc)

if "events" in st.session_state:
    events = st.session_state["events"]
    st.divider()
    st.subheader("Результаты")
    st.metric("Найдено событий", len(events))

    if events:
        if hasattr(events, "to_dict"):
    st.write(events.to_dict(orient="records"))
else:
    st.write(events)
    else:
        st.warning("События не найдены. Попробуй снизить чувствительность или выбрать другие триггеры.")

    json_bytes = json.dumps(events, ensure_ascii=False, indent=2).encode("utf-8")
    st.download_button(
        "⬇️ Скачать таймкоды JSON",
        data=json_bytes,
        file_name="highlights.json",
        mime="application/json",
    )

    csv_buffer = BytesIO()
    import csv
    import io
    text_buffer = io.StringIO()
    writer = csv.DictWriter(text_buffer, fieldnames=["start", "end", "trigger", "confidence"])
    writer.writeheader()
    writer.writerows(events)
    st.download_button(
        "⬇️ Скачать таймкоды CSV",
        data=text_buffer.getvalue().encode("utf-8-sig"),
        file_name="highlights.csv",
        mime="text/csv",
    )

    if st.session_state.get("clip_zip"):
        st.download_button(
            "⬇️ Скачать ZIP с видеофрагментами",
            data=st.session_state["clip_zip"],
            file_name="video_highlights.zip",
            mime="application/zip",
            type="primary",
        )
