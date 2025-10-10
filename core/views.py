from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import IntegrityError
from core.models import Cliente, Site
from django.conf import settings
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from copy import deepcopy
from pathlib import Path
import tempfile
import zipfile
import os
import shutil
import json
import requests
import logging

logging.basicConfig(
    filename=settings.LOG_FILENAME
)

# Template base (modelo inicial)
UNIT_TEMPLATE = {
    "listeners": {},
    "routes": [{
        "match": {
            "host": ["deployer.linkei.app.br"]
        },
        "action": {
            "pass": "applications/django"
        }
    }],
    "applications": {
        "django": {
            "type": "python 3",
            "path": "/opt/app/ssg-deployer",
            "module": "wsgi",
            "callable": "application",
            "environment": {
                "DJANGO_SETTINGS_MODULE": "ssg_deployer.settings",
                "PYTHONPATH": "/opt/app/ssg-deployer"
            },
            "user": "www-data",
            "group": "www-data",
            "processes": 2,
            "threads": 10
        }
    }
}

def undeploy(site):
    """Remove routes for the given site from NGINX Unit configuration."""
    fqdn = site.fqdn()
    try:
        resp = requests.get(settings.UNIT_API_URL, timeout=5)
        if resp.status_code == 200:
            try:
                config = resp.json()
            except Exception as err:
                logging.error(err)
                return False
        else:
            return False
    except requests.RequestException as err:
        logging.error(err)
        return False

    # Ensure routes list
    routes = config.get('routes', []) if isinstance(config.get('routes', []), list) else []
    new_routes = []
    removed = False
    for r in routes:
        hosts = []
        try:
            hosts = r.get('match', {}).get('host', [])
        except Exception:
            hosts = []
        if isinstance(hosts, list) and fqdn in hosts:
            removed = True
            continue
        new_routes.append(r)

    if not removed:
        return True

    config['routes'] = new_routes
    try:
        resp = requests.put(settings.UNIT_API_URL, data=json.dumps(config, indent=2), headers={'Content-Type': 'application/json'}, timeout=5)
        return resp.status_code in (200, 201)
    except requests.RequestException:
        return False

def deploy(site, target_base, redeploy=False):
    '''
    Deploy site to NGINX Unit using its control socket.
    '''
    fqdn = site.fqdn()
    listener_name = "*:8085"
    abs_path = '/var/www/sites/' + target_base + '/site$uri'

    # Fetch existing Unit config
    try:
        resp = requests.get(settings.UNIT_API_URL, timeout=5)
        if resp.status_code == 200:
            try:
                config = resp.json()
            except Exception:                
                config = deepcopy(UNIT_TEMPLATE)
        else:            
            config = deepcopy(UNIT_TEMPLATE)
    except requests.RequestException as e:        
        raise Exception(f'Erro ao conectar com Unit API: {e}')

    # Ensure expected keys
    if 'listeners' not in config or not isinstance(config['listeners'], dict):
        config['listeners'] = {}
    if 'routes' not in config or not isinstance(config['routes'], list):
        config['routes'] = []

    if listener_name not in config['listeners']:
        config['listeners'][listener_name] = {"pass": "routes"}

    # The route for this site
    new_route = {
        "match": {
            "host": [fqdn]
        },
        "action": {
            "share": abs_path,
            "follow_symlinks": True,
            "types": [
                "text/html", "application/javascript", "text/css",
                "image/png", "image/jpeg", "image/gif", "image/svg+xml",
                "application/font-woff2", "application/font-woff", "application/font-ttf",
                "font/woff2", "font/woff", "font/ttf"
            ]
        }
    }

    # Remove any existing route that targets the same host (avoid duplicates)
    updated_routes = []
    replaced = False
    for r in config.get('routes', []):
        try:
            hosts = r.get('match', {}).get('host', [])
        except Exception:
            hosts = []
        if isinstance(hosts, list) and fqdn in hosts:            
            if not replaced:
                updated_routes.append(new_route)
                replaced = True            
        else:
            updated_routes.append(r)

    if not replaced:        
        updated_routes.append(new_route)

    config['routes'] = updated_routes

    config_json = json.dumps(config, indent=2)
    try:
        response = requests.put(
            settings.UNIT_API_URL,
            data=config_json,
            headers={'Content-Type': 'application/json'},
            timeout=5
        )
        if response.status_code not in (200, 201):
            raise Exception(f'Unit API error: {response.status_code} {response.text}')
    except requests.RequestException as e:
        raise Exception(f'Erro ao conectar com Unit API: {e}')
    return True

