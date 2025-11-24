#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import csv
from roadprofile import RoadProfile

def main():
    # --- Parsing degli argomenti da linea di comando ---
    parser = argparse.ArgumentParser(
        description="Genera un profilo stradale sintetico e lo salva in CSV."
    )
    parser.add_argument(
        "--length", "-L", type=float, required=True,
        help="Lunghezza totale del profilo (m)."
    )
    parser.add_argument(
        "--steps", "-N", type=int, required=True,
        help="Numero di step in cui suddividere il profilo."
    )
    parser.add_argument(
        "--iso", "-C", type=str, required=True, choices=list("ABCDEFGH"),
        help="Classe ISO del profilo (A–H)."
    )

    args = parser.parse_args()

    # --- Calcolo dell'intervallo spaziale (dx) ---
    dx = args.length / args.steps

    # --- Creazione e generazione del profilo ---
    rp = RoadProfile()

    try:
        x, profile = rp.get_profile_by_class(args.iso.upper(), L=args.length, dx=dx)
    except ValueError as e:
        print(f"Errore: {e}")
        return

    OUTPUT_CSV_PATH = f"csv0_road/road_profile_ISO8608__Len_{args.length}_NStep_{args.steps}_ISO_{args.iso.upper()}.csv"

    # --- Scrittura su file CSV ---
    with open(OUTPUT_CSV_PATH, mode="w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["distance_m", "height_m"])  # header
        for xi, zi in zip(x, profile):
            writer.writerow([xi, zi])

    print(f"Profilo salvato in: {OUTPUT_CSV_PATH}")

if __name__ == "__main__":
    main()
