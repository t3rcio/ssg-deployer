import json
import requests
from django.core.management.base import BaseCommand, CommandError

UNIT_API_URL = "http://webserver:9000"
STATIC_PATH = "/opt/app/ssg-deployer"

class Command(BaseCommand):
    help = "Configura rota no NGINX Unit para servir arquivos estáticos do Django"

    def handle(self, *args, **options):
        self.stdout.write("Configurando rota para arquivos estáticos no NGINX Unit...")
        __routes = []        
        route_static = {
            "match": {
                "uri": "/static/*"
            },
            "action": {
                "share": f"{STATIC_PATH}$uri"
            }
        }

        try:
            resp = requests.get(f"{UNIT_API_URL}/config/routes")
            if resp.status_code == 404:
                current_routes = []
            elif resp.status_code >= 300:
                raise CommandError(f"Erro ao obter rotas atuais: {resp.text}")
            else:
                current_routes = resp.json()
        except requests.RequestException as e:
            raise CommandError(f"Falha ao conectar ao Unit: {e}")

        # Evita duplicar rota de estáticos
        if any(r.get("match", {}).get("uri") == "/static/*" for r in current_routes):
            self.stdout.write(self.style.WARNING("Rota /static/* já existe, será atualizada."))
            # remove a existente
            current_routes = [r for r in current_routes if r.get("match", {}).get("uri") != "/static/*"]

        # STATIC deve ser a primeira rota
        __routes = [route_static] + current_routes

        # Submete ao Unit
        try:
            resp = requests.put(
                f"{UNIT_API_URL}/config/routes",
                headers={"Content-Type": "application/json"},
                data=json.dumps(__routes)
            )
            if resp.status_code >= 300:
                raise CommandError(f"Erro ao configurar rota de estáticos: {resp.text}")
        except requests.RequestException as e:
            raise CommandError(f"Erro ao enviar configuração: {e}")

        self.stdout.write(self.style.SUCCESS("OK - Rota de arquivos estáticos configurada com sucesso!"))
