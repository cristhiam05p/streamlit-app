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
    except Exception:
        try:
            return resp.output[0].content[0].text
        except Exception:
            return str(resp)

def extract_json_block(text: str) -> str:
    """Extract a plausible JSON object from text (removes triple-fenced blocks if present)."""
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)
    if fence:
        return fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start:end+1]
    return text

JSON_SCHEMA = {
    "name": "paises_probables",
    "schema": {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "minItems": 5,
                "maxItems": 5,
                "items": {
                    "type": "object",
                    "properties": {
                        "pais": {"type": "string"},
                        "probabilidad": {"type": "number"},
                        "razon": {"type": "string"}
                    },
                    "required": ["pais", "probabilidad", "razon"],
                    "additionalProperties": False
                }
            }
        },
        "required": ["items"],
        "additionalProperties": False
    },
    "strict": True
}

@st.cache_data(show_spinner=False)
def fetch_items(prompt_text: str, model_name: str, temp: float):
    """
    Try structured outputs (response_format + json_schema).
    If the SDK does not support it (TypeError), request plain JSON and parse it.
    Returns a list of dicts with keys: pais, probabilidad, razon.
    """
    try:
        resp = client.responses.create(
            model=model_name,
            input=prompt_text,
            temperature=temp,
            max_output_tokens=500,
            response_format={"type": "json_schema", "json_schema": JSON_SCHEMA},
        )
        data = json.loads(extract_text(resp))
        items = data.get("items", [])
        return items

    except TypeError as e:
        if "response_format" not in str(e):
            raise

        fallback_prompt = (
            prompt_text
            + "\n\nResponde **solo** con un JSON válido con la forma:\n"
              '{"items":[{"pais":"...","probabilidad":0.0,"razon":"..."}, ... 5 objetos ...]}'
        )
        resp = client.responses.create(
            model=model_name,
            input=fallback_prompt,
            temperature=max(0.1, min(temp, 0.5)),
            max_output_tokens=500,
        )
        raw = extract_text(resp)
        json_text = extract_json_block(raw)
        data = json.loads(json_text)
        return data.get("items", [])

submit = st.button("Analizar", type="primary", use_container_width=True)

if submit:
    first_name = clean_string(first_name)
    last_name = clean_string(last_name)
    food = clean_string(food)

    if not first_name or not last_name or not food:
        st.error("Completa **primer nombre**, **primer apellido** y **comida favorita**.")
        st.stop()

    user_prompt = build_user_prompt(first_name, last_name, food)

    with st.spinner("🔎 Consultando el modelo y preparando la tabla..."):
        try:
            items = fetch_items(user_prompt, model, temperature)

            for it in items:
                it["probabilidad"] = float(max(0.0, min(1.0, float(it.get("probabilidad", 0)))))
            items = sorted(items, key=lambda x: x["probabilidad"], reverse=True)

            if not items:
                st.warning("No obtuve elementos. Prueba de nuevo o reduce la temperatura.")
                st.stop()

            df = pd.DataFrame(items)
            df["probabilidad"] = (df["probabilidad"] * 100).round(1).astype(str) + "%"

            st.success("¡Listo! Abajo está la tabla de países más probables.")
            st.caption("Prompt enviado al modelo:")
            st.code(user_prompt, language="markdown")

            st.subheader("Resultados")
            st.dataframe(df, use_container_width=True)

        except json.JSONDecodeError:
            st.error("La respuesta no fue JSON válido. Intenta de nuevo o actualiza el SDK (`pip install -U openai`).")
        except Exception as e:
            st.error(f"Ocurrió un error al consultar el modelo: {e}")
