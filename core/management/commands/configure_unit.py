import json
import requests
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = "Configura o domínio deployer.linkei.app.br no Unit para o app Django."

    # constantes fixas
    UNIT_URL = "http://webserver:9000/config"
    DJANGO_SOCKET = "unix:/opt/unit/run/django.sock"
    DOMAIN = "deployer.linkei.app.br"

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("🔧 Configurando Unit para o domínio fixo do Deployer..."))

        config = {
            "listeners": {
                "*:80": {
                    "pass": "routes"
                }                
            },
            "routes": [{
                "match": {
                    "host": ["deployer.linkei.app.br"]
                },
                "action": {                    
                    "proxy": "http://178.84.0.4:8000",                    
                }
            }],
            "applications": {                
            }
        }

        try:
            response = requests.put(self.UNIT_URL, json=config)
            if response.status_code == 200:
                self.stdout.write(self.style.SUCCESS("✅ Configuração aplicada com sucesso!"))
            else:
                self.stdout.write(self.style.ERROR(f"❌ Falha ao configurar Unit: {response.status_code}"))
                self.stdout.write(response.text)
        except requests.RequestException as e:
            self.stdout.write(self.style.ERROR(f"Erro ao se conectar ao Unit: {e}"))
