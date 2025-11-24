import argparse
import numpy as np
import pandas as pd
import gymnasium as gym
from gymnasium import spaces
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.callbacks import BaseCallback
from datetime import datetime


# ----------------------- Modulo 1: Configurazione e caricamento dati -----------------------

parser = argparse.ArgumentParser(description="Quarter-car suspension model RL PPO Reware ponderated")
parser.add_argument("--mass", type=float, required=True, help="Massa sospesa [kg]")
parser.add_argument("--delta", type=float, required=True, help="Altezza della cabina a riposo [m]")
parser.add_argument("--spring", type=float, required=True, help="Costante elastica della molla [N/m]")
parser.add_argument("--damper_min", type=float, required=True, help="Costante di viscosità [Ns/m] minima")
parser.add_argument("--damper_max", type=float, required=True, help="Costante di viscosità [Ns/m] massima")
parser.add_argument("--damper_fragm", type=int, required=True, help="Costante di viscosità [Ns/m] numero frammenti")
parser.add_argument("--input_csv", type=str, required=True, help="File CSV di input profilo strada")
parser.add_argument("--nt", type=str, required=True, help="Cicli di train")
args = parser.parse_args()

# Array viscosità ammissibili
viscosita_array = np.linspace(args.damper_min, args.damper_max, args.damper_fragm)

# Caricamento profilo stradale
df_profilo = pd.read_csv(args.input_csv)
distanza_strada = df_profilo.iloc[:, 0].values
elevazione_strada = df_profilo.iloc[:, 1].values
PASSO_STRADA = distanza_strada[1] - distanza_strada[0]

print("Profilo caricato:", df_profilo.shape)
print(f"Primi valori distanza: {distanza_strada[:5]}, elevazione: {elevazione_strada[:5]}")
print("Viscosità disponibili:", viscosita_array)

# ----------------------- Modulo 2: Definizione ambiente Gymnasium -----------------------

class QuarterCarEnv(gym.Env):
    def __init__(self, massa, distanza_riposo, k_molla, viscosita_array, strada_d, strada_e):
        super(QuarterCarEnv, self).__init__()
        self.massa = massa
        self.distanza_riposo = distanza_riposo
        self.k_molla = k_molla
        self.viscosita_array = viscosita_array
        self.strada_d = strada_d
        self.strada_e = strada_e
        self.n_steps = len(strada_d)
        self.dt = strada_d[1] - strada_d[0]

        high = np.array([2.0, 20.0, 1.0, 10.0], dtype=np.float32)
        self.observation_space = spaces.Box(low=-high, high=high, dtype=np.float32)
        self.action_space = spaces.Discrete(len(viscosita_array))

        # Pesi della reward (modificabili)
        self.w_acc = 0.7    # peso accelerazione
        self.w_disp = 0.3   # peso spostamento dalla posizione di riposo
    
        self.reset()
    
    def step(self, action):
        c_damper = self.viscosita_array[action]
        strada_elev_now = self.strada_e[self.idx]
        strada_elev_next = self.strada_e[self.idx + 1] if self.idx + 1 < self.n_steps else strada_elev_now
        strada_vel = (strada_elev_next - strada_elev_now) / self.dt

        x, v = self.state[0], self.state[1]
        #f_elev = self.k_molla * (strada_elev_now - self.distanza_riposo)

        a = (-self.k_molla * (x - self.distanza_riposo - strada_elev_now) - c_damper * (v - strada_vel) - self.massa * 9.81) / self.massa

        v_next = v + a * self.dt
        x_next = x + v_next * self.dt
        self.state = np.array([x_next, v_next], dtype=np.float32)

        self.idx += 1
        terminated = self.idx >= (self.n_steps - 1)

        obs = np.array([x_next, v_next, strada_elev_now, strada_vel], dtype=np.float32)

        # Reward combinata: pesi su accelerazione e spostamento
        reward = -(self.w_acc * np.abs(a) + self.w_disp * np.abs(x_next - self.distanza_riposo))

        info = {
            'distanza': self.strada_d[self.idx - 1],
            'elevazione': strada_elev_now,
            'x_massa': x_next,
            'v_massa': v_next,
            'a_massa': a,
            'c_damper_chosen': c_damper,
            'reward': reward
        }

        return obs, reward, terminated, False, info
    
    def reset(self, seed=None, options=None):
        self.idx = 0
        x0 = self.distanza_riposo
        self.state = np.array([x0, 0.0], dtype=np.float32)
        strada_elev_now = self.strada_e[self.idx]
        strada_vel = (self.strada_e[self.idx + 1] - strada_elev_now) / self.dt
        obs = np.array([x0, 0.0, strada_elev_now, strada_vel], dtype=np.float32)
        return obs, {}

    def render(self, mode='human'):
        pass  # Non implementato

