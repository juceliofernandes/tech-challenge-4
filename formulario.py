import streamlit as st

import modelo

PORTUGUESE_MAP = {
    0: "Abaixo do Peso",
    1: "Peso Normal",
    2: "Sobrepeso Nível I",
    3: "Sobrepeso Nível II",
    4: "Obesidade Tipo I",
    5: "Obesidade Tipo II",
    6: "Obesidade Tipo III",
}


def render():
    """Renderiza a aba de predição individual. A lógica do formulário é
    idêntica à versão original com Docker/API; a única mudança é que a
    predição agora roda em memória, dentro do próprio processo do
    Streamlit, usando o módulo modelo.py (sem chamada HTTP para uma API
    Flask separada)."""

    st.title("🩺 Sistema de Auxílio de Diagnóstico - Obesidade")
    st.write(
        "Esta ferramenta auxilia a equipe médica a prever a classificação de "
        "peso corporal com base em métricas clínicas, hábitos e o cálculo "
        "automático do **IMC**."
    )

    # Treina (ou recupera do cache) o modelo assim que a aba é aberta, para
    # que o formulário já tenha o modelo pronto quando o usuário submeter.
    modelo_rf, scaler, features = modelo.treinar_modelo()

    with st.form("paciente_form"):
        st.subheader("📋 Características Físicas e Biológicas")
        col1, col2 = st.columns(2)
        with col1:
            gender = st.radio("Gênero:", ["Feminino", "Masculino"])
            age = st.slider("Idade (anos):", 14, 100, 25)
            family_history = st.radio("Histórico familiar de sobrepeso?", ["Sim", "Não"])
        with col2:
            height = st.slider("Altura (metros):", 1.20, 2.20, 1.70, step=0.01)
            weight = st.slider("Peso (quilos):", 30.0, 200.0, 70.0, step=0.1)

        st.markdown("---")
        st.subheader("🥗 Hábitos Alimentares")
        col3, col4 = st.columns(2)
        with col3:
            favc = st.radio("Consome alimentos calóricos com frequência?", ["Sim", "Não"])
            fcvc = st.slider("Consumo de vegetais (1: raramente, 3: sempre):", 1, 3, 2)
            ncp = st.slider("Refeições principais por dia:", 1, 4, 3)
        with col4:
            caec = st.selectbox(
                "Consome lanches entre as refeições?",
                ["Não", "Às vezes", "Frequentemente", "Sempre"],
            )
            ch2o = st.slider("Consumo diário de água (1: <1L, 2: 1-2L, 3: >2L):", 1, 3, 2)
            scc = st.radio("Monitora a ingestão calórica diária?", ["Sim", "Não"])

        st.markdown("---")
        st.subheader("🏃‍♂️ Estilo de Vida e Atividades")
        col5, col6 = st.columns(2)
        with col5:
            smoke = st.radio("É fumante?", ["Sim", "Não"])
            calc = st.selectbox(
                "Com que frequência consome álcool?",
                ["Não", "Às vezes", "Frequentemente", "Sempre"],
            )
        with col6:
            faf = st.slider("Atividade física (0: nenhuma, 3: >5x/sem):", 0, 3, 1)
            tue = st.slider("Tempo diário em telas (0: 0-2h, 1: 3-5h, 2: >5h):", 0, 2, 1)
            mtrans = st.selectbox(
                "Transporte mais utilizado:",
                ["Carro", "Transporte Público", "Moto", "Bicicleta", "A pé"],
            )

        submitted = st.form_submit_button("Gerar Diagnóstico Clínico")

    if submitted:
        dados_usuario = {
            "Gender": gender,
            "Age": age,
            "Height": height,
            "Weight": weight,
            "family_history": family_history,
            "FAVC": favc,
            "FCVC": fcvc,
            "NCP": ncp,
            "CAEC": caec,
            "SMOKE": smoke,
            "CH2O": ch2o,
            "SCC": scc,
            "FAF": faf,
            "TUE": tue,
            "CALC": calc,
            "MTRANS": mtrans,
        }

        with st.spinner("Calculando predição..."):
            try:
                pred, probabilidades = modelo.prever(dados_usuario, modelo_rf, scaler, features)
                probabilidade_diagnostico = probabilidades[pred] * 100

                st.subheader("Resultado da predição")
                diagnostico = PORTUGUESE_MAP[pred]
                st.write(f"**Classificação sugerida pelo modelo:** {diagnostico}.")
                st.write(
                    f"**Probabilidade estimada para esta categoria:** {probabilidade_diagnostico:.0f}%."
                )

                if pred in (2, 3):
                    risco_geral = sum(probabilidades[classe] for classe in (2, 3)) * 100
                    st.write(
                        f"**Probabilidade combinada de sobrepeso (níveis I e II):** {risco_geral:.0f}%."
                    )
                elif pred in (4, 5, 6):
                    risco_geral = (
                        sum(probabilidades[classe] for classe in (4, 5, 6)) * 100
                    )
                    st.write(
                        f"**Probabilidade combinada de obesidade (tipos I, II e III):** {risco_geral:.0f}%."
                    )

                alternativas = sorted(
                    [
                        (classe, prob)
                        for classe, prob in probabilidades.items()
                        if classe != pred and prob * 100 >= 10
                    ],
                    key=lambda x: x[1],
                    reverse=True,
                )[:3]

                if alternativas:
                    st.write("**Outras classificações com probabilidade relevante:**")
                    for classe, prob in alternativas:
                        st.write(f"- {PORTUGUESE_MAP[classe]} … {prob * 100:.0f}%.")

                outras = []
                for classe, prob in probabilidades.items():
                    if classe != pred:
                        nome = PORTUGUESE_MAP[classe]
                        pct = prob * 100
                        outras.append(f"{nome} ({pct:.0f}%)")
                outras_str = "; ".join(outras)
                tooltip_html = f"""
                <details>
                <summary>O que significa este resultado?</summary>
                O modelo foi calibrado em 2 111 pacientes. Uma probabilidade de {probabilidade_diagnostico:.0f}% significa que, em estudos de validação, **≈ {probabilidade_diagnostico:.0f}%** dos casos com esses parâmetros do formulário realmente pertenciam à classe indicada. O restante seriam as probabilidades de estarem em alguma das outras 6 classes: {outras_str}.
                </details>
                """
                st.markdown(tooltip_html, unsafe_allow_html=True)

                st.caption(
                    "Resultado de apoio à decisão; confirmar com avaliação clínica."
                )

                # Guarda o IMC do paciente avaliado no session_state (usado
                # em outras partes do app, se você reativar comparações).
                st.session_state["paciente_imc"] = weight / (height ** 2)
                st.session_state["paciente_diagnostico"] = diagnostico

            except Exception as e:
                st.error(f"Não foi possível calcular a predição. Detalhes: {e}")
