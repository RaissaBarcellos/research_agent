from models import ResearchProblem
from llm import call_llm
from rag import load_knowledge

def run_pipeline(input_data):
    rp = ResearchProblem(**input_data)

    knowledge = load_knowledge()

    prompt = f"""
        Você é um especialista em metodologia científica.
        Seja rigoroso metodologicamente e utilize terminologia acadêmica.
        Evite respostas genéricas.
        Base de conhecimento:
        {knowledge}


        Problema de pesquisa:
        Pergunta: {rp.question}
        Objetivo: {rp.objective}
        Área: {rp.area}

        Responda de forma estruturada:

        1. Tipo de pesquisa (exploratória, descritiva, explicativa)
        2. Abordagem (qualitativa, quantitativa ou mista)
        3. Método recomendado (ex: DSR, estudo de caso, survey, experimento, quali-quantitativo, quasi-experimento, etnografia, grounded theory, metodos mistos, grounded theory, fenomenologia, análise de conteúdo, etc)
        4. Desenho de pesquisa (detalhado)
        5. Justificativa metodológica (explique por que essa escolha é adequada)
        6. Possíveis limitações
        7. Métodos alternativos (opcional)

        Seja claro, técnico e fundamentado.

        Exemplo:

        Pergunta: Como usuários interagem com chatbots governamentais?
        Objetivo: analisar experiência do usuário

        Resposta esperada:
        - Tipo: exploratória
        - Abordagem: qualitativa
        - Método: estudo de caso
        ...

        Agora analise:

        Pergunta: {rp.question}
        Objetivo: {rp.objective}
        Área: {rp.area}
        """
    


    return call_llm(prompt + "\nResponda em formato estruturado e bem organizado.")