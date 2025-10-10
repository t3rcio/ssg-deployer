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


