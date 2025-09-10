import sys

def parse_punch_card_data(file_path):
    """
    Analisa um arquivo de batidas de ponto e extrai os dados relevantes.
    
    O arquivo de texto é assumido ter um formato de largura fixa, onde:
    - Código do Funcionário: Posições 0 a 8 (9 caracteres)
    - Tipo de Registro: Posição 9 (1 caractere)
    - Data: Posições 10 a 17 (8 caracteres, no formato DDMMYYYY)
    - Hora: Posições 18 a 21 (4 caracteres, no formato HHMM)
    - PIS: Posições 22 a 33 (12 caracteres)
    
    Esta função retorna uma lista de dicionários, onde cada dicionário
    representa uma batida de ponto válida.
    """
    punches = []
    try:
        with open(file_path, 'r', encoding='ISO-8859-1') as f:
            lines = f.readlines()
            # Ignora a primeira linha, que é o cabeçalho
            for line in lines[1:]:
                # Remove espaços em branco e quebras de linha
                line = line.strip()
                # Verifica se a linha tem o tamanho esperado para um registro de batida com PIS
                if len(line) >= 34 and line[9] == '3':
                    try:
                        codigo = line[0:9]
                        data_raw = line[10:18]
                        hora_raw = line[18:22]
                        pis = line[22:34]

                        # Formata a data para DD/MM/YYYY
                        data_formatada = f"{data_raw[0:2]}/{data_raw[2:4]}/{data_raw[4:8]}"
                        
                        # Formata a hora para HH:MM
                        hora_formatada = f"{hora_raw[0:2]}:{hora_raw[2:4]}"

                        punches.append({
                            'codigo': codigo,
                            'pis': pis,
                            'data': data_formatada,
                            'hora': hora_formatada
                        })
                    except IndexError:
                        # Ignora linhas que não correspondem ao formato esperado
                        continue
    except FileNotFoundError:
        print(f"Erro: O arquivo '{file_path}' não foi encontrado.")
        sys.exit(1)

    return punches

def generate_markdown_table(data):
    """
    Gera uma tabela em formato Markdown a partir de uma lista de dados.
    """
    if not data:
        return "Nenhum dado válido de batidas de ponto foi encontrado."

    # Cabeçalho da tabela
    markdown_output = "| Código | PIS | Data | Hora |\n"
    markdown_output += "|---|---|---|---|\n"

    # Conteúdo da tabela
    for item in data:
        markdown_output += f"| {item['codigo']} | {item['pis']} | {item['data']} | {item['hora']} |\n"

    return markdown_output

def main():
    """
    Função principal para executar o processamento do arquivo.
    """
    # O nome do arquivo a ser processado
    input_file = "batidas.txt"
    output_file = "base_de_dados_batidas.md"

    print(f"Processando o arquivo '{input_file}'...")
    
    # Analisa o arquivo
    punches_data = parse_punch_card_data(input_file)
    
    # Gera a tabela em Markdown
    markdown_table = generate_markdown_table(punches_data)
    
    # Salva o resultado em um novo arquivo
    with open(output_file, 'w', encoding='ISO-8859-1') as f:
        f.write("# Base de Dados de Batidas de Ponto\n\n")
        f.write("A seguir, os dados extraídos do arquivo original, organizados em formato de tabela.\n\n")
        f.write(markdown_table)
        
    print(f"Processamento concluído. O arquivo '{output_file}' foi gerado com sucesso.")

if __name__ == "__main__":
    main()
