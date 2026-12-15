import {emptyRow, rowCells, setStatus} from './project-api.js';
import {exportCountWorkbook} from './reporte-excel.js';

const $ = id => document.getElementById(id);
const labels = {operacion: 'Operación', validacion: 'Validación'};
const headings = ['Contexto', 'Intersección', 'Acceso', 'Carril', 'Autos', 'Motos', 'Micros', 'Total'];
const number = new Intl.NumberFormat('es');
const metrics = row => [row.autos, row.motos, row.micros, row.total];
const columns = row => [labels[row.prueba ? 'validacion' : 'operacion'], row.interseccion, row.acceso, row.carril];
const detailRow = row => [...columns(row), ...metrics(row)];
const summaryRows = (report, context) => (context === 'todos' ? Object.keys(labels) : [context])
    .map(key => [labels[key], ...metrics(report.resumen[key])]);
let read;
let current;
let loading = false;

function setDownloads(enabled) {
    $('reportCsv').disabled = $('reportExcel').disabled = !enabled;
}

function clearReport() {
    current = null;
    $('reportResults').hidden = true;
    setDownloads(false);
    setStatus($('reportStatus'));
}

function query() {
    const start = new Date($('reportDesde').value);
    const end = new Date($('reportHasta').value);
    if (!Number.isFinite(+start) || !Number.isFinite(+end) || start >= end || end - start > 31 * 86400000) {
        throw new Error('Elige un período válido de hasta 31 días.');
    }
    const params = new URLSearchParams({desde: start.toISOString(), hasta: end.toISOString()});
    if ($('reportIntersection').value) params.set('interseccion', $('reportIntersection').value);
    const context = $('reportContext').value;
    if (context !== 'todos') params.set('prueba', String(context === 'validacion'));
    return params;
}

function render(report, context, intersection) {
    const select = $('reportIntersection');
    const options = new Set(report.intersecciones);
    if (intersection) options.add(intersection);
    select.replaceChildren(new Option('Todas', ''), ...[...options].sort().map(id => new Option(id, id)));
    select.value = intersection;
    $('reportSummary').replaceChildren(...summaryRows(report, context).map(([label, ...values]) =>
        rowCells([label, ...values.map(value => number.format(value))])));
    const rows = report.items.map(row =>
        rowCells([...columns(row), ...metrics(row).map(value => number.format(value))]));
    $('reportBody').replaceChildren(...(rows.length ? rows : [emptyRow(8, 'Sin conteos para este período y estos filtros.')]));
    $('reportResults').hidden = false;
    setDownloads(rows.length > 0);
}

export async function loadReports() {
    if (loading) return false;
    clearReport();
    const status = $('reportStatus');
    const form = $('reportFilters');
    loading = true;
    form.disabled = true;
    try {
        const params = query();
        const context = $('reportContext').value;
        const intersection = params.get('interseccion') || '';
        setStatus(status, 'Consultando conteos…');
        const report = await read('/reportes/conteos?' + params);
        render(report, context, intersection);
        current = {report, context, intersection};
        setStatus(status);
        return true;
    } catch (error) {
        setStatus(status, error.message, true);
        return false;
    } finally {
        form.disabled = false;
        loading = false;
    }
}

function csvCell(value) {
    const text = String(value);
    const safe = /^[=+@\-\t\r\n]/.test(text) ? "'" + text : text;
    return '"' + safe.replaceAll('"', '""') + '"';
}

function download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function downloadCsv() {
    if (!current?.report.items.length) return;
    const {report} = current;
    const rows = report.items.map(row => [...detailRow(row), report.desde, report.hasta]);
    const csv = [[...headings, 'Desde UTC', 'Hasta UTC (exclusivo)'], ...rows]
        .map(row => row.map(csvCell).join(';')).join('\r\n');
    download(new Blob(['\uFEFF', csv], {type: 'text/csv;charset=utf-8'}), 'CYSA_Reporte_Conteos.csv');
}

function downloadExcel() {
    if (!current?.report.items.length) return;
    const {report, context, intersection} = current;
    try {
        const workbook = exportCountWorkbook(headings, report.items.map(detailRow), summaryRows(report, context), {
            desde: report.desde, hasta: report.hasta, contexto: labels[context] || 'Todos',
            interseccion: intersection || 'Todas',
        });
        download(workbook, 'CYSA_Reporte_Conteos.xlsx');
        setStatus($('reportStatus'));
    } catch (error) {
        setStatus($('reportStatus'), error.message, true);
    }
}

export function initReports(api, localDate) {
    read = api;
    const now = Date.now();
    $('reportDesde').value = localDate(new Date(now - 86400000));
    $('reportHasta').value = localDate(new Date(now + 60000));
    $('reportForm').addEventListener('input', clearReport);
    $('reportForm').addEventListener('submit', event => {
        event.preventDefault();
        loadReports();
    });
    $('reportCsv').addEventListener('click', downloadCsv);
    $('reportExcel').addEventListener('click', downloadExcel);
}