# Istanzia ambiente
env = QuarterCarEnv(
    args.mass,
    args.delta,
    args.spring,
    viscosita_array,
    distanza_strada,
    elevazione_strada
)

# Verifica ambiente
check_env(env, warn=True)

# ----------------------- Modulo 3: Addestramento modello PPO -----------------------

class TrainingLoggerCallback(BaseCallback):
    def __init__(self, verbose=1):
        super(TrainingLoggerCallback, self).__init__(verbose)

    def _on_step(self) -> bool:
        if self.n_calls % 50 == 0:
            r = self.model.ep_info_buffer[-1]['r'] if len(self.model.ep_info_buffer) > 0 else 'N/A'
            print(f"Step: {self.n_calls}, Reward medio recente: {r}")
        return True

MODEL_PATH = "ppo_quartercar_model"

model = PPO(
    "MlpPolicy",
    env,
    verbose=1,
    tensorboard_log="./ppo_quartercar_tensorboard/",
    device="auto"
)

print("Inizio addestramento...")
#model.learn(total_timesteps=100000, callback=TrainingLoggerCallback())
model.learn(total_timesteps=int(args.nt), callback=TrainingLoggerCallback())
print("Addestramento completato.")

model.save(MODEL_PATH)
print(f"Modello salvato in: {MODEL_PATH}")

# ----------------------- Modulo 4: Simulazione e salvataggio -----------------------

def simulate_and_save(env, model, output_csv_path):
    obs, _ = env.reset()
    terminated = False

    distanza_list = []
    elevazione_list = []
    x_massa_list = []
    v_massa_list = []
    a_massa_list = []
    viscosita_list = []
    reward_list = []

    while not terminated:
        action, _states = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated, info = env.step(action)

        distanza_list.append(info['distanza'])
        elevazione_list.append(info['elevazione'])
        x_massa_list.append(info['x_massa'])
        v_massa_list.append(info['v_massa'])
        a_massa_list.append(info['a_massa'])
        viscosita_list.append(info['c_damper_chosen'])
        reward_list.append(info['reward'])

    df_output = pd.DataFrame({
        'distance_m': distanza_list,
        'height_m': elevazione_list,
        'cab_position_PPO_Rp': x_massa_list,
        'cab_speed_PPO_Rp': v_massa_list,
        'cab_accel_PPO_Rp': a_massa_list,
        'damper_PPO_Rp': viscosita_list,
        'reward_PPO_Rp': reward_list
    })

    df_output.to_csv(output_csv_path, index=False)
    print(f"Risultati salvati in: {output_csv_path}")

now = datetime.now()
hms = now.strftime("%H%M%S")
OUTPUT_CSV_PATH = f"csv1_sym/sym_DRL_PPO_Rp_M{args.mass}_K{args.spring}_Cm{args.damper_min}_CM{args.damper_max}_Z{args.delta}_nt{args.nt}_{hms}.csv"

model = PPO.load(MODEL_PATH, env=env)
simulate_and_save(env, model, OUTPUT_CSV_PATH)
