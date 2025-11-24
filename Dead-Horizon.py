# Dead Horizon - Text Based Zombie Apocalypse Survival Game
import json
import os
import random
from dataclasses import dataclass, field, asdict

# Config & Balancing

Sectors_To_Evac = 20        # reach this many sectors to get to evacuation
Move_Sectors_Range = (1,3)  # number of sectors you move when relocating
Survivor_Size_Range = (2,5)

Initial_Supplies = {'food': 200, 'water': 150, 'medkits': 3, 'antivirals': 3, 'materials': 15, 'ammo': 40}

Consumption_Per_Survivor_Per_Day = {'food': 2, 'water': 2}

Base_Max_Integrity = 10
Rest_Heal = 1
Fortify_Boost = (1,3)
Max_Health = 10

Horde_Base_Chance = 0.18
Infection_Tick_Chance = 0.10
Good_Event_Chance = 0.17
Raider_Chance = 0.12

Save_File = "Dead-Horizon_save.json"

# Data Models

@dataclass
class Survivor:
    name: str
    health: int = Max_Health
    alive: bool = True
    infected: bool = False  # if infected is True, the infection advances daily until it is treated

    def damage(self, amount: int):
        if not self.alive:
            return
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.alive = False
    
    def heal(self, amount: int):
        if not self.alive:
            return
        self.health = min(Max_Health, self.health + amount)

@dataclass
class GameExo:
    day: int = 1
    sector: int = 0
    sectors_to_evac: int = Sectors_To_Evac
    supplies: dict = field(default_factory = lambda: Initial_Supplies.copy())
    base_integrity: int = Base_Max_Integrity
    squad: list = field(default_factory = list)
    morale: int = 5
    game_over: bool = False
    
    def squad_alive(self):
        return [s for s in self.squad if s.alive]
    
    def anyone_alive(self):
        return any(s.alive for s in self.squad)
    
    def evac_reached(self):
        return self.sector >= self.sectors_to_evac
    
    def base_breached(self):
        return self.base_integrity <= 0
    
    # Utilities

    @staticmethod
    def clamp(n, lo, hi):
        return max(lo, min(hi,n))
    
    @staticmethod
    def safe_int(s, default):
        try:
            return int(s)
        except:
            return default
    
    @staticmethod
    def prompt_choice(prompt, choices):
        while True:
            if prompt:
                print(prompt)
            for p, c in choices.items():
                print(f" [{p}] {c}")
            sel = input("> ").strip().lower()
            if sel in choices:
                return sel
            print("Invalid choice.\n")

    # Save/Load Functionality

    @staticmethod
    def save_game(state: "GameExo", filename = Save_File):
        data = asdict(state)
        data["squad"] = [asdict(s) for s in state.squad]
        with open(filename, 'w', encoding = 'utf-8') as f:
            json.dump(data, f, indent = 2)
        print(f"\nGame saved to {filename}.\n")

    @staticmethod
    def load_game(filename = Save_File):
        if not os.path.exists(filename):
            print("\nNo save file found.\n")
            return None
        with open(filename, 'r', encoding = 'utf-8') as f:
            data = json.load(f)
        state = GameExo(
            day = data["day"], 
            sector = data.get("sector", 0), 
            sectors_to_evac = data.get("sectors_to_evac", 
            Sectors_To_Evac), 
            supplies = data["supplies"], 
            base_integrity = data["base_integrity"], 
            squad = [Survivor(**s) for s in data["squad"]], 
            morale = data.get("morale", 5), 
            game_over = data.get("game_over", False)
        )
        print(f"\nLoaded Day {state.day} | Sector {state.sector}/{state.sectors_to_evac}\n")
        return state
    
    # Displays

    @staticmethod
    def show_status(state: "GameExo"):
        print("\n==== STATUS ====")
        print(f"Day: {state.day}")
        print(f"Evac Progress: Sector {state.sector}/{state.sectors_to_evac}")
        print(f"Base Integrity: {state.base_integrity}/{Base_Max_Integrity}")
        print(f"Morale: {state.morale}/10")
        print("Supplies:")
        for s, i in state.supplies.items():
            print(f"  - {s.capitalize()}: {i}")
        print("Squad:")
        for s in state.squad:
            badge = ("INFECTED" if s.infected and s.alive else "OK") if s.alive else "DECEASED"
            print(f"  - {s.name}: HP {s.health}/{Max_Health} [{badge}]")
        print("==================\n")

    # Core Loops

    def consume_rations(state: "GameExo", is_rest = False):
        """Consume daily food & water; apply starvation/dehyrdration damage if short."""
        alive = state.alive_members()
        if not alive:
            return
        
        num = len(alive)
        food_need = num * Consumption_Per_Survivor_Per_Day["food"]
        water_need = num * Consumption_Per_Survivor_Per_Day["water"]

        if state.supplies['food'] >= food_need:
            state.supplies['food'] -= food_need
        else:
            state.supplies['food'] = 0
            print("⚠ Food is short—you are starving.")
            for s in alive:
                s.damage(1)

        if state.supplies['water'] >= water_need:
             state.supplies['water'] -= water_need
        else:
            state.supplies['water'] = 0
            print("⚠ Out of water—you are dehydrated.")
            for s in alive:
                s.damage(1)