import streamlit as st

import analitico
import formulario

st.set_page_config(page_title="Sistema de Predição de Obesidade", layout="wide")

aba_predicao, aba_analitico = st.tabs(["🩺 Predição", "📊 Painel Analítico"])

with aba_predicao:
    formulario.render()

with aba_analitico:
    analitico.render()
