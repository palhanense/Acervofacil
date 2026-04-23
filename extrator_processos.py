import os
import re
import pandas as pd
from docx import Document
import openpyxl

# Expressão Regular para o número CNJ: NNNNNNN-DD.AAAA.J.TR.OOOO
# Esta regex captura o formato com ou sem pontuação (.-)
# NNNNNNN: 7 dígitos (corresponde ao número sequencial)
# DD: 2 dígitos (dígitos verificadores)
# AAAA: 4 dígitos (ano)
# J: 1 dígito (órgão do judiciário)
# TR: 2 dígitos (tribunal)
# OOOO: 4 dígitos (unidade de origem)
# Total: 20 dígitos numéricos

# Regex robusta que aceita variações de separadores e espaços
# Ela foca na estrutura numérica do CNJ
REGEX_CNJ = re.compile(r'\b\d{7}[-.\s]?\d{2}[-.\s]?\d{4}[-.\s]?\d[-.\s]?\d{2}[-.\s]?\d{4}\b')

def extrair_texto_docx(caminho_arquivo):
    """Extrai texto de arquivos .docx"""
    try:
        doc = Document(caminho_arquivo)
        texto = []
        # Texto dos parágrafos
        for paragrafo in doc.paragraphs:
            texto.append(paragrafo.text)
        # Texto das tabelas
        for tabela in doc.tables:
            for linha in tabela.rows:
                for celula in linha.cells:
                    texto.append(celula.text)
        # Texto dos cabeçalhos e rodapés
        for section in doc.sections:
            for header in [section.header, section.footer]:
                for p in header.paragraphs:
                    texto.append(p.text)
        return "\n".join(texto)
    except Exception as e:
        print(f"Erro ao ler DOCX {caminho_arquivo}: {e}")
        return ""

def extrair_texto_excel(caminho_arquivo):
    """Extrai texto de arquivos .xlsx e .xls"""
    try:
        # Tenta ler todas as abas
        excel_data = pd.read_excel(caminho_arquivo, sheet_name=None, dtype=str)
        texto = []
        for sheet_name, df in excel_data.items():
            # Converte todo o conteúdo do dataframe em uma única string
            # Substitui NaN por string vazia para evitar erros
            texto.append(df.fillna('').to_string(index=False))
        return "\n".join(texto)
    except Exception as e:
        print(f"Erro ao ler Excel {caminho_arquivo}: {e}")
        return ""

def limpar_e_formatar(numero):
    """Remove espaços extras e padroniza o número para o formato CNJ com pontos/traços"""
    # Remove tudo que não for número
    apenas_numeros = re.sub(r'\D', '', numero)
    if len(apenas_numeros) == 20:
        # Formata: NNNNNNN-DD.AAAA.J.TR.OOOO
        return f"{apenas_numeros[:7]}-{apenas_numeros[7:9]}.{apenas_numeros[9:13]}.{apenas_numeros[13:14]}.{apenas_numeros[14:16]}.{apenas_numeros[16:]}"
    return numero.strip()

def processar_arquivos(diretorio_entrada, arquivo_saida):
    processos_encontrados = set() # Usar set para evitar duplicados
    
    formatos_suportados = ('.docx', '.xlsx', '.xls')
    
    print(f"Iniciando varredura no diretório: {diretorio_entrada}")
    
    # Verifica se o diretório existe
    if not os.path.exists(diretorio_entrada):
        print(f"Erro: O diretório '{diretorio_entrada}' não foi encontrado.")
        return

    for raiz, dirs, arquivos in os.walk(diretorio_entrada):
        for arquivo in arquivos:
            if arquivo.lower().endswith(formatos_suportados):
                caminho_completo = os.path.join(raiz, arquivo)
                print(f"Processando: {arquivo}")
                
                conteudo = ""
                if arquivo.lower().endswith('.docx'):
                    conteudo = extrair_texto_docx(caminho_completo)
                elif arquivo.lower().endswith(('.xlsx', '.xls')):
                    conteudo = extrair_texto_excel(caminho_completo)
                
                # Encontrar todos os padrões no conteúdo
                matches = REGEX_CNJ.findall(conteudo)
                for match in matches:
                    processos_encontrados.add(limpar_e_formatar(match))

    # Salvar resultados
    if processos_encontrados:
        with open(arquivo_saida, 'w', encoding='utf-8') as f:
            for proc in sorted(list(processos_encontrados)):
                f.write(f"{proc}\n")
        print(f"\nSucesso! {len(processos_encontrados)} números de processos únicos salvos em: {arquivo_saida}")
    else:
        print("\nNenhum número de processo encontrado nos arquivos.")

if __name__ == "__main__":
    # CONFIGURAÇÕES:
    # 1. Coloque seus arquivos na pasta definida em PASTA_ARQUIVOS
    # 2. O resultado será salvo no ARQUIVO_RESULTADO
    PASTA_ARQUIVOS = './documentos' 
    ARQUIVO_RESULTADO = 'processos_extraidos.txt'
    
    # Cria a pasta se não existir
    if not os.path.exists(PASTA_ARQUIVOS):
        os.makedirs(PASTA_ARQUIVOS)
        print(f"Pasta '{PASTA_ARQUIVOS}' criada. Coloque seus arquivos nela e rode o script novamente.")
    else:
        processar_arquivos(PASTA_ARQUIVOS, ARQUIVO_RESULTADO)
