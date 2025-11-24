import argparse
import sys
import os
import pandas as pd

def main():
    if len(sys.argv) != 5:
        print("Uso: python merge_csv.py --input_csv1 file1.csv --input_csv2 file2.csv")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="File merger")
    parser.add_argument("--input_csv1", type=str, required=True, help="File CSV uno")
    parser.add_argument("--input_csv2", type=str, required=True, help="File CSV due")
    args = parser.parse_args()


    file1 = args.input_csv1
    file2 = args.input_csv2

    # Leggi i CSV
    try:
        df1 = pd.read_csv(file1)
        df2 = pd.read_csv(file2)
    except Exception as e:
        print(f"Errore nella lettura dei file: {e}")
        sys.exit(1)

    # Controllo prime tre colonne
    if list(df1.columns[:2]) != list(df2.columns[:2]):
        print("Errore: le prime tre colonne non coincidono nei tre file.")
        sys.exit(1)

    # Colonne extra
    extra1 = df1.columns[2:]
    extra2 = df2.columns[2:]

    # Controllo conflitti
    conflict = set(extra1).intersection(extra2)
    if conflict:
        print(f"Errore: conflitto nei nomi delle colonne extra: {conflict}")
        sys.exit(1)

    # Merge
    merged = pd.concat([df1, df2[extra2]], axis=1)

    # Costruzione nome file output
    base1 = os.path.splitext(os.path.basename(file1))[0]
    base2 = os.path.splitext(os.path.basename(file2))[0]

    # Trova parte comune
    common_prefix_len = 0
    for c1, c2 in zip(base1, base2):
        if c1 == c2:
            common_prefix_len += 1
        else:
            break

    output_name = "csv2_merge/" + base1[common_prefix_len:] + "_" + base2[common_prefix_len:] + ".csv"

    # Salva
    merged.to_csv(output_name, index=False, encoding="utf-8")
    print(f"File creato: {output_name}")

if __name__ == "__main__":
    main()
