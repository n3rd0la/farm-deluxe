# farm_full_game.py
# Farm Deluxe — Eras, Classes & Deep Rebirth System (BALANCEADO)
# Atualização: ajustes de balanceamento para progressão longa
# - XP curva mais suave
# - Custos escalonados de itens
# - Produção automática recalibrada
# - Modificadores de classe ajustados
# - Rebirth dá Ascension Points e +30% multiplicador por rebirth
# - Checkpoint de save por rebirth
# Salve como farm_full_game.py e execute: python farm_full_game.py

import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog
import random
import time
import json
import os

SAVE_FILE = 'save_game.json'
REBRITH_CHECKPOINT = 'checkpoint_rebirth.json'
LEADERBOARD_FILE = 'leaderboard.json'
AUTOSAVE = True

# -------------------------
# Configs: Eras, Items, Classes
# -------------------------
ERAS = [
    {'id':1, 'name':'Fazenda Simples', 'min_level':1, 'max_level':199},
    {'id':2, 'name':'Era Industrial',  'min_level':200, 'max_level':399},
    {'id':3, 'name':'Era Tecnológica', 'min_level':400, 'max_level':599},
    {'id':4, 'name':'Era Futurista',   'min_level':600, 'max_level':799},
    {'id':5, 'name':'Era Divina',      'min_level':800, 'max_level':1000},
]

ITEMS = [
    {'id':'hoe', 'name':'Enxada', 'base_cost':60, 'production':2, 'unlock_era':1},
    {'id':'chicken', 'name':'Galinha', 'base_cost':160, 'production':5, 'unlock_era':1},
    {'id':'tractor', 'name':'Trator', 'base_cost':700, 'production':18, 'unlock_era':2},
    {'id':'factory', 'name':'Fábrica', 'base_cost':3500, 'production':110, 'unlock_era':2},
    {'id':'drone', 'name':'Drone', 'base_cost':15000, 'production':420, 'unlock_era':3},
    {'id':'robot', 'name':'Robô Fazendeiro', 'base_cost':65000, 'production':1500, 'unlock_era':4},
    {'id':'celestial', 'name':'Solo Celestial', 'base_cost':450000, 'production':10000, 'unlock_era':5},
]

# Classe: modificadores ajustados para progressão longa
CLASSES = {
    'None': {
        'name':'Sem Classe', 'unlock_level':1,
        'desc':'Sem bônus de classe.',
        'mod':{'click_mult':1.0, 'auto_mult':1.0, 'xp_mult':1.0}
    },
    'Farmer': {
        'name':'Farmer', 'unlock_level':200,
        'desc':'Foco em clique: +45% por clique e chance de crítico moderada.',
        'mod':{'click_mult':1.45, 'auto_mult':1.0, 'xp_mult':1.0}
    },
    'Industrial': {
        'name':'Industrial', 'unlock_level':400,
        'desc':'Foco em auto: produção automática x2.2.',
        'mod':{'click_mult':1.0, 'auto_mult':2.2, 'xp_mult':1.0}
    },
    'Engineer': {
        'name':'Engineer', 'unlock_level':600,
        'desc':'Foco eficiência: menos XP para upar (15% menos) e eventos positivos.',
        'mod':{'click_mult':1.12, 'auto_mult':1.25, 'xp_mult':0.85}
    },
    'Cyber': {
        'name':'CyberFarmer', 'unlock_level':800,
        'desc':'Foco velocidade: auto x3.2, chance de XP em dobro.',
        'mod':{'click_mult':1.35, 'auto_mult':3.2, 'xp_mult':1.30}
    },
    'Ascended': {
        'name':'Ascended', 'unlock_level':1000,
        'desc':'Classe lendária liberada ao alcançar nível 1000.',
        'mod':{'click_mult':2.2, 'auto_mult':4.5, 'xp_mult':0.6}
    }
}

