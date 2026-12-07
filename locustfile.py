"""Exemplo 1 — um usuário, uma rota.

Rode a interface web:

    locust -f locustfile.py

Ou um teste curto sem interface (2 usuários, 20 segundos):

    locust -f locustfile.py --headless -u 2 -r 1 -t 20s
"""

from locust import HttpUser, between, task


class SiteUser(HttpUser):
    # Site de treino. Troque pelo endereço da API que você for testar.
    host = "https://httpbin.org"
    # Pausa aleatória de 1 a 3 segundos entre uma task e a próxima.
    wait_time = between(1, 3)

    @task
    def home(self):
        self.client.get("/")
