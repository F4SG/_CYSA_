import {readFile} from 'node:fs/promises';
import {runInNewContext} from 'node:vm';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

const panel = fileURLToPath(new URL('../../panel/', import.meta.url));
const codigo = await readFile(resolve(panel, 'configuraciones.js'), 'utf8');
const api = await readFile(resolve(panel, 'project-api.js'), 'utf8');
test('el panel conserva el motivo durante MFA y lo envía al confirmar', async () => {
    let listo = false, borrador, solicitud;
    const motivo = 'Ajuste de ámbar en el banco';
    const campos = new Map();
    const elemento = id => {
        if (!campos.has(id)) campos.set(id, {reset(){},showModal(){},close(){},
            elements:{aprobadaUtc:{},namedItem(){return null;}}, querySelectorAll(){return [];}});
        return campos.get(id);
    };
    const context = {document:{getElementById:elemento,querySelectorAll:()=>[]},
        oidc:{hasRole:()=>true,mfaReady:()=>listo,login:async()=>{}},
        setStatus(){}, rememberDraft:(vista, data)=>{borrador=data;},
        projectRequest:async (service, path, options)=>{
            solicitud={service,path,options};
            throw new Error('Fin de la captura de la solicitud');
        }};
    runInNewContext(codigo.replace(/^import .*;$/gm,'').replace(/^export /gm,''), context);
    context.initConfigurations();
    elemento('configNew').onclick();
    elemento('configMotivo').value=motivo;
    await elemento('configForm').onsubmit({preventDefault(){}});
    assert.equal(borrador.motivo,motivo);
    elemento('configMotivo').value='';
    listo=true;
    context.restoreConfiguration(borrador);
    assert.equal(elemento('configMotivo').value,motivo);
    await elemento('configForm').onsubmit({preventDefault(){}});
    assert.equal(solicitud.options.motivo,motivo);
    assert.equal(solicitud.service,'operacionBase');
    assert.equal(solicitud.path,'/api/proyecto/configuraciones');
});
test('la solicitud HTTP conserva motivos con tildes', async () => {
    let headers;
    const context = {AbortSignal,oidc:{accessToken:async()=>'prueba'},serviceUrl:()=>'/api/proyecto/configuraciones',
        fetch:async (url,options)=>{headers=options.headers; return {ok:true,json:async()=>({})};}};
    runInNewContext(api.replace(/^import .*;$/gm,'').replace(/^export /gm,''), context);
    await context.projectRequest('operacionBase','/api/proyecto/configuraciones',{method:'POST',body:{},motivo:'Ajuste de ámbar'});
    assert.equal(decodeURIComponent(headers['X-CYSA-Motivo']),'Ajuste de ámbar');
});

test('Versiones de modelo permite registrar y recuperar el borrador después de MFA', async () => {
    const elements = new Map();
    const element = id => {
        if (!elements.has(id)) elements.set(id, {
            reset(){}, showModal(){this.open = true;}, close(){this.open = false;},
            classList:{contains:()=>false}, replaceChildren(){},
        });
        return elements.get(id);
    };
    const fields = Object.fromEntries(['tipo', 'identificador', 'descripcion', 'estado', 'activadaUtc', 'motivo']
        .map(name => [name, {value:''}]));
    fields.prueba = {checked:true};
    element('modelVersionForm').elements = fields;
    const tab = {dataset:{configView:'versiones-modelo'}, setAttribute(){}};
    let admin = false, mfa = false, draft, login, submitted;
    const scope = {
        document:{getElementById:element, querySelectorAll:()=>[tab], createElement:()=>({})},
        oidc:{hasRole:()=>admin, mfaReady:()=>mfa, login:async options=>{login = options;}},
        projectRequest:async (_, path, options) => {
            if (options) {
                submitted = {path, options};
                return {id:1, ...options.body};
            }
            return [];
        },
        rememberDraft:(view, data)=>{draft = {view, data};},
        emptyRow:()=>({}),
        setStatus:(target, message='')=>{target.textContent = message;},
    };
    runInNewContext(codigo.replace(/^import .*;$/gm,'').replace(/^export /gm,''), scope);
    scope.initConfigurations();
    await tab.onclick();
    assert.equal(element('configNew').hidden, true);
    admin = true;
    await tab.onclick();
    assert.equal(element('configNew').hidden, false);
    assert.equal(element('configNew').textContent, 'Nueva versión');
    element('configNew').onclick();
    const values = {tipo:'deteccion', identificador:'yolo26s-v2', descripcion:'Prueba', estado:'registrado', motivo:'Ajuste técnico'};
    for (const [key, value] of Object.entries(values)) fields[key].value = value;
    const submit = () => element('modelVersionForm').onsubmit({preventDefault(){}});
    await submit();
    assert.equal(login.mfa, true);
    assert.equal(draft.view, 'configuraciones');
    assert.equal(draft.data.recurso, 'versiones-modelo');
    assert.equal(submitted, undefined);

    fields.motivo.value = '';
    mfa = true;
    scope.restoreConfiguration(draft.data);
    assert.equal(fields.motivo.value, 'Ajuste técnico');
    await submit();
    assert.equal(submitted.path, '/api/proyecto/versiones-modelo');
    assert.equal(submitted.options.body.identificador, 'yolo26s-v2');
    assert.equal(submitted.options.body.activadaUtc, null);
    assert.equal(submitted.options.motivo, 'Ajuste técnico');
    assert.equal(element('modelVersionEditor').open, false);
    assert.match(element('configStatus').textContent, /Versión registrada/);
});

