import json
import requests
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

UNIT_API_URL = settings.UNIT_API_URL

class Command(BaseCommand):
    help = "Configura HTTPS no NGINX Unit enviando certificado e chave via API"

    def add_arguments(self, parser):
        parser.add_argument(
            "--cert",
            required=True,
            help="Caminho completo do arquivo .crt"
        )
        parser.add_argument(
            "--key",
            required=True,
            help="Caminho completo do arquivo .key"
        )
        parser.add_argument(
            "--name",
            default="deployer_cert",
            help="Nome interno do certificado no Unit (default: deployer_cert)"
        )
        parser.add_argument(
            "--port",
            type=int,
            default=443,
            help="Porta HTTPS (default: 443)"
        )

    def handle(self, *args, **options):
        cert_path = options["cert"]
        key_path = options["key"]
        name = options["name"]
        port = options["port"]

        try:
            with open(cert_path, "rb") as f:
                cert_data = f.read()
            with open(key_path, "rb") as f:
                key_data = f.read()
        except FileNotFoundError as e:
            raise CommandError(f"Arquivo não encontrado: {e.filename}")

        # Envia o certificado
        self.stdout.write(f"➡️  Enviando certificado '{name}' para o Unit...")
        resp = requests.put(
            f"{UNIT_API_URL}/certificates/{name}",
            data=cert_data,
        )
        if resp.status_code >= 300:
            raise CommandError(f"Erro ao enviar certificado: {resp.text}")

        # Envia a chave privada
        self.stdout.write("➡️  Enviando chave privada...")
        resp = requests.put(
            f"{UNIT_API_URL}/certificates/{name}/key",
            data=key_data,
        )
        if resp.status_code >= 300:
            raise CommandError(f"Erro ao enviar chave: {resp.text}")

        # Configura o listener HTTPS
        self.stdout.write(f"➡️  Configurando listener HTTPS na porta {port}...")
        listener_data = {
            "pass": "routes",
            "tls": {"certificate": name}
        }

        resp = requests.put(
            f"{UNIT_API_URL}/config/listeners/0.0.0.0:{port}",
            data=json.dumps(listener_data),
            headers={"Content-Type": "application/json"}
        )
        if resp.status_code >= 300:
            raise CommandError(f"Erro ao configurar listener HTTPS: {resp.text}")

        self.stdout.write(self.style.SUCCESS("OK - HTTPS configurado com sucesso no NGINX Unit!"))
        
