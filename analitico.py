import streamlit as st
import streamlit.components.v1 as components

# Link de "Publicar na Web" do Power BI, gerado pela equipe.
POWER_BI_URL = (
    "https://app.powerbi.com/view?r=eyJrIjoiMWVmYTJiM2EtN2FlYS00YTY4LTllMDQtZTQwMjhmNDQwZjU1IiwidCI6ImNhYjE5ZDQ3LWNiMzctNDQzMi1hZDEyLTU3M2M4ODI0MDFjMyJ9"
)


def render():
    """Renderiza a aba do painel analítico, embutindo o relatório Power BI
    construído pela equipe (em vez dos gráficos nativos do Streamlit)."""

    st.title("📊 Painel Analítico - Obesidade")
    st.write(
        "Visão agregada da base de pacientes, construída no Power BI pela equipe, "
        "para apoiar decisões clínicas."
    )
    st.warning(
        "⚠️ Os dados abaixo mostram **correlações observadas nesta amostra**, não "
        "relações de causa e efeito. Use como apoio à conversa com o paciente, não "
        "como diagnóstico isolado."
    )

    components.iframe(POWER_BI_URL, height=750, scrolling=True)

    st.caption(
        f"Se o painel não carregar corretamente aqui, [abra em uma nova aba]({POWER_BI_URL})."
    )
