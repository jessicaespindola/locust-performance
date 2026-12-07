"""Exemplo 2 — login uma vez, depois duas rotas.

Cada usuário virtual chama on_start antes de começar. As tasks
seguem com o token guardado nesse usuário.

Pesos: listar roda 3 vezes mais que criar (3 de cada 4 requests).

Rode a interface web:

    locust -f locustfile_auth.py

Ou um teste curto sem interface:

    locust -f locustfile_auth.py --headless -u 2 -r 1 -t 20s
"""

from locust import HttpUser, between, task


class ApiUser(HttpUser):
    host = "https://httpbin.org"
    wait_time = between(1, 3)

    def on_start(self):
        """Login. Roda uma vez por usuário, não a cada request."""
        with self.client.post(
            "/post",
            json={"username": "aluno", "password": "senha123"},
            name="/login",
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"login falhou: {response.status_code}")
                return

            # O httpbin só devolve o JSON enviado. Numa API real o token
            # viria em algo como response.json()["access_token"].
            self.token = response.json()["json"]["username"]
            response.success()

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def listar_itens(self):
        self.client.get("/get", headers=self._headers(), name="/itens")

    @task(1)
    def criar_pedido(self):
        self.client.post(
            "/post",
            json={"item": "pedido"},
            headers=self._headers(),
            name="/pedidos",
        )