test('seguimiento distingue validación, rechazo del operador y recibo real', async () => {
    const source = await readFile(resolve(panel, 'planes.js'), 'utf8');
    const fields = new Map();
    const node = () => ({
        children: [], textContent: '',
        append(...children) { this.children.push(...children); },
        replaceChildren(...children) { this.children = children; },
    });
    const field = id => {
        if (!fields.has(id)) fields.set(id, node());
        return fields.get(id);
    };
    const context = {document: {getElementById: field, createElement: node}};
    runInNewContext(source.replace(/^import .*;$/gm, '').replace(/^export /gm, ''), context);
    const plan = {
        documento: {modo: 'webster', plan_id: 'OP_PRUEBA'}, estado: 'no_aprobado',
        validacion: {referencia: {total: 16.22}, candidato: {total: 13.53}, aprobada: false},
    };
    context.renderTracking(plan);
    assert.equal(field('trackingVerdict').textContent, 'No aprobado por SUMO');
    assert.equal(field('trackingDecisionStatus').textContent, 'Sin decisión registrada');

    plan.validacion.aprobada = true;
    context.renderTracking({...plan, estado: 'rechazado', accion: 'rechazar', usuario: 'operador', motivo: 'Decisión de prueba'});
    assert.equal(field('trackingDecisionStatus').textContent, 'Rechazado por el operador');
    assert.equal(field('trackingDispatchStatus').textContent, 'Sin envío al controlador');
    assert.equal(field('trackingDispatch').children.length, 0);

    context.renderTracking({...plan, estado: 'autorizado', accion: 'autorizar', estado_envio: 'aplicado',
        envio_solicitud_id: 'solicitud-confirmada', envio_actualizado: '2026-11-30T18:00:00Z'});
    assert.match(field('trackingDispatchStatus').textContent, /recibo confirmado/);
    const receipt = field('trackingDispatch').children.map(group => group.children.map(child => child.textContent));
    assert.deepEqual(receipt.slice(0, 2), [['ID del plan', 'OP_PRUEBA'], ['ID de la solicitud', 'solicitud-confirmada']]);
    assert.equal(receipt[2][0], 'Fecha y hora del recibo');
    assert.notEqual(receipt[2][1], 'Sin dato registrado');
});

test('seguimiento abre las dos corridas del plan seleccionado cuando están guardadas', async () => {
    const source = await readFile(resolve(panel, 'planes.js'), 'utf8');
    const fields = new Map();
    const node = () => ({textContent: '', append() {}, replaceChildren() {},
        showModal() { this.open = true; }});
    const field = id => {
        if (!fields.has(id)) fields.set(id, node());
        return fields.get(id);
    };
    const plan = {id: 'plan-123', documento: {modo: 'propuesta', plan_id: 'PROP_123'}, validacion: {}};
    const requests = [];
    const context = {document: {getElementById: field, createElement: node}, clearTimeout,
        setStatus: (el, text = '') => { el.textContent = text; },
        projectRequest: async (_, path, options) => {
            if (options?.method === 'POST') requests.push(path);
            return plan;
        }};
    runInNewContext(source.replace(/^import .*;$/gm, '').replace(/^export /gm, ''), context);

    context.openTracking(plan);
    await new Promise(setImmediate);
    assert.equal(field('trackingSumoFixed').disabled, true);
    assert.match(field('trackingSumoStatus').textContent, /no tiene corridas guardadas/);

    plan.sumo_reproduccion_disponible = true;
    context.openTracking(plan);
    await new Promise(setImmediate);
    assert.equal(field('trackingSumoFixed').disabled, false);
    await field('trackingSumoCandidate').onclick();
    await field('trackingSumoFixed').onclick();
    assert.deepEqual(requests, ['/api/operacion/planes/plan-123/sumo/propuesta', '/api/operacion/planes/plan-123/sumo/fijo']);
});