@login_required
def dashboard(request):    
    if request.method == 'POST':
        site = {}        
        form_type = request.POST.get('form_type', 'site')
        if form_type == 'cliente':            
            name = request.POST.get('name', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            address = request.POST.get('address', '').strip()
            ativo = bool(request.POST.get('ativo'))
            if not name:
                messages.error(request, 'O nome do cliente é obrigatório.')
                return redirect('dashboard')
            try:
                cliente = Cliente.objects.create(
                    name=name,
                    email=email,
                    phone=phone,
                    address=address,
                    ativo=ativo,
                )
            except IntegrityError as e:
                messages.error(request, f'Erro ao criar cliente: {e}')
                return redirect('dashboard')

            messages.success(request, f'Cliente "{cliente.name}" criado com sucesso.')
            return redirect('dashboard')

        # Otherwise handle site creation
        cliente_pk = request.POST.get('cliente')
        name = request.POST.get('name', '').strip()
        url = request.POST.get('url', '').strip()
        description = request.POST.get('description', '').strip()
        port = request.POST.get('port', '').strip()
        status = bool(request.POST.get('status'))

        # Basic validation
        if not cliente_pk:
            messages.error(request, 'Selecione um cliente para o site.')
            return redirect('dashboard')

        if not name:
            messages.error(request, 'O nome do site é obrigatório.')
            return redirect('dashboard')

        cliente = get_object_or_404(Cliente, pk=cliente_pk)

        # Convert port to int when provided
        port_val = 0
        if port:
            try:
                port_val = int(port)
            except ValueError:
                messages.error(request, 'Porta inválida.')
                return redirect('dashboard')

        try:
            site = Site.objects.create(
                cliente=cliente,
                name=name,
                url=url,
                description=description,
                port=port_val,
                status=status,
            )
        except IntegrityError as e:
            messages.error(request, f'Erro ao criar site: {e} Verifique se o nome do site é único para este cliente ou se existe um site na mesma URL e porta.')
            return redirect('dashboard')

        # TODO: put this in a background task if it gets too slow
        # If a zip file was uploaded, process it: save temporarily and extract to DEPLOY_PATH
        zip_file = request.FILES.get('zip_file')
        if zip_file:
            tmpdir = None
            target_base = None
            try:
                tmpdir = tempfile.mkdtemp()
                tmpzip_path = os.path.join(tmpdir, 'upload.zip')
                with open(tmpzip_path, 'wb') as f:
                    for chunk in zip_file.chunks():
                        f.write(chunk)

                site_cliente  = f'site-{site.pk}-cliente-{cliente.pk}'
                target_base = os.path.join(settings.DEPLOY_PATH, site_cliente)
                os.makedirs(target_base, exist_ok=True)

                # Securely extract into a temporary folder first to avoid an extra nested directory
                extract_dir = tempfile.mkdtemp()
                try:
                    with zipfile.ZipFile(tmpzip_path, 'r') as z:
                        for member in z.namelist():
                            member_path = os.path.normpath(os.path.join(extract_dir, member))
                            abs_extract = os.path.abspath(extract_dir)
                            if not member_path.startswith(abs_extract + os.sep) and member_path != abs_extract:
                                raise IntegrityError('Arquivo zip contém caminho inválido.')
                        z.extractall(extract_dir)

                    for entry in os.listdir(extract_dir):
                        src = os.path.join(extract_dir, entry)
                        dest = os.path.join(target_base, entry)
                        if os.path.exists(dest):
                            raise IntegrityError(f'Conflito ao mover "{entry}" para o destino.')
                        shutil.move(src, dest)
                finally:
                    if os.path.exists(extract_dir):
                        shutil.rmtree(extract_dir)
                result = deploy(site, site_cliente)
                if result:
                    messages.success(request, f'Site "{site.name}" implantado com sucesso na porta {site.port}.')

            except Exception as e:                
                try:
                    if target_base and os.path.exists(target_base):
                        shutil.rmtree(target_base)
                except Exception:
                    pass
                messages.error(request, f'Erro ao processar ZIP: {e}')
                if tmpdir and os.path.exists(tmpdir):
                    shutil.rmtree(tmpdir)
                return redirect('dashboard')
            finally:
                if tmpdir and os.path.exists(tmpdir):
                    shutil.rmtree(tmpdir)

        messages.success(request, f'Site "{site.name}" criado com sucesso.')
        return redirect('dashboard')

    clientes = Cliente.objects.all()
    sites = Site.objects.all()
    return render(request, 'dashboard.html', {'clientes': clientes, 'sites': sites})


@login_required
@require_POST
def toggle_site_status(request, pk):    
    site = get_object_or_404(Site, pk=pk)    
    desired = None
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body.decode('utf-8') or '{}')
            if 'status' in data:
                desired = bool(data.get('status'))
    except Exception:
        desired = None

    if desired is None:        
        if 'status' in request.POST:
            desired = request.POST.get('status') in ('1', 'true', 'True', 'on')

    if desired is None:        
        site.status = not site.status
    else:
        site.status = bool(desired)

    site.save()
    site_cliente = f'site-{site.pk}-cliente-{site.cliente.pk}'
    if site.status:
        try:
            ok = deploy(site, site_cliente, redeploy=True)
            if ok:
                return JsonResponse({'status': site.status, 'message': f'Site "{site.name}" ativado e implantado.'})
        except Exception as e:
            return JsonResponse({'status': site.status, 'message': f'Erro ao implantar site: {e}'}, status=500)
    else:
        ok = undeploy(site)
        if ok:
            return JsonResponse({'status': site.status, 'message': f'Site "{site.name}" inativado e desimplantado.'})
        else:
            return JsonResponse({'status': site.status, 'message': f'Erro ao desimplantar site.'}, status=500)


