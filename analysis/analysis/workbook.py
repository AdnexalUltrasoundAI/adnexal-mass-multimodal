"""Write an English-language review workbook from the current in-memory tables."""

from pathlib import Path
import math

import pandas as pd
import xlsxwriter

TAB_NAMES = {
    "metrics_pct": "01 Performance",
    "confusion_counts": "01 Confusion matrices",
    "accuracy_change_pp": "01 Group changes",
    "reader_mcnemar_pp": "01 Reader changes",
    "sankey_paths": "02 Eight paths",
    "sankey_links": "02 Sankey links",
    "changes": "02 Changes",
    "conditional_rates": "02 Conditional rates",
    "class_transitions": "02 Class transitions",
    "by_outcome": "03 Confidence by outcome",
    "by_pattern": "03 Confidence by path",
    "by_reader": "03 Confidence by reader",
    "within_group_tests": "03 Within groups",
    "between_group_wald": "03 Between groups",
    "four_cells": "04 Four cells",
    "eligibility_pct": "04 Eligibility",
    "subset_accuracy_pct": "04 Subset accuracy",
    "reliance_proportions": "05 Reliance",
    "ar_components": "05 AR components",
}

NOTES = {
    "01": "Accuracy and class metrics are percentages. Paired changes use percentage points. Reader letters apply within each group.",
    "02": "Paths follow HD, AI, FHD. Each patient can contribute multiple assessments. Count one layer of links at a time.",
    "03": "Recorded confidence change equals the final round 2 score minus the round 1 score. The analysis uses all pairs.",
    "04": "Eligibility is reconstructed. Use HD–AI disagreement or a second-round confidence score of 1 or 2.",
    "05": "Reliance estimates are proportions from 0 to 1. Subset membership is reconstructed. Actual AI exposure is unknown.",
}


