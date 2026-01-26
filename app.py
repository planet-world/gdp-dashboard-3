import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Analisi Dati Excel", layout="wide")

st.title("📊 Database Web con Analisi Temporale")

@st.cache_data
def carica_dati():
    try:
        df = pd.read_excel("test.xlsx")
        for col in df.columns:
            if df[col].dtype == 'object':
                try:
                    df[col] = pd.to_datetime(df[col])
                except:
                    pass
        return df
    except FileNotFoundError:
        st.error("File 'test.xlsx' non trovato.")
        return pd.DataFrame()

try:
    df_base = carica_dati()
    
    if not df_base.empty:
        # --- SIDEBAR PER FILTRI ---
        st.sidebar.header("Parametri di Ricerca")
        
        colonne_data = df_base.select_dtypes(include=['datetime64']).columns.tolist()
        if colonne_data:
            col_data = colonne_data[0]
            min_d = df_base[col_data].min().to_pydatetime()
            max_d = df_base[col_data].max().to_pydatetime()
            
            periodo = st.sidebar.slider("Seleziona Periodo", min_d, max_d, (min_d, max_d))
            df_filtrato = df_base[(df_base[col_data] >= periodo[0]) & (df_base[col_data] <= periodo[1])]
            
            # --- NUOVO: SELETTORE FREQUENZA ---
            frequenza_opzioni = {'Giornaliero': 'D', 'Settimanale': 'W', 'Mensile': 'ME', 'Trimestrale': 'QE'}
            freq_label = st.sidebar.selectbox("Aggrega dati per:", list(frequenza_opzioni.keys()))
            freq_code = frequenza_opzioni[freq_label]
        else:
            df_filtrato = df_base.copy()
            st.sidebar.warning("Nessuna colonna Data rilevata.")

        ricerca = st.sidebar.text_input("Cerca parola chiave:")
        if ricerca:
            df_filtrato = df_filtrato[df_filtrato.astype(str).apply(lambda x: x.str.contains(ricerca, case=False)).any(axis=1)]

        colonne_numeriche = df_filtrato.select_dtypes(include=['number']).columns.tolist()
        
        if colonne_numeriche:
            st.subheader(f"💡 Medie del Periodo (Aggregazione {freq_label})")
            
            # --- AREA GRAFICO ---
            colonne_grafico = st.multiselect("Scegli le colonne da graficare:", colonne_numeriche, default=colonne_numeriche[:1])
            finestra = st.sidebar.number_input(f"Finestra Media Mobile ({freq_label})", min_value=1, max_value=50, value=3)
            mostra_trend = st.checkbox("Mostra linea del Trend (Media Mobile)", value=True)

            if colonne_grafico and colonne_data:
                # Prepariamo i dati raggruppati
                # Raggruppiamo per la frequenza scelta e calcoliamo la media dei valori in quel periodo
                df_resampled = df_filtrato.set_index(col_data)[colonne_grafico].resample(freq_code).mean().reset_index()
                
                # Creazione grafico base
                fig = px.line(df_resampled, 
                             x=col_data, 
                             y=colonne_grafico, 
                             markers=True,
                             title=f"Andamento {freq_label}",
                             template="plotly_white")

                if mostra_trend:
                    for col_nome in colonne_grafico:
                        nome_media = f"Trend {col_nome}"
                        # Calcolo media mobile sui dati già aggregati
                        df_resampled[nome_media] = df_resampled[col_nome].rolling(window=finestra, min_periods=1, center=True).mean()
                        
                        fig.add_scatter(x=df_resampled[col_data], 
                                       y=df_resampled[nome_media], 
                                       mode='lines', 
                                       name=f"{nome_media} ({finestra} p.)",
                                       line=dict(dash='dash', width=3))

                st.plotly_chart(fig, use_container_width=True)

        # --- TABELLA DATI ---
        st.subheader("📋 Anteprima Dati Filtrati (Dettaglio)")
        st.dataframe(df_filtrato, use_container_width=True)

except Exception as e:
    st.error(f"Errore tecnico: {e}")