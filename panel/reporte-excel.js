// El libro se genera en el navegador a partir del mismo resultado que el CSV.
const spreadsheet = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
const documentRelations = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
const packageRelations = 'http://schemas.openxmlformats.org/package/2006/relationships';
const workbookType = 'application/vnd.openxmlformats-officedocument.spreadsheetml';
const xmlHeader = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
const sheetName = 'Conteos';
const headerRow = 13;
const style = {
    normal: 0, title: 1, subtitle: 2, label: 3, date: 4, header: 5,
    stripe: 6, number: 7, stripeNumber: 8, total: 9, totalStripe: 10, section: 11,
};

function xmlText(value) {
    return String(value).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, '')
        .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

function cell(ref, value, format = style.normal) {
    if (typeof value === 'number' && Number.isFinite(value)) {
        return `<c r="${ref}" s="${format}"><v>${value}</v></c>`;
    }
    return `<c r="${ref}" s="${format}" t="inlineStr"><is><t xml:space="preserve">${xmlText(value)}</t></is></c>`;
}

function row(index, height, cells) {
    return `<row r="${index}" ht="${height}" customHeight="1">${cells.join('')}</row>`;
}

function utcCell(ref, value) {
    const millis = Date.parse(value);
    if (!Number.isFinite(millis) || millis < Date.UTC(1900, 0, 1)) return cell(ref, value);
    const leapDay = millis < Date.UTC(1900, 2, 1) ? 1 : 0;
    return cell(ref, millis / 86400000 + 25569 - leapDay, style.date);
}

function sheet(headings, data, summary, filters) {
    const firstColumn = 'B'.charCodeAt(0);
    const cells = (index, values, format) => values.map((value, column) =>
        cell(String.fromCharCode(firstColumn + column) + index, value, format(column)));
    const rows = [
        row(2, 25, cells(2, ['CYSA | Reporte de conteos', '', '', '', '', '', '', ''], () => style.title)),
        row(3, 16, [cell('B3', sheetName, style.subtitle)]),
        row(5, 17, [cell('B5', 'Desde UTC', style.label), utcCell('C5', filters.desde),
            cell('F5', 'Contexto', style.label), cell('G5', filters.contexto)]),
        row(6, 28, [cell('B6', 'Hasta UTC (exclusivo)', style.label), utcCell('C6', filters.hasta),
            cell('F6', 'Intersección', style.label), cell('G6', filters.interseccion)]),
        row(8, 17, [cell('B8', 'Totales por contexto', style.section)]),
        row(9, 18, cells(9, [headings[0], ...headings.slice(4)], () => style.header)),
        ...summary.map((values, i) => row(10 + i, 17, cells(10 + i, values, j =>
            j === 0 ? style.stripe : j === 4 ? style.total : style.stripeNumber))),
        row(headerRow, 21, cells(headerRow, headings, () => style.header)),
    ];
    const widths = [25, 27, 15, 15, 14, 14, 14, 15];
    for (const [i, values] of data.entries()) {
        for (let j = 1; j <= 3; j++) widths[j] = Math.max(widths[j], String(values[j]).length + 4);
        const index = headerRow + 1 + i;
        const shaded = i % 2 === 1;
        rows.push(row(index, 17, cells(index, values, j => j < 4 ? (shaded ? style.stripe : style.normal)
            : j === 7 ? (shaded ? style.totalStripe : style.total) : (shaded ? style.stripeNumber : style.number))));
    }
    const range = `B${headerRow}:I${headerRow + data.length}`;
    return `<worksheet xmlns="${spreadsheet}">
<sheetPr><tabColor rgb="FF158064"/><pageSetUpPr fitToPage="1"/></sheetPr>
<sheetViews><sheetView showGridLines="0" workbookViewId="0"><pane ySplit="${headerRow}" topLeftCell="A14" activePane="bottomLeft" state="frozen"/><selection pane="bottomLeft" activeCell="B14" sqref="B14"/></sheetView></sheetViews>
<sheetFormatPr defaultRowHeight="15"/>
<cols><col min="1" max="1" width="2" customWidth="1"/>${widths.map((width, i) =>
        `<col min="${i + 2}" max="${i + 2}" width="${width}" customWidth="1"/>`).join('')}</cols>
<sheetData>${rows.join('')}</sheetData>
<autoFilter ref="${range}"/>
<mergeCells count="3"><mergeCell ref="B2:I2"/><mergeCell ref="G5:I5"/><mergeCell ref="G6:I6"/></mergeCells>
<pageMargins left="0.25" right="0.25" top="0.25" bottom="0.25" header="0.15" footer="0.15"/>
<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/>
</worksheet>`;
}

