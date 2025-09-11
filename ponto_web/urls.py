from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('importar/', views.importar_arquivos, name='importar_arquivos'),
    path('gerar-pdf/', views.gerar_espelho_pdf, name='gerar_espelho_pdf'),
]