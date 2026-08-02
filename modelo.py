"""
Treina o modelo de classificação de obesidade diretamente em memória, dentro
do próprio processo do Streamlit — usado no deploy do Streamlit Community
Cloud, onde não existe um container Flask/API separado.

A lógica de feature engineering replica exatamente o train.py e o api/app.py
originais (mesmos mapeamentos, mesmo random_state), então a predição gerada
aqui é equivalente à da arquitetura com Docker.
"""

from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

# Caminho do CSV relativo a ESTE arquivo (não ao diretório de trabalho do
# processo) — necessário porque no Streamlit Community Cloud o diretório de
# trabalho é sempre a raiz do repositório, não a pasta deste script.
CSV_PATH = Path(__file__).parent / "Obesity.csv"

TARGET_MAP = {
    "Insufficient_Weight": 0, "Normal_Weight": 1, "Overweight_Level_I": 2,
    "Overweight_Level_II": 3, "Obesity_Type_I": 4, "Obesity_Type_II": 5,
    "Obesity_Type_III": 6,
}

# Mapeamentos usados na hora de prever (o formulário envia rótulos em
# português; o modelo foi treinado com codificação numérica/inglesa)
BINARY_MAP_PT = {"Sim": 1, "Não": 0}
GENDER_MAP_PT = {"Feminino": 0, "Masculino": 1}
ORDINAL_MAP_PT = {"Não": 0, "Às vezes": 1, "Frequentemente": 2, "Sempre": 3}
TRANSPORTE_MAP_PT = {
    "Carro": "Automobile",
    "Transporte Público": "Public_Transportation",
    "Moto": "Motorbike",
    "Bicicleta": "Bike",
    "A pé": "Walking",
}


@st.cache_resource(show_spinner="Treinando o modelo de Machine Learning (só na primeira execução)...")
def treinar_modelo():
    """Treina o RandomForest a partir do Obesity.csv e devolve
    (modelo, scaler, lista_de_features). Fica em cache em memória para o
    restante da vida do processo — não precisa retreinar a cada interação."""

    df = pd.read_csv(CSV_PATH)

    # Arredondamento das colunas com ruído decimal (conforme o dicionário)
    for col in ["FCVC", "NCP", "CH2O", "FAF", "TUE"]:
        df[col] = df[col].round().astype(int)

    df["IMC"] = df["Weight"] / (df["Height"] ** 2)

    binary_map = {"yes": 1, "no": 0}
    df["family_history"] = df["family_history"].map(binary_map)
    df["FAVC"] = df["FAVC"].map(binary_map)
    df["SMOKE"] = df["SMOKE"].map(binary_map)
    df["SCC"] = df["SCC"].map(binary_map)
    df["Gender"] = df["Gender"].map({"Female": 0, "Male": 1})

    ordinal_map = {"no": 0, "Sometimes": 1, "Frequently": 2, "Always": 3}
    df["CAEC"] = df["CAEC"].map(ordinal_map)
    df["CALC"] = df["CALC"].map(ordinal_map)

    df = pd.get_dummies(df, columns=["MTRANS"], drop_first=True)

    df["Obesity"] = df["Obesity"].map(TARGET_MAP)

    X = df.drop("Obesity", axis=1)
    y = df["Obesity"]

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    features = X.columns.tolist()

    modelo = RandomForestClassifier(class_weight="balanced", random_state=42, n_estimators=100)
    modelo.fit(X_scaled, y)

    return modelo, scaler, features


def prever(dados_usuario, modelo, scaler, features):
    """Recebe o dicionário vindo do formulário (mesmo formato que antes ia
    para a API) e devolve (predicao_int, probabilidades_por_classe_dict)."""

    df = pd.DataFrame([dados_usuario])

    df["IMC"] = df["Weight"] / (df["Height"] ** 2)
    df["Gender"] = df["Gender"].map(GENDER_MAP_PT)
    df["family_history"] = df["family_history"].map(BINARY_MAP_PT)
    df["FAVC"] = df["FAVC"].map(BINARY_MAP_PT)
    df["SMOKE"] = df["SMOKE"].map(BINARY_MAP_PT)
    df["SCC"] = df["SCC"].map(BINARY_MAP_PT)
    df["CAEC"] = df["CAEC"].map(ORDINAL_MAP_PT)
    df["CALC"] = df["CALC"].map(ORDINAL_MAP_PT)
    df["MTRANS"] = df["MTRANS"].map(TRANSPORTE_MAP_PT)

    df = pd.get_dummies(df, columns=["MTRANS"])

    for col in features:
        if col not in df.columns:
            df[col] = 0
    df = df[features]

    X_scaled = scaler.transform(df)
    predicao = int(modelo.predict(X_scaled)[0])
    probabilidades = modelo.predict_proba(X_scaled)[0]
    probabilidades_por_classe = {
        int(classe): float(probabilidade)
        for classe, probabilidade in zip(modelo.classes_, probabilidades)
    }

    return predicao, probabilidades_por_classe
