import streamlit as st
import pandas as pd

# Configuração da página
st.set_page_config(page_title="Gestão de Ocupação Única", layout="wide")

st.title("📊 Monitor de Ocupação por Unidade e Categoria")
st.markdown("""
Neste painel, a contagem de tipos reflete o número de **unidades** ocupadas por cada categoria, 
garantindo que a soma dos tipos seja igual ao total de unidades ocupadas.
""")

uploaded_file = st.file_uploader("Carregue a planilha de acessos (CSV)", type="csv")

if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
        df['Timestamp'] = pd.to_datetime(df['Data'] + ' ' + df['Hora'], dayfirst=True)
        
        # 1. Filtro de eventos válidos
        status_validos = ['Entrada autorizada', 'Saída autorizada']
        df_log = df[df['Situação'].isin(status_validos)].copy()
        df_log = df_log.sort_values(by='Timestamp', ascending=False)

        # 2. Determinar o último estado de cada pessoa em cada unidade
        ultimo_evento_pessoa = df_log.drop_duplicates(subset=['Unidades', 'Pessoa'], keep='first')

        # 3. Identificar unidades ocupadas (onde pelo menos 1 pessoa deu entrada e não saiu)
        unidades_ocupadas_detalhe = ultimo_evento_pessoa[ultimo_evento_pessoa['Situação'] == 'Entrada autorizada']
        
        # 4. Lógica de "Tipo Único" por Unidade:
        # Se uma unidade tem Morador e Visitante, precisamos escolher um para a contagem não duplicar a unidade.
        # Definimos uma ordem de prioridade para a contagem: 1. Morador, 2. Prestador, 3. Visitante, 4. Outros
        prioridade = {'Morador': 1, 'Prestador de serviço': 2, 'Funcionário': 3, 'Visitante': 4}
        
        unidades_ocupadas_detalhe['Prioridade'] = unidades_ocupadas_detalhe['Tipo'].map(prioridade).fillna(5)
        
        # Para cada unidade, pegamos o tipo com maior prioridade (menor número)
        contagem_por_unidade = unidades_ocupadas_detalhe.sort_values('Prioridade').drop_duplicates(subset='Unidades')
        
        # Contagem final por tipo (Baseada em UNIDADES)
        resumo_tipos_unidades = contagem_por_unidade['Tipo'].value_counts()

        # 5. Lista Geral de Unidades (para saber quem está vazio)
        todas_unidades = df_log['Unidades'].unique()
        lista_ocupadas = contagem_por_unidade['Unidades'].tolist()

        # --- Interface Visual ---

        # Métricas Principais
        st.subheader("🏠 Resumo de Ocupação (Unidades)")
        col_u1, col_u2, col_u3 = st.columns(3)
        total_unid = len(todas_unidades)
        qtd_ocupadas = len(lista_ocupadas)
        
        col_u1.metric("Total de Unidades", total_unid)
        col_u2.metric("Unidades Ocupadas (Total)", qtd_ocupadas)
        col_u3.metric("Unidades Vazias", total_unid - qtd_ocupadas)

        st.divider()

        # Nova contagem solicitada: Unidades por Tipo
        st.subheader("🏢 Unidades Ocupadas por Categoria")
        if not resumo_tipos_unidades.empty:
            cols = st.columns(len(resumo_tipos_unidades))
            for i, (tipo, total) in enumerate(resumo_tipos_unidades.items()):
                cols[i].metric(f"Unid. com {tipo}", f"{total}")
            st.caption("Nota: Se uma unidade tiver mais de um tipo de pessoa, ela é contabilizada apenas uma vez pela categoria de maior prioridade.")
        else:
            st.info("Nenhuma unidade ocupada no momento.")

        st.divider()

        # Tabela de Detalhes
        st.subheader("📋 Lista Geral de Unidades")
        
        registros_tabela = []
        for unid in todas_unidades:
            if unid in lista_ocupadas:
                info = contagem_por_unidade[contagem_por_unidade['Unidades'] == unid].iloc[0]
                registros_tabela.append({
                    "Unidade": unid,
                    "Situação": "🔴 Ocupada",
                    "Tipo Principal": info['Tipo'],
                    "Último Acesso": info['Pessoa'],
                    "Hora": info['Hora']
                })
            else:
                registros_tabela.append({
                    "Unidade": unid,
                    "Situação": "🟢 Livre",
                    "Tipo Principal": "-",
                    "Último Acesso": "-",
                    "Hora": "-"
                })

        df_final = pd.DataFrame(registros_tabela).sort_values(by="Unidade")
        st.dataframe(df_final, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Erro ao analisar dados: {e}")
else:
    st.info("Aguardando upload do arquivo CSV...")