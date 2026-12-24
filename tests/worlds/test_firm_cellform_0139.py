"""Order 0139, after round 2 (Cowork's ruling): a cell is printed as the file writes it, its number format honoured
(currency, thousands, decimals, percent, a unit); a cell with no format stays the bare number, as today."""
import io
import zipfile

from cubbyllm.worlds.firm import office

WB = ('<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
      '<sheet name="Rates" sheetId="1" r:id="rId1"/></sheets></workbook>')
RELS = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
STYLES = ('<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="2">'
          '<numFmt numFmtId="164" formatCode="&quot;$&quot;#,##0.00"/><numFmt numFmtId="165" formatCode="0.0 &quot;m&quot;"/>'
          '</numFmts><cellXfs count="5"><xf numFmtId="0"/><xf numFmtId="164"/><xf numFmtId="10"/><xf numFmtId="165"/>'
          '<xf numFmtId="14"/></cellXfs></styleSheet>')
SHEET = ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1">'
         '<c r="A1" t="inlineStr"><is><t>Rate</t></is></c><c r="B1" s="1"><v>1250.5</v></c><c r="C1" s="2"><v>0.125</v></c>'
         '<c r="D1" s="3"><v>14</v></c><c r="E1"><v>92</v></c><c r="F1" s="4"><v>45658</v></c></row></sheetData></worksheet>')


def _book(styles=True) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("xl/workbook.xml", WB)
        z.writestr("xl/_rels/workbook.xml.rels", RELS)
        z.writestr("xl/worksheets/sheet1.xml", SHEET)
        if styles:
            z.writestr("xl/styles.xml", STYLES)
    return b.getvalue()


def test_cells_are_shown_as_their_format_writes_them():
    row = dict(office.xlsx(_book(), "rates.xlsx").tables[0].rows[0][1])
    assert row["B"] == "$1,250.50" and row["C"] == "12.50%" and row["D"] == "14.0 m"
    assert row["E"] == "92" and row["F"] == "2025-01-01"            # no format: bare; a date format: the date


def test_a_book_without_styles_is_read_as_before():
    row = dict(office.xlsx(_book(styles=False), "rates.xlsx").tables[0].rows[0][1])
    assert row["B"] == "1250.5" and row["C"] == "0.125" and row["E"] == "92"


def test_rounding_is_excels_half_away_from_zero():
    assert office.shown(1250.5, "#,##0") == "1,251" and office.shown(0.125, "0%") == "13%"
