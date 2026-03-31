import streamlit as st
from pipeline import run_pipeline

st.title("Research Method Agent")

question = st.text_area("Pergunta de pesquisa")
objective = st.text_area("Objetivo")
area = st.selectbox("Área", ["Computação", "Sociologia", "Psicologia", "Educação", "Saúde", "Outros"])

if st.button("Gerar"):
    result = run_pipeline({
        "question": question,
        "objective": objective,
        "area": area
    })

    st.markdown(result)