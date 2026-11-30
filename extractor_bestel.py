"""Extractor conservador basado en el HTML de Bestel compartido el 18/09/2026."""
import hashlib
import json
import re
from urllib.parse import parse_qs, urlsplit

RESOURCE_IDS = {'down_nodes': '1693', 'high_packet_loss': '1694',
                'high_cpu': '1695', 'high_memory': '1696', 'high_interface_usage': '1697'}


class ExtractionError(RuntimeError):
    pass


def norm(text):
    return ' '.join(text.split())


def object_id(href, kind):
    query = parse_qs(urlsplit(href).query)
    value = next((v[0] for k, v in query.items() if k.lower() == 'netobject'), '')
    return value.upper() if re.fullmatch(kind + r':\d+', value, re.I) else None


SNAPSHOT = r"""root => {
 const c = root.querySelector(':scope > .ResourceContent');
 if (!c) return {missing: true};
 const visible = e => !!(e && (e.offsetWidth || e.offsetHeight || e.getClientRects().length));
 const rid = root.getAttribute('resourceid');
 const interfaces = rid === '1697';
 const grid = c.querySelector('#Grid-1697');
 const tables = interfaces ? (grid ? [grid] : []) : [...c.querySelectorAll(':scope > table')];
 const rows = tables.flatMap(t => [...t.rows].map(r => ({
   header: r.classList.contains('HeaderRow') || [...r.cells].every(x => x.classList.contains('ReportHeader')),
   cells: [...r.cells].map(x => x.innerText),
   links: [...r.querySelectorAll('a[href]')].map(a => ({href:a.getAttribute('href'), text:a.innerText})),
   down: !!r.querySelector('img[src$="Small-down.gif"]')
 })));
 const p = c.querySelector('#Pager-1697');
 const errors = ['ErrorMsg-1697','PartialError-1697'].map(id=>c.querySelector('#'+id));
 return {missing:false, text:c.innerText.trim(), rawEmpty:c.innerHTML.trim()==='',
   tables:tables.length, rows:rows,
   loading:visible(c.querySelector('#Loading-1697')),
   error:errors.some(e=>e && e.textContent.trim().length>0),
   pager:p ? p.textContent.replace(/\s+/g,' ').trim() : '',
   page:p && p.querySelector('.pageNumber') ? p.querySelector('.pageNumber').value : '',
   search:[...root.querySelectorAll('input[type="text"]')].filter(e=>e.id.endsWith('searchBox')).map(e=>e.value).join(''),
   title:root.querySelector('.sw-widget__title')?.textContent.trim() || ''};
}"""


