# app.py
from dotenv import load_dotenv
from openai import OpenAI
import streamlit as st
import pandas as pd
import json
import re

load_dotenv()
client = OpenAI()

st.set_page_config(page_title="Origen probable por nombre y gustos", page_icon="🌎", layout="centered")
st.title("🌎 Origen probable por nombre y comida favorita")
st.write("Ingresa los datos y te doy **5 países** más probables.")

# Inputs
col1, col2 = st.columns(2)
with col1:
    first_name = st.text_input("Primer nombre", placeholder="p. ej., Juan")
with col2:
    last_name = st.text_input("Primer apellido", placeholder="p. ej., Pérez")
food = st.text_input("Comida favorita", placeholder="p. ej., sushi")

with st.expander("⚙️ Opciones avanzadas"):
    model = st.selectbox("Modelo", ["gpt-4o-2024-08-06", "gpt-4o", "gpt-4o-mini-2024-07-18"], index=0)
    temperature = st.slider("Temperatura", 0.0, 1.0, 0.4, 0.01)

def clean_string(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())

def build_user_prompt(first: str, last: str, fav_food: str) -> str:
    return (
        "Dame una lista de los 5 países más posibles de donde proviene una persona "
        f"que se llame '{first} {last}' y que su comida favorita es '{fav_food}'. "
        "Devuélvela como una tabla con país, probabilidad (0-1) y breve justificación. Sé conciso."
    )

# Compatibility helpers
def extract_text(resp) -> str:
    """Prefer resp.output_text; fall back to legacy structure."""
    try:
        return resp.output_text
    exc
