import argparse
import pandas as pd
import numpy as np

# --- Parsin parametri ---
parser = argparse.ArgumentParser(description="Quarter-car suspension model, esplicit Euler (step regolare)")
parser.add_argument("--mass", type=float, required=True, help="Massa sospesa [kg]")
parser.add_argument("--delta", type=float, required=True, help="Altezza della cabina a riposo [m]")
parser.add_argument("--spring", type=float, required=True, help="Costante elastica della molla [N/m]")
parser.add_argument("--damper_min", type=float, required=True, help="Costante di viscosità [Ns/m] minima")
parser.add_argument("--damper_max", type=float, required=True, help="Costante di viscosità [Ns/m] massima")
parser.add_argument("--damper_fragm", type=int, required=True, help="Costante di viscosità [Ns/m] numero frammenti")
parser.add_argument("--input_csv", type=str, required=True, help="File CSV di input profilo strada")
args = parser.parse_args()

# --- Lettura profilo strada ---
data = pd.read_csv(args.input_csv)
distance = data["distance_m"].values
height = data["height_m"].values

# --- Calcolo passo temporale fisso ---
# Si assume velocità orizzontale costante a 1 m/s => dt uguale ad avanzamento di distance_m
if len(distance) < 2:
    raise ValueError("Il file CSV deve contenere almeno due step di distanza.")
step_distance = distance[1] - distance[0]   # Differenza fissa tra i punti
dt = step_distance / 1.0                    # dt = distanza / velocità_orizzontale (= 1 m/s)
n_steps = len(distance)

# --- Preparazione variabili cabina ---
cab_pos = np.zeros(n_steps)
cab_vel = np.zeros(n_steps)
cab_acc = np.zeros(n_steps)
cab_dbe = np.zeros(n_steps)  # salvataggio damper best di ogni step

damp_arr = np.linspace(args.damper_min, args.damper_max, args.damper_fragm)  # set valori viscosità per studio

# Condizioni iniziali
cab_pos[0] = args.delta
cab_vel[0] = 0.0

# Calcolo velocità verticale profilo strada (derivata semplice)
road_velocity = np.gradient(height, dt)

# --- alpha: fattore di costo per rapportare accelerazione e spostamento ---
alpha = 1.0  # equilibrio: accel vs corsa (da cambiare in base ai risultati)
# ---------------------------------------------------------

# --- simulazione ---
for i in range(0, n_steps - 1):
    y = height[i]
    y_dot = road_velocity[i]

    acc_min = float("inf")
    #acc_min = 0.0 #########TEST
    damper_best = args.damper_min
    best_acc = 0.0

    for damper_t in damp_arr:
        # calcolo accelerazione provvisoria
        acc_trial = (- args.mass * 9.81 - damper_t * (cab_vel[i] - y_dot)
                     - args.spring * (cab_pos[i] - y - args.delta)) / args.mass
        # costo: accelerazione + escursione
        costo_trial = abs(acc_trial) + alpha * abs(cab_pos[i] - y - args.delta)

        # minimizzazione costo
        if costo_trial < acc_min:
        #if costo_trial > acc_min:  #########TEST
            acc_min = costo_trial
            damper_best = damper_t
            best_acc = acc_trial

    #print(f"best_acc:{best_acc} - damper_best:{damper_best}------------------------------------")
    cab_acc[i] = best_acc
    cab_dbe[i+1] = damper_best
    cab_vel[i+1] = cab_vel[i] + cab_acc[i] * dt
    cab_pos[i+1] = cab_pos[i] + cab_vel[i] * dt
# ---------------------------------------------------------

# --- Scrittura file output ---
output = pd.DataFrame({
    "distance_m": distance,
    "height_m": height,
    "cab_position_m_Bv3": cab_pos,
    "cab_speed_m_s_Bv3": cab_vel,
    "cab_accel_m_s2_Bv3": cab_acc,
    "damper_best_Bv3": cab_dbe
})

outname = (
    f"csv1_sym/sym_best_viscV3_M{args.mass}_K{args.spring}_Cm{args.damper_min}_CM{args.damper_max}_Z{args.delta}.csv"
)
output.to_csv(outname, index=False)
print(f"File scritto: {outname}")
