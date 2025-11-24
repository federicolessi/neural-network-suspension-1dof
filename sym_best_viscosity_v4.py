import argparse
import pandas as pd
import numpy as np
import os

# --- Parsing parametri ---
parser = argparse.ArgumentParser(description="Quarter-car model con ottimizzazione brute-force del damper (orizzonte H=5)")
parser.add_argument("--mass", type=float, required=True, help="Massa sospesa [kg]")
parser.add_argument("--delta", type=float, required=True, help="Altezza cabina a riposo [m]")
parser.add_argument("--spring", type=float, required=True, help="Costante elastica molla [N/m]")
parser.add_argument("--damper_min", type=float, required=True, help="Valore minimo smorzatore [Ns/m]")
parser.add_argument("--damper_max", type=float, required=True, help="Valore massimo smorzatore [Ns/m]")
parser.add_argument("--damper_fragm", type=int, required=True, help="Numero frammenti viscosità")
parser.add_argument("--input_csv", type=str, required=True, help="File CSV profilo strada")
args = parser.parse_args()

# --- Lettura profilo strada ---
data = pd.read_csv(args.input_csv)
distance = data["distance_m"].values
height = data["height_m"].values

if len(distance) < 2:
    raise ValueError("Il file CSV deve contenere almeno due step.")

step_distance = distance[1] - distance[0]
speed = 1.0                                # velocità veicolo fissa [m/s]
dt = step_distance / speed
n_steps = len(distance)

# --- Derivata profilo strada ---
road_velocity = np.gradient(height, dt)

# --- Array principali ---
cab_pos = np.zeros(n_steps)
cab_vel = np.zeros(n_steps)
cab_acc = np.zeros(n_steps)
cab_dbe = np.zeros(n_steps)

# --- Condizioni iniziali corrette (equilibrio statico) ---
cab_pos[0] = height[0] + args.delta - args.mass * 9.81 / args.spring
cab_vel[0] = 0.0

# --- Insieme dei possibili damper ---
damp_arr = np.linspace(args.damper_min, args.damper_max, args.damper_fragm)

# --- Parametri funzione di costo ---
H = 5                       # orizzonte di predizione (passi)
wa = 1.0 / (2 * 9.81) ** 2  # peso accelerazione
wx = 1.0 / (0.05) ** 2      # peso posizione relativa
wv = 1.0 / (0.5) ** 2       # peso velocità

# --- Simulazione principale ---
for i in range(0, n_steps - 1):
    y = height[i]
    y_dot = road_velocity[i]

    best_cost = float("inf")
    damper_best = args.damper_min
    best_acc = 0.0

    # test di ciascun damper candidato
    for damper_t in damp_arr:
        # stato corrente
        x_pred = cab_pos[i]
        v_pred = cab_vel[i]

        total_cost = 0.0

        # predizione sui prossimi H passi (senza aggiornare lo stato reale)
        for h in range(H):
            idx = i + h
            if idx >= n_steps - 1:
                break

            yh = height[idx]
            y_dot_h = road_velocity[idx]
            y_next = height[idx + 1]

            # accelerazione con damper fisso
            a_pred = (- args.mass * 9.81
                      - damper_t * (v_pred - y_dot_h)
                      - args.spring * (x_pred - yh - args.delta)) / args.mass

            # aggiornamento semi-implicito
            v_pred_next = v_pred + a_pred * dt
            x_pred_next = x_pred + v_pred_next * dt

            # corsa relativa futura
            rel_def = x_pred_next - y_next - args.delta

            # costo cumulato
            J = wa * (a_pred ** 2) + wx * (rel_def ** 2) + wv * (v_pred_next ** 2)
            total_cost += J

            # avanza la predizione
            v_pred = v_pred_next
            x_pred = x_pred_next

        # verifica minimo
        if total_cost < best_cost:
            best_cost = total_cost
            damper_best = damper_t

    # applica damper migliore al passo reale
    y = height[i]
    y_dot = road_velocity[i]
    best_acc = (- args.mass * 9.81
                - damper_best * (cab_vel[i] - y_dot)
                - args.spring * (cab_pos[i] - y - args.delta)) / args.mass

    # aggiorna stato reale
    cab_acc[i] = best_acc
    cab_dbe[i + 1] = damper_best
    cab_vel[i + 1] = cab_vel[i] + cab_acc[i] * dt
    cab_pos[i + 1] = cab_pos[i] + cab_vel[i + 1] * dt

# --- Ultimo valore di accelerazione ---
y = height[-1]
y_dot = road_velocity[-1]
cab_acc[-1] = (- args.mass * 9.81
               - cab_dbe[-1] * (cab_vel[-1] - y_dot)
               - args.spring * (cab_pos[-1] - y - args.delta)) / args.mass

# --- Salvataggio output ---
os.makedirs("csv1_sym", exist_ok=True)
output = pd.DataFrame({
    "distance_m": distance,
    "height_m": height,
    "cab_position_m_Bv4": cab_pos,
    "cab_speed_m_s_Bv4": cab_vel,
    "cab_accel_m_s2_Bv4": cab_acc,
    "damper_best_Bv4": cab_dbe
})

outname = (
    f"csv1_sym/sym_best_viscV4_M{args.mass}_K{args.spring}_Cm{args.damper_min}_CM{args.damper_max}_Z{args.delta}.csv"
)
output.to_csv(outname, index=False)
print(f"File scritto: {outname}")