def export_workbook(path: Path, tables, meta):
    """Use a temporary file so an open workbook cannot truncate an earlier export."""
    temporary = path.with_suffix(".tmp.xlsx")
    options = {"strings_to_formulas": False, "strings_to_urls": False}
    with xlsxwriter.Workbook(temporary, options) as book:
        def style(background, color="#183750", bold=False, size=10, fmt=None):
            props = {"font_name": "Calibri", "font_size": size, "font_color": color,
                     "bold": bold, "bg_color": background, "valign": "vcenter",
                     "indent": 1, "text_wrap": True}
            if fmt:
                props["num_format"] = fmt
            return book.add_format(props)

        title = style("#15344C", "white", True, 15)
        heading = style("#176D70", "white", True, 10)
        note = style("#DFF1EF")
        link = style("#EAF3FA", "#1766A3", True)
        values = {(band, kind): style(shade, fmt=fmt)
                  for band, shade in enumerate(["#F0F6FA", "#FFFFFF"])
                  for kind, fmt in [("plain", None), ("pct", "0.00"), ("scalar", "0.000000"),
                                    ("prob", "0.0000E+00"), ("int", "0")]}

        def sheet(name, width, description):
            ws = book.add_worksheet(name)
            ws.hide_gridlines(2)
            ws.set_zoom(85)
            ws.set_landscape()
            ws.fit_to_pages(1, 0)
            ws.repeat_rows(0, 2)
            ws.merge_range(0, 0, 0, width - 1, name, title)
            ws.set_row(0, 34)
            ws.merge_range(1, 0, 1, width - 1, description, note)
            ws.set_row(1, 34)
            ws.freeze_panes(3, 2)
            return ws

        def write_row(ws, row, entries, types):
            for col, (v, kind) in enumerate(zip(entries, types)):
                if pd.isna(v) or (isinstance(v, float) and not math.isfinite(v)):
                    v = None
                ws.write(row, col, v, values[row % 2, kind])
            ws.set_row(row, 23)

        summary = sheet("Reader study", 9,
                        f"{meta['implementation']} {meta['python']}    |    {meta['patients']} patients    |    "
                        f"{meta['readers']} readers    |    {meta['assessments']:,} paired assessments"
                        f"    |    {meta['bootstrap_draws']:,} patient bootstrap draws")
        summary.set_column(0, 8, 17)
        summary.set_column(0, 0, 22)
        columns = ["Group", "Reader", "Pairs", "HD (%)", "FHD (%)", "Change (pp)",
                   "95% CI low", "95% CI high", "Holm P"]
        summary.write_row(2, 0, columns, heading)
        summary.set_row(2, 29)
        line = 3
        for key in ["accuracy_change_pp", "reader_mcnemar_pp"]:
            for item in tables[key].itertuples():
                write_row(summary, line, [item.group, item.reader or "Pooled", item.assessments,
                                         item.accuracy_r1_pct, item.accuracy_r2_pct, item.estimate,
                                         item.ci_low, item.ci_high, item.p_holm],
                          ["plain", "plain", "int"] + ["pct"] * 5 + ["prob"])
                line += 1
        summary.merge_range(line, 0, line, 8,
                            "A has the highest unaided accuracy within each group. Labels remain fixed in round 2. "
                            "Group and individual tests use separate Holm families. The overall test is unadjusted.", note)
        summary.set_row(line, 34)
        line += 2
        summary.write_row(line, 0, ["Group", "Eligible", "Eligible (%)", "RAIR (%)", "RSR (%)",
                                     "AR (%)", "Down (%)", "Up (%)", "Mean change"], heading)
        summary.set_row(line, 29)
        elig = tables["eligibility_pct"].query("metric == 'rule_positive'")
        rel = tables["reliance_proportions"]
        conf = tables["by_outcome"].query("outcome == 'all'").set_index("group")
        for item in elig.itertuples():
            line += 1
            r = rel[rel.group == item.group].set_index("metric").estimate
            c = conf.loc[item.group]
            write_row(summary, line, [item.group, item.numerator, item.estimate,
                                      r.RAIR * 100, r.RSR * 100, r.AR * 100,
                                      c.decreased_pct, c.increased_pct, c.mean_delta],
                      ["plain", "int"] + ["pct"] * 7)
        line += 1
        summary.merge_range(line, 0, line, 8,
                            "Eligibility and reliance use the second-round confidence rule. "
                            "Confidence changes use all assessments. Eligibility does not establish AI display.", note)
        summary.set_row(line, 30)
        line += 2
        summary.merge_range(line, 0, line, 8, "Table index     /     Select a table name to open it", heading)
        summary.set_row(line, 26)
        for stem, data in tables.items():
            name = TAB_NAMES[stem]
            line += 1
            summary.merge_range(line, 0, line, 2, "", link)
            summary.write_url(line, 0, f"internal:'{name}'!A1", link, name)
            summary.merge_range(line, 3, line, 7, stem + ".csv", values[line % 2, "plain"])
            summary.write(line, 8, len(data), values[line % 2, "int"])
            summary.set_row(line, 22)
            ws = sheet(name, len(data.columns), NOTES[name[:2]])
            ws.write_row(2, 0, data.columns.tolist(), heading)
            ws.set_row(2, 36)
            ws.autofilter(2, 0, len(data) + 2, len(data.columns) - 1)
            kinds = []
            for j, field in enumerate(data):
                field_width = max([len(v) for v in data[field] if isinstance(v, str)] + [0])
                ws.set_column(j, j, max(16, field_width + 4, min(len(field) + 4, 30)))
                if field.startswith("p_"):
                    kind = "prob"
                elif field in {"numerator", "denominator"}:
                    kind = "int"
                elif pd.api.types.is_float_dtype(data[field]):
                    kind = "scalar"
                else:
                    kind = "plain"
                kinds.append(kind)
            for i, record in enumerate(data.itertuples(index=False, name=None), 3):
                write_row(ws, i, record, kinds)
    temporary.replace(path)