def parse_snapshot(s, resource):
    if s.get('missing') or s.get('loading') or s.get('error'):
        raise ExtractionError('Contenedor ausente, cargando o con error')
    if norm(s.get('title', '')).lower() != resource['title'].lower():
        raise ExtractionError('Título del recurso inesperado')
    rid = resource['id']
    interfaces = rid == 'high_interface_usage'
    if interfaces:
        if s['tables'] != 1 or s.get('search'):
            raise ExtractionError('Falta Grid-1697 o hay filtro de búsqueda')
        pages = re.search(r'\bof\s+(\d+)\b', s.get('pager', ''), re.I)
        if not pages or int(pages[1]) > 1 or s.get('page') != '1':
            raise ExtractionError('Paginación no completa o no reconocida')
        headers = [r for r in s['rows'] if r['header']]
        if len(headers) != 1 or [norm(x).upper() for x in headers[0]['cells']] != ['NODE','INTERFACE','RECEIVE','TRANSMIT']:
            raise ExtractionError('Encabezados de interfaces inesperados')
    elif s['tables'] == 0:
        if s.get('rawEmpty'):
            return []
        raise ExtractionError('Contenido sin tabla y no vacío')
    elif s['tables'] != 1:
        raise ExtractionError('Número de tablas inesperado')

    items = []
    for row in s['rows']:
        if row['header']:
            continue
        cells = [norm(x) for x in row['cells']]
        nodes = {object_id(a['href'], 'N') for a in row['links'] if 'NodeDetails.aspx' in a['href']}
        nodes.discard(None)
        if len(nodes) != 1:
            raise ExtractionError('Fila sin identificador único de nodo')
        identity = [next(iter(nodes))]
        if interfaces:
            ids = {object_id(a['href'], 'I') for a in row['links']}
            ids.discard(None)
            if len(cells) != 4 or len(ids) != 1:
                raise ExtractionError('Fila de interfaz no reconocida; falta ID I: o cuatro columnas')
            identity.append(next(iter(ids)))
            if not cells[0] or not cells[1] or not all('%' in x for x in cells[2:]):
                raise ExtractionError('Valores de interfaz incompletos')
        else:
            if len(cells) < 2 or not cells[1]:
                raise ExtractionError('Fila de nodo incompleta')
            if rid == 'down_nodes' and (len(cells) != 2 or not row['down']):
                raise ExtractionError('Fila Down Nodes sin estado down reconocido')
            if rid == 'high_packet_loss' and (len(cells) != 4 or '%' not in cells[3]):
                raise ExtractionError('Fila de pérdida de paquetes incompleta')
            if rid in ('high_cpu', 'high_memory') and not any('%' in x for x in cells[2:]):
                raise ExtractionError('Fila CPU/memoria activa no reconocida; se requiere diagnóstico')
        key = hashlib.sha256(json.dumps([rid, identity]).encode()).hexdigest()
        items.append({'key':key, 'values':cells, 'summary':' | '.join(x for x in cells if x)})
    if len({x['key'] for x in items}) != len(items):
        raise ExtractionError('Identidades duplicadas; lectura ambigua')
    if interfaces and int(pages[1]) == 0 and items:
        raise ExtractionError('Paginador contradice las filas')
    return items


def settle(page):
    # Solo observa la web; no llama APIs de Bestel. Ante tráfico interminable falla cerrado.
    page.wait_for_function('() => document.readyState === "complete" && (!window.jQuery || window.jQuery.active === 0)', timeout=15000)


def extract_once(page, resource, config):
    response = page.goto(resource['url'], wait_until='load')
    if response is None or response.status != 200:
        raise ExtractionError('Navegación HTTP no satisfactoria')
    if 'login' in page.url.lower() or page.locator('input[type=password]').count():
        raise ExtractionError('Sesión expirada')
    rid = RESOURCE_IDS[resource['id']]
    wrapper = page.locator('.ResourceWrapper[resourceid="' + rid + '"]')
    if wrapper.count() != 1:
        raise ExtractionError('Recurso ausente o duplicado')
    wrapper.wait_for(state='visible')
    settle(page)
    if rid == '1697':
        page.locator('#Loading-1697').wait_for(state='hidden')
        s = wrapper.evaluate(SNAPSHOT)
        pages = re.search(r'\bof\s+(\d+)\b', s.get('pager', ''), re.I)
        if pages and int(pages[1]) > 1:
            show_all = page.locator('#Pager-1697 a.showAll')
            if show_all.count() != 1 or not show_all.is_visible():
                raise ExtractionError('Hay más páginas pero Show all no está disponible')
            show_all.click()
            settle(page)
            page.locator('#Loading-1697').wait_for(state='hidden')
    first = wrapper.evaluate(SNAPSHOT)
    page.wait_for_timeout(1200)
    settle(page)
    second = wrapper.evaluate(SNAPSHOT)
    if first != second:
        raise ExtractionError('Contenido cambiante; se reintentará en el siguiente ciclo')
    return parse_snapshot(second, resource)


def extract_resource(page, resource, config):
    first = extract_once(page, resource, config)
    # Verifica de nuevo TODO el conjunto antes de permitir ausencias/recuperaciones.
    page.wait_for_timeout(1500)
    second = extract_once(page, resource, config)
    if {x['key'] for x in first} != {x['key'] for x in second}:
        raise ExtractionError('Conjunto de nodos cambió entre lecturas; estado conservado')
    return second
