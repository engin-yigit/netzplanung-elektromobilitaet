"""Analyze the complete NOW survey using non-personal technical fields only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from emob_netz.now_survey import TECHNICAL_COLUMNS, summarize, SHARE_LABELS, FREQUENCIES, WORK_LABELS, clean


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-reference', action='store_true', help='Write the public aggregate')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'data/now_manifest.json').read_text())
    raw = ROOT / 'data/raw/now'
    for name in ['metadata.xlsx', 'survey.csv']:
        item = manifest['files'][name]
        path = raw / name
        if item['status'] != 'available_locally' or not path.is_file():
            raise ValueError(f'Complete source version required: {name}')
        if path.stat().st_size != item['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError(f'Source size or checksum mismatch: {name}')
    dictionary = pd.read_excel(raw / 'metadata.xlsx', sheet_name='Metadaten', header=None)
    # Verify wording and category order against the variable dictionary.
    for code, expected in [('FPL8', SHARE_LABELS), ('FPL4', FREQUENCIES), ('FOL2', WORK_LABELS)]:
        matches = dictionary.index[(dictionary[2] == 'F') & (dictionary[4] == code)]
        if len(matches) != 1:
            raise ValueError(f'Expected one question in the dictionary: {code}')
        answers = []
        for _, source_row in dictionary.loc[matches[0]+1:].iterrows():
            if source_row[2] in ['F', 'G']:
                break
            if source_row[2] == 'A':
                answers.append(clean(source_row[6]))
        if answers != expected:
            raise ValueError(f'Response categories changed: {code}')
    frame = pd.read_csv(raw / 'survey.csv', sep=';', encoding='utf-8-sig',
                        dtype=str, keep_default_na=False, usecols=TECHNICAL_COLUMNS)
    report = {
        'source_url': manifest['catalog_url'], 'source_files': manifest['files'],
        'published_report_completed_responses': 51893,
        'raw_csv_response_rows': len(frame),
        'raw_minus_published_response_count': len(frame)-51893,
        'row_count_policy': 'Alle Quellzeilen erhalten. Der Unterschied von einer Zeile zwischen Bericht und Export ist dokumentiert.',
        'unit': 'Eine Antwort zum Referenzfahrzeug je Fragebogen. Keine Gewichtung nach Fahrzeugpopulation.',
        'scope': 'Selbstauskunft von KfW-440-Geförderten 2022. Repräsentativität für heutige ländliche Flotten offen.',
        'primary_group': 'Eindeutig zugeordnetes BEV-Referenzfahrzeug und Wohnort im Gebäude der geförderten Wallbox',
        'type_policy': 'Antriebsangabe des Referenzfahrzeugs, ersatzweise eindeutige BEV-/PHEV-Haushaltszahlen. Fehlende Zahlen sind unbekannt. Gemischte Flotten ohne Referenz und Widersprüche bleiben ungeklärt.',
        'mean_policy': 'Konservative Intervallgrenzen aus den Antwortklassen. Keine Mittelwertschätzung über Klassenmitten.',
        'matrix_policy': 'Mehrfachantworten möglich. Nenner sind Befragte mit mindestens einer Auswahl. Vollständig leere Matrix bedeutet fehlend oder nicht gefragt.',
        'privacy': 'Postleitzahl, Personenkennung, Datumsfelder und Freitext werden weder gelesen noch exportiert. Keine Einzelergebnisse gespeichert.',
        **summarize(frame),
    }
    if args.write_reference:
        path = ROOT / 'results/data/now_survey_reference.json'
    else:
        path = ROOT / 'results/generated/now_survey.json'
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    print(json.dumps(report['data_quality'], indent=2))
    for name, group in report['groups'].items():
        print(name, 'n=',group['respondents'], 'Share n=',group['valid_home_share_responses'],
              'Anteil über 90 %=',group['fraction_over_90_home'], flush=True)


if __name__ == '__main__':
    main()