# -------------------------
# Utilitários
# -------------------------

def now_ts():
    return int(time.time())


def load_json(path, default=None):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# -------------------------
# Game State (balanceado)
# -------------------------
class GameState:
    def __init__(self):
        self.money = 0
        self.per_click = 1
        self.farmers = 0
        self.items = {it['id']:0 for it in ITEMS}

        # XP & Level (mais lento no começo, longo na frente)
        self.level = 1
        self.xp = 0
        self.base_xp_needed = 100  # começo mais alto para progressão longa
        self.xp_needed = self.base_xp_needed
        self.max_level = 1000

        # rebirth/ascension
        self.rebirths = 0
        self.ascension_points = 0
        self.ascension_multiplier = 1.0  # aumenta ganhos permanentemente

        self.player_class = 'None'

        # métricas
        self.total_clicks = 0
        self.total_earned = 0

    def to_dict(self):
        return {
            'money': self.money,
            'per_click': self.per_click,
            'farmers': self.farmers,
            'items': self.items,
            'level': self.level,
            'xp': self.xp,
            'base_xp_needed': self.base_xp_needed,
            'xp_needed': self.xp_needed,
            'max_level': self.max_level,
            'rebirths': self.rebirths,
            'ascension_points': self.ascension_points,
            'ascension_multiplier': self.ascension_multiplier,
            'player_class': self.player_class,
            'total_clicks': self.total_clicks,
            'total_earned': self.total_earned
        }

    def from_dict(self, d):
        for k,v in d.items():
            setattr(self, k, v)

    def get_era(self):
        for era in ERAS:
            if era['min_level'] <= self.level <= era['max_level']:
                return era
        return ERAS[-1]

    def buy_item_cost(self, item_id):
        it = next(filter(lambda x: x['id']==item_id, ITEMS))
        owned = self.items[item_id]
        # escala mais agressiva para longo jogo
        return int(it['base_cost'] * (1.18 ** owned))

    def total_auto_production(self):
        base = self.farmers * 1
        for it in ITEMS:
            base += self.items[it['id']] * it['production']
        cls_mod = CLASSES.get(self.player_class, CLASSES['None'])['mod']['auto_mult']
        return int(base * cls_mod * self.ascension_multiplier)

    def per_click_with_bonus(self):
        cls_mult = CLASSES.get(self.player_class, CLASSES['None'])['mod']['click_mult']
        return int(self.per_click * cls_mult * self.ascension_multiplier)

    def xp_gain(self, amount):
        cls_mult = CLASSES.get(self.player_class, CLASSES['None'])['mod']['xp_mult']
        gained = int(max(1, amount * cls_mult))
        self.xp += gained
        while self.xp >= self.xp_needed and self.level < self.max_level:
            self.level_up()

    def level_up(self):
        if self.level < self.max_level:
            self.level += 1
            self.xp = 0
            # xp curve suave: aumenta base em ~6% por nível
            self.base_xp_needed = int(self.base_xp_needed * 1.06)
            self.xp_needed = int(self.base_xp_needed)

