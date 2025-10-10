SSG Deployer
===============

Breve descrição
---------------
SSG Deployer é uma pequena aplicação Django para gerenciar sites estáticos e implantar seu conteúdo no NGINX Unit. O projeto permite cadastrar clientes e sites, fazer upload de um ZIP com os arquivos do site e publicar (deploy) via Unit usando a API de controle.

Principais funcionalidades
- Dashboard com listagem de clientes e sites
- Upload de ZIP e extração para diretório de deploy
- Deploy incremental no NGINX Unit (não sobrescreve configurações existentes)
- Ativar / desativar site pela UI (que chama a API para implantar/desimplantar)

Requisitos
- Docker e Docker Compose
- Python 3.11 (apenas para desenvolvimento local sem containers)

Como rodar com Docker Compose
-----------------------------
1. Crie um arquivo `.env` na raiz do projeto com as variáveis de ambiente usadas no `docker-compose.yml`:

```text
DB_NAME=ssg_db
DB_USER=ssg_user
DB_PASSWORD=change_me
# adicione outras variáveis, se necessário
```

2. Inicie os serviços:

```bash
docker compose up -d --build
```

3. Serviços expostos (por padrão no `docker-compose.yml`):
- Web (NGINX Unit): porta 80 (mapeada para porta 80 do host)
- Unit control API: dentro do container está configurado para `0.0.0.0:9000` (use `curl http://localhost:9000` para testar)

4. Volumes importantes:
- `./sites` → mapeado para `/var/www/sites` no container Unit (read-only). Arquivos descompactados são colocados em `settings.DEPLOY_PATH`, que por padrão é `./sites`.
- `./unit_data` → dados persistidos do Unit

Executando localmente (sem Docker)
---------------------------------
Se preferir rodar a aplicação Django localmente, use um ambiente Python 3.11, instale dependências e execute:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Notas sobre Unit
- O projeto espera que `settings.UNIT_API_URL` aponte para a API de controle do Unit (por exemplo `http://localhost:9000/config/`). Ajuste conforme sua instalação.
- Ao ativar/reativar um site a partir do dashboard, a aplicação fará GET da configuração atual do Unit, atualizando a rota do host com um PUT da configuração atualizada.
- Ao desativar um site, a rota correspondente será removida da configuração do Unit.

Contribuições
- Pull requests são bem-vindos. Para alterações que mexem em deploy/Unit, testes manuais são recomendados em um ambiente isolado.



English translation
===================

Brief description
-----------------
SSG Deployer is a small Django application to manage static sites and deploy their content to NGINX Unit. The project allows registering clients and sites, uploading a ZIP with the site's files and publishing (deploy) via Unit using the control API.

Main features
- Dashboard listing clients and sites
- ZIP upload and extraction to deploy directory
- Incremental deploy to NGINX Unit (does not overwrite existing configuration)
- Enable/disable site via UI (which calls the API to deploy/undeploy)

Requirements
- Docker and Docker Compose
- Python 3.11 (only for local development without containers)

How to run with Docker Compose
-----------------------------
1. Create a `.env` file in the project root with the environment variables used in `docker-compose.yml`:

```text
DB_NAME=ssg_db
DB_USER=ssg_user
DB_PASSWORD=change_me
# add other variables if needed
```

2. Start the services:

```bash
docker compose up -d --build
```

3. Exposed services (as configured in `docker-compose.yml`):
- Web (NGINX Unit): port 80 (mapped to host port 80)
- Unit control API: inside the container Unit is configured to listen on `0.0.0.0:9000` (use `curl http://localhost:9000` to test)

4. Important volumes:
- `./sites` → mapped to `/var/www/sites` inside the Unit container (read-only). Extracted files are placed under `settings.DEPLOY_PATH` (defaults to `./sites`).
- `./unit_data` → Unit persistent data

Running locally (without Docker)
---------------------------------
If you prefer to run the Django application locally, use a Python 3.11 environment, install dependencies and run:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Notes about Unit
- The project expects `settings.UNIT_API_URL` to point to the Unit control API (for example `http://localhost:9000/config/`). Adjust according to your installation.
- When enabling/reactivating a site from the dashboard, the app will GET the current Unit configuration and merge/update the host route, then PUT the updated configuration.
- When disabling a site, the corresponding route will be removed from Unit's configuration.

Contributions
- Pull requests are welcome. For changes touching deploy/Unit, manual testing in an isolated environment is recommended.


