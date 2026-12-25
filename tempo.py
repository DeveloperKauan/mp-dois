"""Fuso e nomes em português, sem depender do resto do site."""
from zoneinfo import ZoneInfo

BRASILIA = ZoneInfo("America/Sao_Paulo")

MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
SEMANA = (("Seg", "segunda-feira"), ("Ter", "terça-feira"), ("Qua", "quarta-feira"),
          ("Qui", "quinta-feira"), ("Sex", "sexta-feira"), ("Sáb", "sábado"), ("Dom", "domingo"))