# -------------------------
# App (com balance)
# -------------------------
class FarmApp:
    def __init__(self, root):
        self.root = root
        root.title('Farm Deluxe — Balanceado')
        self.state = GameState()
        self.load_game()

        # UI
        self.top = tk.Frame(root)
        self.top.pack(padx=8, pady=6)
        self.mid = tk.Frame(root)
        self.mid.pack(padx=8, pady=6)
        self.bot = tk.Frame(root)
        self.bot.pack(padx=8, pady=6)

        self.canvas = tk.Canvas(self.top, width=600, height=140, bg='#fffaf0')
        self.canvas.pack()

        self.money_var = tk.StringVar()
        self.money_label = tk.Label(self.top, textvariable=self.money_var, font=('Helvetica', 16, 'bold'))
        self.money_label.pack()

        self.info_var = tk.StringVar()
        self.info_label = tk.Label(self.top, textvariable=self.info_var, font=('Helvetica', 10))
        self.info_label.pack()

        # click
        self.click_btn = tk.Button(self.mid, text='💰 FARMAR', font=('Helvetica',14), width=24, height=2, command=self.on_click)
        self.click_btn.grid(row=0, column=0, rowspan=2, padx=6)

        # upgrades
        self.upf = tk.Frame(self.mid)
        self.upf.grid(row=0, column=1, sticky='n')
        self.btn_upgrade_click = tk.Button(self.upf, text='Upgrade Clique (+1) — 200$', width=32, command=self.buy_click_upgrade)
        self.btn_upgrade_click.pack(pady=4)
        self.btn_buy_farmer = tk.Button(self.upf, text='Comprar Fazendeiro — 250$', width=32, command=self.buy_farmer)
        self.btn_buy_farmer.pack(pady=4)

        # shop
        self.shop_frame = tk.LabelFrame(self.mid, text='Loja de Itens')
        self.shop_frame.grid(row=1, column=1, padx=6, pady=4)
        self.shop_buttons = {}
        for it in ITEMS:
            b = tk.Button(self.shop_frame, text=f"{it['name']} — custo calculado", width=54, command=lambda iid=it['id']: self.buy_item(iid))
            b.pack(pady=2)
            self.shop_buttons[it['id']] = b

        # classes & rebirth
        self.class_frame = tk.LabelFrame(self.bot, text='Classe & Rebirth')
        self.class_frame.pack(side='left', padx=6)

        self.class_var = tk.StringVar(value=self.state.player_class)
        for key, cls in CLASSES.items():
            rb = tk.Radiobutton(self.class_frame, text=f"{cls['name']} (desbloqueia lvl {cls['unlock_level']})", variable=self.class_var, value=key, command=self.choose_class)
            rb.pack(anchor='w')

        self.rebirth_btn = tk.Button(self.class_frame, text='REBIRTH (alcançar nível atual máximo)', width=36, command=self.do_rebirth)
        self.rebirth_btn.pack(pady=6)

        # controls
        self.ctrl_frame = tk.LabelFrame(self.bot, text='Controles')
        self.ctrl_frame.pack(side='right', padx=6)
        self.save_btn = tk.Button(self.ctrl_frame, text='Salvar', width=26, command=self.save_game)
        self.save_btn.pack(pady=4)
        self.load_btn = tk.Button(self.ctrl_frame, text='Carregar', width=26, command=self.load_game_from_dialog)
        self.load_btn.pack(pady=4)
        self.lead_btn = tk.Button(self.ctrl_frame, text='Leaderboard', width=26, command=self.show_leaderboard)
        self.lead_btn.pack(pady=4)

        # animations
        self.canvas_items = []

        # timers
        self.root.after(1000, self.auto_tick)
        self.root.after(80, self.animate)

        self.update_ui()

    # -------------------------
    # Core
    # -------------------------
    def on_click(self):
        earned = self.state.per_click_with_bonus()
        self.state.money += earned
        self.state.total_clicks += 1
        self.state.total_earned += earned
        self.state.xp_gain(1)
        # Farmer crit chance
        if self.state.player_class == 'Farmer' and random.random() < 0.12:
            crit = int(earned * 1.6)
            self.state.money += crit
            self.spawn_text(f'CRÍTICO! +R${crit}')
        self.spawn_text(f'+R${earned}')
        self.update_ui()
        if AUTOSAVE:
            self.save_game(autosave=True)

    def buy_click_upgrade(self):
        cost = 200
        if self.state.money >= cost and self.state.level >= 2:
            self.state.money -= cost
            self.state.per_click += 1
            self.update_ui()
        else:
            messagebox.showinfo('Compra', 'Você precisa do nível 2 e R$200.')

    def buy_farmer(self):
        cost = 250
        if self.state.money >= cost and self.state.level >= 5:
            self.state.money -= cost
            self.state.farmers += 1
            self.update_ui()
        else:
            messagebox.showinfo('Compra', 'Você precisa do nível 5 e R$250.')

    def buy_item(self, item_id):
        it = next(filter(lambda x: x['id']==item_id, ITEMS))
        era = self.state.get_era()
        if era['id'] < it['unlock_era']:
            messagebox.showinfo('Bloqueado', f"{it['name']} desbloqueia na era {it['unlock_era']}")
            return
        cost = self.state.buy_item_cost(item_id)
        if self.state.money >= cost:
            self.state.money -= cost
            self.state.items[item_id] += 1
            self.spawn_text(f'Comprou {it["name"]}')
            self.update_ui()
        else:
            messagebox.showinfo('Sem dinheiro', 'Junte mais R$.')

    def choose_class(self):
        chosen = self.class_var.get()
        cls = CLASSES.get(chosen)
        if not cls:
            return
        if self.state.level < cls['unlock_level']:
            messagebox.showinfo('Classe bloqueada', f"{cls['name']} desbloqueia no nível {cls['unlock_level']}")
            self.class_var.set(self.state.player_class)
            return
        self.state.player_class = chosen
        messagebox.showinfo('Classe selecionada', f"Você escolheu: {cls['name']}\n{cls['desc']}")
        self.update_ui()

    # -------------------------
    # Rebirth balanceado + checkpoint
    # -------------------------
    def do_rebirth(self):
        if self.state.level < self.state.max_level:
            messagebox.showinfo('REBIRTH', 'Você só pode dar rebirth ao atingir o nível máximo atual.')
            return
        confirm = messagebox.askyesno('REBIRTH', 'Deseja resetar o progresso e ganhar 1 ponto de Ascensão (cada ponto aumenta ganhos em +30%)?')
        if not confirm:
            return
        # apply rebirth
        self.state.rebirths += 1
        self.state.ascension_points += 1
        self.state.ascension_multiplier *= 1.30  # +30% por rebirth

        # increase level cap by a schedule (balanced)
        if self.state.rebirths == 1:
            self.state.max_level = 1100
        elif self.state.rebirths == 2:
            self.state.max_level = 1250
        elif self.state.rebirths == 3:
            self.state.max_level = 1500
        elif self.state.rebirths >= 5:
            self.state.max_level = 3000
        else:
            self.state.max_level += 150

        # create checkpoint save (preserve ascension and rebirths)
        checkpoint = self.state.to_dict()
        save_json(REBRITH_CHECKPOINT, checkpoint)

        # reset progress
        preserved_class = self.state.player_class if self.state.player_class in CLASSES else 'None'
        asc_mult = self.state.ascension_multiplier
        rb = self.state.rebirths
        ap = self.state.ascension_points

        self.state = GameState()
        self.state.ascension_multiplier = asc_mult
        self.state.rebirths = rb
        self.state.ascension_points = ap
        self.state.player_class = preserved_class
        # give a small starter boost to ease immediate replay
        self.state.money = int(50 * (1 + ap * 0.2))
        self.state.per_click = 1 + ap // 2

        messagebox.showinfo('REBIRTH', f'Rebirth bem-sucedido! Rebirths: {self.state.rebirths}\nAscensão: {self.state.ascension_points}\nBônus permanente: x{self.state.ascension_multiplier:.2f}')
        self.update_ui()
        self.save_game()

    # -------------------------
    # Auto & animations
    # -------------------------
    def auto_tick(self):
        prod = self.state.total_auto_production()
        if prod > 0:
            self.state.money += prod
            self.state.total_earned += prod
            self.spawn_text(f'+R${prod}')
        self.update_ui()
        self.root.after(1000, self.auto_tick)

    def spawn_text(self, txt):
        x = random.randint(20, 580)
        y = random.randint(20, 120)
        cid = self.canvas.create_text(x,y, text=txt, font=('Helvetica',10,'bold'))
        self.canvas_items.append({'id':cid, 'dy':-1.6, 'life':48})

    def animate(self):
        new = []
        for it in self.canvas_items:
            self.canvas.move(it['id'], 0, it['dy'])
            it['life'] -=1
            if it['life']<=0:
                self.canvas.delete(it['id'])
            else:
                new.append(it)
        self.canvas_items = new
        self.root.after(80, self.animate)

    # -------------------------
    # Save / Load / Leaderboard
    # -------------------------
    def save_game(self, autosave=False):
        data = self.state.to_dict()
        data['last_save_ts'] = now_ts()
        save_json(SAVE_FILE, data)
        if not autosave:
            messagebox.showinfo('Salvar', 'Jogo salvo com sucesso.')

    def load_game(self):
        data = load_json(SAVE_FILE, None)
        if data:
            try:
                self.state.from_dict(data)
            except Exception:
                pass

    def load_game_from_dialog(self):
        path = filedialog.askopenfilename(title='Abrir save', filetypes=[('JSON','*.json')])
        if not path:
            return
        data = load_json(path, None)
        if data:
            self.state.from_dict(data)
            messagebox.showinfo('Carregar', 'Save carregado.')
            self.update_ui()

    def show_leaderboard(self):
        lb = load_json(LEADERBOARD_FILE, []) or []
        text = 'Leaderboard (local)\n\n'
        for i, entry in enumerate(sorted(lb, key=lambda x: -x['score'])[:10], start=1):
            text += f"{i}. {entry['name']} — R$ {entry['score']} — Reb: {entry.get('rebirths',0)}\n"
        if messagebox.askyesno('Leaderboard', text + '\n\nEnviar sua pontuação atual?'):
            name = simpledialog.askstring('Nome', 'Digite seu nome (max 16 chars):')
            if name:
                lb.append({'name':name[:16], 'score':self.state.money, 'rebirths':self.state.rebirths})
                save_json(LEADERBOARD_FILE, lb)
                messagebox.showinfo('Enviado','Pontuação salva localmente.')

    # -------------------------
    # UI update
    # -------------------------
    def update_ui(self):
        era = self.state.get_era()
        self.money_var.set(f"Dinheiro: R$ {self.state.money}  (Clique: R$ {self.state.per_click_with_bonus()})")
        info = f"Era: {era['name']}  |  Nível: {self.state.level}/{self.state.max_level}  |  XP: {self.state.xp}/{self.state.xp_needed}\n"
        info += f"Classe: {CLASSES.get(self.state.player_class)['name']}  |  Rebirths: {self.state.rebirths}  |  Asc Mult: x{self.state.ascension_multiplier:.2f}"
        self.info_var.set(info)

        # enable class radio if unlocked
        for child in self.class_frame.winfo_children():
            try:
                if isinstance(child, tk.Radiobutton):
                    val = child.cget('value')
                    unlocked = self.state.level >= CLASSES[val]['unlock_level'] if val in CLASSES else False
                    child.config(state='normal' if unlocked else 'disabled')
            except Exception:
                pass

        # update shop buttons
        for it in ITEMS:
            cost = self.state.buy_item_cost(it['id'])
            owned = self.state.items[it['id']]
            btn = self.shop_buttons[it['id']]
            btn.config(text=f"{it['name']} ({owned}) — Custo: R$ {cost} — Era {it['unlock_era']}")
            if self.state.get_era()['id'] < it['unlock_era']:
                btn.config(state='disabled')
            else:
                btn.config(state='normal')

        # rebirth button
        self.rebirth_btn.config(state='normal' if self.state.level >= self.state.max_level else 'disabled')

# -------------------------
# Run
# -------------------------
if __name__ == '__main__':
    root = tk.Tk()
    app = FarmApp(root)
    root.mainloop()

