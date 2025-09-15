import sqlite3
import re
from datetime import datetime, timedelta

def parse_colaboradores(file_path):
    """
    Analisa o arquivo de colaboradores e retorna uma lista de dicionários.
    Cada dicionário contém o CPF, nome e ID do colaborador.
    """
    print("Analisando arquivo de colaboradores...")
    colaboradores = []
    try:
        with open(file_path, 'r', encoding='latin-1') as f:
            for line in f:
                parts = line.strip().split('[')
                if len(parts) >= 4:
                    cpf = parts[1]
                    nome = parts[2].strip()
                    # O ID do colaborador parece ser a parte final da linha
                    match = re.search(r'\[(\d+)', line)
                    if match:
                        id_colaborador = match.group(1)
                        colaboradores.append({
                            'cpf': cpf,
                            'nome': nome,
                            'id_colaborador': id_colaborador
                        })
    except FileNotFoundError:
        print(f"Erro: Arquivo '{file_path}' não encontrado.")
    return colaboradores

def parse_batidas(file_path):
    """
    Analisa o arquivo de batidas, agrupando-as por colaborador e data.
    Retorna um dicionário aninhado {id_colaborador: {data: [batidas]}}.
    """
    print("Analisando arquivo de batidas...")
    batidas_por_dia = {}
    try:
        with open(file_path, 'r', encoding='latin-1') as f:
            for line in f:
                # O registro que contém a batida parece ter pelo menos 21 caracteres
                # e seguir um padrão de data e hora.
                if len(line.strip()) >= 21:
                    try:
                        data_str = line[10:18]  # Ex: 09082025
                        hora_str = line[19:22]  # Ex: 1755
                        id_colaborador = line[22:34].strip()

                        # Verifica se a data e a hora são numéricas
                        if not data_str.isdigit() or not hora_str.isdigit():
                            continue

                        # Formata a data e hora
                        print(data_str)
                        data_obj = datetime.strptime(data_str, '%d%m%Y').strftime('%d-%m-%Y')
                        print(data_obj)
                        hora_obj = datetime.strptime(hora_str, '%H%M').strftime('%H:%M')
                        
                        if id_colaborador not in batidas_por_dia:
                            batidas_por_dia[id_colaborador] = {}
                        if data_obj not in batidas_por_dia[id_colaborador]:
                            batidas_por_dia[id_colaborador][data_obj] = []
                        
                        batidas_por_dia[id_colaborador][data_obj].append(hora_obj)
                    except (ValueError, IndexError):
                        # Ignora linhas que não seguem o formato esperado
                        continue
    except FileNotFoundError:
        print(f"Erro: Arquivo '{file_path}' não encontrado.")
    return batidas_por_dia

def criar_tabelas(conn):
    """Cria as tabelas no banco de dados SQLite."""
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS colaboradores (
            id_colaborador TEXT PRIMARY KEY,
            cpf TEXT NOT NULL,
            nome TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS batidas (
            id_colaborador TEXT NOT NULL,
            data TEXT NOT NULL,
            batida1 TEXT,
            batida2 TEXT,
            batida3 TEXT,
            batida4 TEXT,
            PRIMARY KEY (id_colaborador, data),
            FOREIGN KEY (id_colaborador) REFERENCES colaboradores(id_colaborador)
        )
    ''')
    conn.commit()
    print("Tabelas 'colaboradores' e 'batidas' prontas para uso.")

def inserir_dados_colaboradores(conn, colaboradores):
    """Insere os dados dos colaboradores na tabela."""
    cursor = conn.cursor()
    cursor.executemany('''
        INSERT OR REPLACE INTO colaboradores (id_colaborador, cpf, nome)
        VALUES (?, ?, ?)
    ''', [(c['id_colaborador'], c['cpf'], c['nome']) for c in colaboradores])
    conn.commit()
    print(f"{len(colaboradores)} colaboradores importados com sucesso.")

def inserir_dados_batidas(conn, batidas_por_dia):
    """Insere as batidas agrupadas na tabela."""
    cursor = conn.cursor()
    count = 0
    for id_colaborador, dias in batidas_por_dia.items():
        for data, batidas in dias.items():
            batidas.sort() # Garante a ordem cronológica
            
            # Adiciona batidas faltantes se houver menos de 4
            batidas.extend([None] * (4 - len(batidas)))
            
            cursor.execute('''
                INSERT OR REPLACE INTO batidas (id_colaborador, data, batida1, batida2, batida3, batida4)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (id_colaborador, data, batidas[0], batidas[1], batidas[2], batidas[3]))
            count += 1
    conn.commit()
    print(f"{count} registros de batidas importados com sucesso.")

