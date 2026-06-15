import sqlite3
import pandas as pd
import numpy as np
import json
from datetime import datetime

DB_PATH = "scout_historico.db"

# -- CONEXAO COM O BANCO -------------------------------------------------------
def carregar_dados():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM jogos", conn)
    conn.close()
    return df

# -- ANALISE GERAL -------------------------------------------------------------
def analise_geral(df):
    print("\n" + "="*55)
    print("  ANALISE GERAL — TODOS OS JOGOS")
    print("="*55)

    print(f"\nTotal de jogos analisados: {len(df)}")
    print(f"Periodo: {df['data'].min()} ate {df['data'].max()}")
    print(f"Adversarios unicos: {df['adversario'].nunique()}")

    print("\n-- Formacoes mais usadas pelos adversarios --")
    print(df['formacao'].value_counts().to_string())

    print("\n-- Posse de bola media por adversario --")
    print(df.groupby('adversario')['posse_adv'].mean().round(1).to_string())

    print("\n-- Estatisticas de posse --")
    print(f"  Media geral:   {df['posse_adv'].mean():.1f}%")
    print(f"  Maxima:        {df['posse_adv'].max():.1f}%")
    print(f"  Minima:        {df['posse_adv'].min():.1f}%")
    print(f"  Desvio padrao: {df['posse_adv'].std():.1f}%")

    print("\n-- Zonas de pressao mais comuns --")
    print(df['zona_pressao'].value_counts().to_string())

    print("\n-- Zonas fracas mais comuns --")
    print(df['zona_fraca'].value_counts().to_string())

    print("\n-- Estilos de jogo --")
    print(df['estilo'].value_counts().to_string())

    print("\n-- Compacidade media por adversario --")
    print(df.groupby('adversario')['compacidade'].mean().round(2).to_string())

# -- ANALISE POR ADVERSARIO ----------------------------------------------------
def analise_adversario(df, nome):
    filtro = df[df['adversario'].str.lower() == nome.lower()]
    if filtro.empty:
        print(f"\n[AVISO] Nenhum jogo encontrado para: {nome}")
        return

    print(f"\n" + "="*55)
    print(f"  ANALISE — {nome.upper()}")
    print("="*55)

    print(f"\nJogos analisados: {len(filtro)}")
    print(f"\n-- Formacoes usadas --")
    print(filtro['formacao'].value_counts().to_string())
    print(f"\n-- Evolucao da posse --")
    for _, row in filtro.iterrows():
        print(f"  {row['data']} -> {row['posse_adv']}% | {row['formacao']} | {row['estilo']}")
    print(f"\n-- Compacidade media: {filtro['compacidade'].mean():.2f}")
    print(f"-- Zona de pressao favorita: {filtro['zona_pressao'].mode()[0]}")
    print(f"-- Zona fraca mais recorrente: {filtro['zona_fraca'].mode()[0]}")

# -- EVOLUCAO TEMPORAL ---------------------------------------------------------
def evolucao_temporal(df):
    print("\n" + "="*55)
    print("  EVOLUCAO TEMPORAL DOS JOGOS")
    print("="*55)

    df_sorted = df.sort_values('data')
    print("\n-- Posse por jogo (ordem cronologica) --")
    for _, row in df_sorted.iterrows():
        barra = "|" * int(row['posse_adv'] / 5)
        print(f"  {row['data'][:16]} | {row['adversario']:<15} | {barra} {row['posse_adv']}%")

# -- RESUMO EXECUTIVO ----------------------------------------------------------
def resumo_executivo(df):
    print("\n" + "="*55)
    print("  RESUMO EXECUTIVO")
    print("="*55)

    formacao_dominante = df['formacao'].mode()[0]
    adversario_mais_posse = df.loc[df['posse_adv'].idxmax(), 'adversario']
    adversario_menos_posse = df.loc[df['posse_adv'].idxmin(), 'adversario']

    print(f"\nFormacao adversaria mais comum: {formacao_dominante}")
    print(f"Adversario com mais posse:      {adversario_mais_posse} ({df['posse_adv'].max()}%)")
    print(f"Adversario com menos posse:     {adversario_menos_posse} ({df['posse_adv'].min()}%)")
    print(f"Media geral de posse adversaria: {df['posse_adv'].mean():.1f}%")
    print(f"Zona mais explorada:            {df['zona_pressao'].mode()[0]}")
    print(f"Zona fraca mais recorrente:     {df['zona_fraca'].mode()[0]}")

# -- MAIN ----------------------------------------------------------------------
if __name__ == "__main__":
    df = carregar_dados()

    if df.empty:
        print("[AVISO] Nenhum jogo encontrado no banco de dados.")
        print("Processe ao menos um video primeiro.")
    else:
        analise_geral(df)
        evolucao_temporal(df)
        resumo_executivo(df)

        # Analise especifica por adversario (edita o nome abaixo)
        # analise_adversario(df, "paraguai")