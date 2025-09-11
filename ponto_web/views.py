from django.shortcuts import render
from django.http import HttpResponse
from .models import Colaborador, Batida
from datetime import datetime
import json
from django.db.models import F
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt

# Função para renderizar a página inicial
def index(request):
    return render(request, 'ponto_web/index.html')

# Função para importar os arquivos de colaboradores e batidas
@csrf_exempt
def importar_arquivos(request):
    print("Iniciando importação de arquivos...")        
    if request.method == 'POST':
        try:
            colaboradores_file = request.FILES.get('colaboradores_file')
            batidas_file = request.FILES.get('batidas_file')
            
            #if colaboradores_file:
            importar_colaboradores(colaboradores_file)
            
            #if batidas_file:
            importar_batidas(batidas_file)
            
            return HttpResponse("Arquivos importados com sucesso.", status=200)
        except Exception as e:
            return HttpResponse(f"Erro ao importar arquivos: {e}", status=400)
    
    return HttpResponse("Método não permitido.", status=405)

def importar_colaboradores(file):
    Colaborador.objects.all().delete()
    try:
        conteudo = file.read().decode('latin-1')
        linhas = conteudo.splitlines()
        colaboradores = []
        for linha in linhas:
            if len(linha) > 37 and linha[5] == 'I':
                pis = linha[7:19].strip()
                print(pis)
                nome = linha[20:52].strip()
                print(nome)
                print(pis,nome)
                colaboradores.append(Colaborador(pis=pis, nome=nome))
        Colaborador.objects.bulk_create(colaboradores)
        return len(colaboradores)
    except Exception as e:
        raise Exception(f"Erro ao processar arquivo de colaboradores: {e}")

def importar_batidas(file):
    Batida.objects.all().delete()
    try:
        conteudo = file.read().decode('latin-1')
        linhas = conteudo.splitlines()
        batidas = []
        # Pula a primeira linha (cabeçalho)
        for i, linha in enumerate(linhas):
            if i == 0:
                continue
            
            # Insere o caractere '3' na nona posição (índice 8)
            linha_corrigida = linha[:7] + '3' + linha[8:]
            #print(f"Linha corrigida: {linha_corrigida}")    
            # Procede com o processo de importação
            if len(linha_corrigida) >= 34 and linha_corrigida[8] == '3':
                data_str = linha_corrigida[10:18]
                hora_str = linha_corrigida[18:21]
                pis_str = linha_corrigida[23:34].strip()
                
                try:
                    data_hora = datetime.strptime(f"{data_str}{hora_str}", "%d%m%Y%H%M")
                    batidas.append(Batida(pis=pis_str, data_hora=data_hora))
                except ValueError:
                    continue
        Batida.objects.bulk_create(batidas)
        return len(batidas)
    except Exception as e:
        raise Exception(f"Erro ao processar arquivo de batidas: {e}")

def gerar_espelho_pdf(request):
    pis_filtro = request.GET.get('pis')
    data_inicio_str = request.GET.get('data_inicio')
    data_fim_str = request.GET.get('data_fim')

    colaboradores = Colaborador.objects.all().order_by('nome')
    if pis_filtro:
        colaboradores = colaboradores.filter(pis=pis_filtro)

    if not colaboradores.exists():
        return HttpResponse("Nenhum colaborador encontrado para o PIS informado.", status=404)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="espelho_ponto.pdf"'

    doc = SimpleDocTemplate(response, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    # Estilos personalizados
    titulo_style = ParagraphStyle(
        name='Titulo',
        fontSize=16,
        leading=20,
        alignment=TA_CENTER,
        spaceAfter=12
    )
    cabecalho_style = ParagraphStyle(
        name='Cabecalho',
        fontSize=12,
        leading=14,
        spaceAfter=6
    )
    tabela_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('LEFTPADDING', (0, 0), (-1, -1), 2),
        ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ])

    for colaborador in colaboradores:
        # Título do Relatório
        story.append(Paragraph("Espelho de Ponto", titulo_style))
        story.append(Paragraph(f"<b>Colaborador:</b> {colaborador.nome} ({colaborador.pis})", cabecalho_style))
        story.append(Spacer(1, 12))

        # Obter e filtrar as batidas
        batidas_query = Batida.objects.filter(pis=colaborador.pis).order_by('data_hora')

        if data_inicio_str:
            data_inicio = datetime.strptime(data_inicio_str, '%Y-%m-%d').date()
            batidas_query = batidas_query.filter(data_hora__date__gte=data_inicio)
        
        if data_fim_str:
            data_fim = datetime.strptime(data_fim_str, '%Y-%m-%d').date()
            batidas_query = batidas_query.filter(data_hora__date__lte=data_fim)

        batidas_por_dia = {}
        for batida in batidas_query:
            data = batida.data_hora.date()
            if data not in batidas_por_dia:
                batidas_por_dia[data] = []
            batidas_por_dia[data].append(batida.data_hora.strftime("%H:%M"))
        
        # Gerar a tabela
        dados_tabela = [['Data', 'Batidas']]
        for data, horas in batidas_por_dia.items():
            dados_tabela.append([
                data.strftime("%d/%m/%Y"),
                " ".join(horas)
            ])

        if len(dados_tabela) > 1:
            tabela = Table(dados_tabela, colWidths=[100, 350])
            tabela.setStyle(tabela_style)
            story.append(tabela)
        else:
            story.append(Paragraph("Nenhuma batida encontrada para o período.", styles['Normal']))

        story.append(PageBreak())

    doc.build(story)
    return response