def calcular_horas_dia(entrada1, saida1, entrada2, saida2):
    """Calcula a quantidade de horas trabalhadas no dia."""
    total_minutos = 0
    
    if entrada1 and saida1:
        e1 = datetime.strptime(entrada1, '%H:%M')
        s1 = datetime.strptime(saida1, '%H:%M')
        total_minutos += (s1 - e1).total_seconds() / 60
    
    if entrada2 and saida2:
        e2 = datetime.strptime(entrada2, '%H:%M')
        s2 = datetime.strptime(saida2, '%H:%M')
        total_minutos += (s2 - e2).total_seconds() / 60
        
    horas = int(total_minutos // 60)
    minutos = int(total_minutos % 60)
    
    return f"{horas:02d}:{minutos:02d}"

def gerar_espelho_ponto(conn, id_colaborador=None):
    """
    Gera e exibe o espelho de ponto para um colaborador específico ou para todos.
    O ID do colaborador no código corresponde ao número do PIS no arquivo.
    """
    cursor = conn.cursor()
    
    sql_query = '''
        SELECT c.nome, b.data, b.batida1, b.batida2, b.batida3, b.batida4
        FROM batidas b
        JOIN colaboradores c ON b.id_colaborador = c.id_colaborador
    '''
    
    if id_colaborador:
        sql_query += ' WHERE c.id_colaborador = ?'
        params = (id_colaborador,)
    else:
        params = ()

    sql_query += ' ORDER BY c.nome, b.data'
    
    cursor.execute(sql_query, params)
    
    current_colaborador = None
    
    for row in cursor.fetchall():
        nome, data, entrada_manha, saida_manha, entrada_tarde, saida_tarde = row
        
        if nome != current_colaborador:
            if current_colaborador:
                print("-" * 50)
            print(f"\nEspelho de Ponto de {nome.upper()}")
            print("-" * 50)
            print(f"{'Data':<12} | {'Entrada':<10} | {'Saída':<8} | {'Entrada':<10} | {'Saída':<8} | {'Horas do Dia'}")
            print("-" * 50)
            current_colaborador = nome

        horas_trabalhadas = calcular_horas_dia(entrada_manha, saida_manha, entrada_tarde, saida_tarde)
        
        print(f"{data:<12} | {entrada_manha or '':<10} | {saida_manha or '':<8} | {entrada_tarde or '':<10} | {saida_tarde or '':<8} | {horas_trabalhadas}")
    
    print("\nEspelho de ponto gerado com sucesso.")

def main_menu():
    """Exibe o menu principal e processa as escolhas do usuário."""
    colaboradores_file = 'rep_colaborador.txt'
    batidas_file = 'batidas.txt'
    db_file = 'ponto_eletronico.db'

    conn = sqlite3.connect(db_file)
    criar_tabelas(conn)

    while True:
        print("\n--- MENU DE PONTO ELETRÔNICO ---")
        print("1 - Importar dados dos colaboradores")
        print("2 - Importar dados das batidas")
        print("3 - Gerar espelho de ponto")
        print("4 - Sair")

        choice = input("Digite a opção desejada: ")

        if choice == '1':
            colaboradores_data = parse_colaboradores(colaboradores_file)
            if colaboradores_data:
                inserir_dados_colaboradores(conn, colaboradores_data)
        elif choice == '2':
            batidas_data = parse_batidas(batidas_file)
            if batidas_data:
                inserir_dados_batidas(conn, batidas_data)
        elif choice == '3':
            print("\nOpções de geração de espelho:")
            print("1 - Gerar para todos os colaboradores")
            print("2 - Gerar para um colaborador específico (por PIS)")
            
            sub_choice = input("Digite a opção desejada: ")
            if sub_choice == '1':
                gerar_espelho_ponto(conn)
            elif sub_choice == '2':
                pis = input("Digite o PIS do colaborador: ")
                gerar_espelho_ponto(conn, pis.strip())
            else:
                print("Opção inválida.")
        elif choice == '4':
            print("Saindo do programa. Até mais!")
            break
        else:
            print("Opção inválida. Por favor, escolha uma opção de 1 a 4.")

    conn.close()

if __name__ == '__main__':
    main_menu()
