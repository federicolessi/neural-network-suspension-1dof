import argparse
import pandas as pd
import numpy as np

# --- Parsin parametri ---
parser = argparse.ArgumentParser(description="Quarter-car suspension model, esplicit Euler (step regolare)")
parser.add_argument("--mass", type=float, required=True, help="Massa sospesa [kg]")
parser.add_argument("--delta", type=float, required=True, help="Altezza della cabina a riposo [m]")
parser.add_argument("--spring", type=float, required=True, help="Costante elastica della molla [N/m]")
parser.add_argument("--damper", type=float, required=True, help="Costante di viscosità [Ns/m]")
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

# Condizioni iniziali
#cab_pos[0] = args.delta
cab_pos[0] = height[0] + args.delta - args.mass*9.81/args.spring
cab_vel[0] = 0.0

# Calcolo velocità verticale profilo strada (derivata semplice)
road_velocity = np.gradient(height, dt)

# --- Simulazione con Euler esplicito ---
for i in range(0, n_steps - 1):
    # x(t) = cab_pos[i-1]; v(t) = cab_vel[i-1]
    # Profilo stradale e sua derivata
    y = height[i]
    y_dot = road_velocity[i]
    # Equazione differenziale: acc = (-c*(v-y_dot) - k*(x-y)) / m
    cab_acc[i] = (- args.mass * 9.81 - args.damper * (cab_vel[i] - y_dot) - args.spring * (cab_pos[i] - y - args.delta)) / args.mass
    cab_vel[i+1] = cab_vel[i] + cab_acc[i] * dt
    cab_pos[i+1] = cab_pos[i] + cab_vel[i] * dt

# --- Scrittura file output ---
output = pd.DataFrame({
    "distance_m": distance,
    "height_m": height,
    "cab_position_m_v2": cab_pos,
    "cab_speed_m_s_v2": cab_vel,
    "cab_accel_m_s2_v2": cab_acc
})

outname = (
    f"csv1_sym/sym_fixed_visc_v2_M{args.mass}_K{args.spring}_C{args.damper}_Z0{args.delta}.csv"
)
output.to_csv(outname, index=False)
print(f"File scritto: {outname}")
