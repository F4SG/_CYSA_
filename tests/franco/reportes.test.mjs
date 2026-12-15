import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {initReports, loadReports} from '../../panel/reportes.js';

function zipParts(buffer) {
    const parts = new Map();
    for (let offset = 0; buffer.readUInt32LE(offset) === 0x04034b50;) {
        const size = buffer.readUInt32LE(offset + 18);
        const nameLength = buffer.readUInt16LE(offset + 26);
        const extraLength = buffer.readUInt16LE(offset + 28);
        const nameStart = offset + 30;
        const dataStart = nameStart + nameLength + extraLength;
        parts.set(buffer.toString('utf8', nameStart, nameStart + nameLength),
            buffer.toString('utf8', dataStart, dataStart + size));
        offset = dataStart + size;
    }
    return parts;
}

test('Informes descarga CSV y Excel de los mismos filtros y bloquea resultados obsoletos', async t => {
    const html = await readFile(new URL('../../panel/index.html', import.meta.url), 'utf8');
    assert.match(html, /id="reportExcel"[^>]* disabled>Descargar Excel/);
    assert.match(html, /id="reportCsv"[^>]* disabled>Descargar CSV/);

    const elements = new Map(), downloads = [];
    let blob, requested;
    const element = id => {
        if (!elements.has(id)) elements.set(id, {
            classList: {toggle() {}}, addEventListener(event, handler) { this[event] = handler; },
            replaceChildren() {},
        });
        return elements.get(id);
    };
    const globals = {document: {
        getElementById: element,
        createElement(tag) {
            return tag === 'a' ? {click() { downloads.push([this.download, blob]); }}
                : {cells: [], insertCell() { const cell = {}; this.cells.push(cell); return cell; }};
        },
    }, Option: class {}, setTimeout: () => 0};
    const previous = Object.fromEntries(Object.keys(globals).map(key => [key, globalThis[key]]));
    Object.assign(globalThis, globals);
    t.after(() => Object.assign(globalThis, previous));
    t.mock.method(URL, 'createObjectURL', value => { blob = value; return 'blob:prueba'; });

    const counts = {autos: 12, motos: 4, micros: 1, total: 17};
    const result = {
        desde: '2026-12-14T12:00:00Z', hasta: '2026-12-14T13:00:00Z',
        intersecciones: ['DEMO_INT_01'], resumen: {validacion: counts},
        items: [{prueba: true, interseccion: 'DEMO_INT_01', acceso: 'N', carril: 'N_0', ...counts}],
    };
    initReports(async url => { requested = url; return result; }, () => '2026-12-14T08:00');
    element('reportHasta').value = '2026-12-14T09:00';
    element('reportContext').value = 'validacion';
    element('reportIntersection').value = 'DEMO_INT_01';
    assert.equal(await loadReports(), true);
    assert.match(requested, /interseccion=DEMO_INT_01&prueba=true$/);
    assert.equal(element('reportExcel').disabled, false);
    assert.equal(element('reportCsv').disabled, false);
    element('reportCsv').click();
    element('reportExcel').click();
    const [[csvName, csv], [xlsxName, xlsx]] = downloads;
    assert.equal(csvName, 'CYSA_Reporte_Conteos.csv');
    assert.match(await csv.text(), /"Validación";"DEMO_INT_01";"N";"N_0";"12";"4";"1";"17";"2026/);
    assert.equal(xlsxName, 'CYSA_Reporte_Conteos.xlsx');
    assert.equal(xlsx.type, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
    const worksheet = zipParts(Buffer.from(await xlsx.arrayBuffer())).get('xl/worksheets/sheet1.xml');
    assert.match(worksheet, /<autoFilter ref="B13:I14"/);
    assert.match(worksheet, /<c r="I14" s="9"><v>17<\/v><\/c>/);
    assert.match(worksheet, /<c r="F10" s="9"><v>17<\/v><\/c>/);
    assert.match(worksheet, /DEMO_INT_01/);

    element('reportForm').input();
    assert.equal(element('reportExcel').disabled, true);
    assert.equal(element('reportCsv').disabled, true);
    element('reportCsv').click();
    element('reportExcel').click();
    assert.equal(downloads.length, 2);
});