function styles() {
    const fonts = [
        [10, '17283C'], [14, '17283C', true], [10, '4F6478'],
        [10, 'FFFFFF', true], [10, '145E4D', true],
    ].map(([size, color, bold]) =>
        `<font>${bold ? '<b/>' : ''}<sz val="${size}"/><color rgb="FF${color}"/><name val="Arial"/></font>`);
    const fills = ['F1F5F8', '16314A', 'E7F5EE', 'D5EDE0'].map(color =>
        `<fill><patternFill patternType="solid"><fgColor rgb="FF${color}"/><bgColor indexed="64"/></patternFill></fill>`);
    const formats = [
        [0, 0], [1, 0, 0, 1], [2, 0], [4, 0], [0, 0, 164],
        [3, 3, 0, 0, 'center'], [0, 2], [0, 0, 3], [0, 2, 3],
        [4, 4, 3], [4, 5, 3], [4, 0],
    ];
    const xfs = formats.map(([font, fill, num = 0, border = 0, alignment]) =>
        `<xf numFmtId="${num}" fontId="${font}" fillId="${fill}" borderId="${border}" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyNumberFormat="1" applyAlignment="1"><alignment vertical="center"${alignment ? ` horizontal="${alignment}"` : ''} wrapText="1"/></xf>`);
    return `<styleSheet xmlns="${spreadsheet}">
<numFmts count="1"><numFmt numFmtId="164" formatCode="dd/mm/yyyy hh:mm:ss"/></numFmts>
<fonts count="${fonts.length}">${fonts.join('')}</fonts>
<fills count="${fills.length + 2}"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>${fills.join('')}</fills>
<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left/><right/><top/><bottom style="thin"><color rgb="FF81BFAF"/></bottom><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="${xfs.length}">${xfs.join('')}</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>`;
}

function packageParts(worksheet) {
    return {
        '[Content_Types].xml': `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="${workbookType}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="${workbookType}.styles+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="${workbookType}.worksheet+xml"/></Types>`,
        '_rels/.rels': `<Relationships xmlns="${packageRelations}"><Relationship Id="rId1" Type="${documentRelations}/officeDocument" Target="xl/workbook.xml"/></Relationships>`,
        'xl/workbook.xml': `<workbook xmlns="${spreadsheet}" xmlns:r="${documentRelations}">
<bookViews><workbookView/></bookViews><sheets><sheet name="${sheetName}" sheetId="1" r:id="rId1"/></sheets>
<definedNames><definedName name="_xlnm.Print_Titles" localSheetId="0">${sheetName}!$1:$${headerRow}</definedName></definedNames>
<calcPr calcId="191029" calcMode="autoNoTable" iterate="1" iterateCount="100" iterateDelta="0.001"/>
</workbook>`,
        'xl/_rels/workbook.xml.rels': `<Relationships xmlns="${packageRelations}">
<Relationship Id="rId1" Type="${documentRelations}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="${documentRelations}/styles" Target="styles.xml"/>
</Relationships>`,
        'xl/styles.xml': styles(),
        'xl/worksheets/sheet1.xml': worksheet,
    };
}

const crcTable = Uint32Array.from({length: 256}, (_, n) => {
    for (let bit = 0; bit < 8; bit++) n = (n >>> 1) ^ (n & 1 ? 0xEDB88320 : 0);
    return n;
});

// ZIP con método Store. Las entradas OOXML se escriben sin depender de un CDN.
function zip(files) {
    const encoder = new TextEncoder();
    const body = [], directory = [];
    let offset = 0, directorySize = 0;
    for (const [path, xml] of Object.entries(files)) {
        const name = encoder.encode(path);
        const data = encoder.encode(xmlHeader + xml);
        let crc = 0xFFFFFFFF;
        for (const byte of data) crc = (crc >>> 8) ^ crcTable[(crc ^ byte) & 255];
        crc ^= 0xFFFFFFFF;
        const local = new DataView(new ArrayBuffer(30));
        local.setUint32(0, 0x04034B50, true);
        local.setUint16(4, 20, true);
        local.setUint16(12, 33, true); // 1980-01-01 en fecha DOS.
        local.setUint32(14, crc, true);
        local.setUint32(18, data.length, true);
        local.setUint32(22, data.length, true);
        local.setUint16(26, name.length, true);
        const entry = new DataView(new ArrayBuffer(46));
        entry.setUint32(0, 0x02014B50, true);
        entry.setUint16(4, 20, true);
        new Uint8Array(entry.buffer, 6, 26).set(new Uint8Array(local.buffer, 4, 26));
        entry.setUint32(42, offset, true);
        body.push(local.buffer, name, data);
        directory.push(entry.buffer, name);
        offset += local.byteLength + name.byteLength + data.byteLength;
        directorySize += entry.byteLength + name.byteLength;
    }
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054B50, true);
    end.setUint16(8, directory.length / 2, true);
    end.setUint16(10, directory.length / 2, true);
    end.setUint32(12, directorySize, true);
    end.setUint32(16, offset, true);
    return new Blob([...body, ...directory, end.buffer], {type: `${workbookType}.sheet`});
}

export function exportCountWorkbook(headings, data, summary, filters) {
    if (data.length + headerRow > 1048576) {
        throw new Error('El reporte supera el límite de filas de Excel. Acorta el período o descarga el CSV.');
    }
    return zip(packageParts(sheet(headings, data, summary, filters)));
}
