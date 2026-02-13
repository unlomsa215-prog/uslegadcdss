import asyncio
import random
import logging
import json
import os
import math
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime, timedelta
import time

# --- Конфигурация ---
BOT_TOKEN = "8501603847:AAG9ceeisRytPI31fSalReGl4AuEUjGhSrs"
ADMIN_PASSWORD = "1847184"
ADMIN_IDS = []

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- Хранилище игр и статистики ---
games = {}
crash_games = {}
twenty_one_games = {}
dice_games = {}
quack_games = {}
hilo_games = {}
cases = {}
tournaments = {}
shop_items = {}
daily_bonus_tracker = {}

STATS_FILE = "player_stats.json"
BANNED_FILE = "banned_users.json"
REFERRAL_FILE = "referrals.json"
CASES_FILE = "cases.json"
SHOP_FILE = "shop.json"
TOURNAMENT_FILE = "tournaments.json"
ACHIEVEMENTS_FILE = "achievements.json"
next_game_id = 1

# --- Загрузка и сохранение данных ---
def load_json(filename, default):
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(filename, data):
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_banned(): return load_json(BANNED_FILE, [])
def save_banned(data): save_json(BANNED_FILE, data)
def load_stats(): return load_json(STATS_FILE, {})
def save_stats(data): save_json(STATS_FILE, data)
def load_referrals(): return load_json(REFERRAL_FILE, {})
def save_referrals(data): save_json(REFERRAL_FILE, data)
def load_cases(): return load_json(CASES_FILE, {})
def save_cases(data): save_json(CASES_FILE, data)
def load_shop(): return load_json(SHOP_FILE, {})
def save_shop(data): save_json(SHOP_FILE, data)
def load_tournaments(): return load_json(TOURNAMENT_FILE, {})
def save_tournaments(data): save_json(TOURNAMENT_FILE, data)
def load_achievements(): return load_json(ACHIEVEMENTS_FILE, {})
def save_achievements(data): save_json(ACHIEVEMENTS_FILE, data)

# --- Баны ---
def is_banned(user_id):
    banned = load_banned()
    return str(user_id) in banned

def ban_user(user_id, admin_id, reason=""):
    banned = load_banned()
    user_id_str = str(user_id)
    
    if user_id_str not in banned:
        banned.append(user_id_str)
        save_banned(banned)
        log_ban(user_id_str, admin_id, reason)
        return True
    return False

def unban_user(user_id):
    banned = load_banned()
    user_id_str = str(user_id)
    
    if user_id_str in banned:
        banned.remove(user_id_str)
        save_banned(banned)
        return True
    return False

def log_ban(user_id, admin_id, reason=""):
    log_entry = {
        'user_id': user_id,
        'admin_id': admin_id,
        'reason': reason,
        'timestamp': datetime.now().isoformat()
    }
    
    log_file = "ban_log.json"
    logs = load_json(log_file, [])
    logs.append(log_entry)
    save_json(log_file, logs)

# --- Статистика игроков ---
def update_player_stats(user_id, username, first_name, balance_change=0, games_played=0, games_won=0, game_type="mines"):
    stats = load_stats()
    user_id = str(user_id)
    
    if user_id not in stats:
        stats[user_id] = {
            'username': username,
            'first_name': first_name,
            'balance': 1000,
            'games_played': 0,
            'games_won': 0,
            'mines_played': 0,
            'mines_won': 0,
            'crash_played': 0,
            'crash_won': 0,
            'twentyone_played': 0,
            'twentyone_won': 0,
            'dice_played': 0,
            'dice_won': 0,
            'quack_played': 0,
            'quack_won': 0,
            'hilo_played': 0,
            'hilo_won': 0,
            'cases_opened': 0,
            'cases_won': 0,
            'referrals': 0,
            'referral_earnings': 0,
            'daily_streak': 0,
            'last_daily': None,
            'achievements': [],
            'tournament_points': 0,
            'highest_multiplier': 0,
            'total_bet': 0,
            'total_win': 0,
            'last_played': datetime.now().isoformat()
        }
    
    stats[user_id]['balance'] += balance_change
    stats[user_id]['games_played'] += games_played
    stats[user_id]['games_won'] += games_won
    
    if balance_change > 0:
        stats[user_id]['total_win'] += balance_change
    elif balance_change < 0:
        stats[user_id]['total_bet'] += abs(balance_change)
    
    if game_type == "mines":
        stats[user_id]['mines_played'] += games_played
        stats[user_id]['mines_won'] += games_won
    elif game_type == "crash":
        stats[user_id]['crash_played'] += games_played
        stats[user_id]['crash_won'] += games_won
    elif game_type == "twentyone":
        stats[user_id]['twentyone_played'] += games_played
        stats[user_id]['twentyone_won'] += games_won
    elif game_type == "dice":
        stats[user_id]['dice_played'] += games_played
        stats[user_id]['dice_won'] += games_won
    elif game_type == "quack":
        stats[user_id]['quack_played'] += games_played
        stats[user_id]['quack_won'] += games_won
    elif game_type == "hilo":
        stats[user_id]['hilo_played'] += games_played
        stats[user_id]['hilo_won'] += games_won
    
    stats[user_id]['last_played'] = datetime.now().isoformat()
    stats[user_id]['username'] = username
    
    if stats[user_id]['balance'] < 0:
        stats[user_id]['balance'] = 0
    
    save_stats(stats)
    
    # Проверяем достижения
    check_achievements(user_id)
    
    return stats[user_id]

def update_crash_stats(user_id, username, first_name, balance_change=0, games_played=0, games_won=0, multiplier=0):
    stats = load_stats()
    user_id = str(user_id)
    
    if user_id not in stats:
        stats[user_id] = {
            'username': username,
            'first_name': first_name,
            'balance': 1000,
            'games_played': 0,
            'games_won': 0,
            'crash_played': 0,
            'crash_won': 0,
            'highest_multiplier': 0,
            'last_played': datetime.now().isoformat()
        }
    
    stats[user_id]['balance'] += balance_change
    stats[user_id]['crash_played'] += games_played
    stats[user_id]['crash_won'] += games_won
    
    if multiplier > stats[user_id]['highest_multiplier']:
        stats[user_id]['highest_multiplier'] = multiplier
    
    stats[user_id]['last_played'] = datetime.now().isoformat()
    
    if stats[user_id]['balance'] < 0:
        stats[user_id]['balance'] = 0
    
    save_stats(stats)
    return stats[user_id]

def get_top_players(limit=10):
    stats = load_stats()
    sorted_players = sorted(
        stats.items(), 
        key=lambda x: x[1]['balance'], 
        reverse=True
    )[:limit]
    return sorted_players

def get_player_info(user_id):
    stats = load_stats()
    user_id_str = str(user_id)
    if user_id_str in stats:
        return stats[user_id_str]
    return None

def set_player_balance(user_id, new_balance):
    stats = load_stats()
    user_id_str = str(user_id)
    if user_id_str in stats:
        stats[user_id_str]['balance'] = new_balance
        save_stats(stats)
        return True
    return False

# --- Достижения ---
def check_achievements(user_id):
    stats = load_stats()
    user_id = str(user_id)
    achievements = stats[user_id].get('achievements', [])
    new_achievements = []
    
    achievement_list = [
        {"id": "first_win", "name": "Первая победа", "desc": "Выиграй первую игру", "check": lambda s: s['games_won'] >= 1},
        {"id": "big_winner", "name": "Крупный победитель", "desc": "Выиграй 100 игр", "check": lambda s: s['games_won'] >= 100},
        {"id": "millionaire", "name": "Миллионер", "desc": "Накопи 1,000,000 worlc", "check": lambda s: s['balance'] >= 1000000},
        {"id": "high_roller", "name": "Хайроллер", "desc": "Сделай ставку 10,000 worlc", "check": lambda s: s.get('total_bet', 0) >= 10000},
        {"id": "crash_master", "name": "Мастер краша", "desc": "Поймай множитель x100", "check": lambda s: s.get('highest_multiplier', 0) >= 100},
        {"id": "referral_god", "name": "Бог рефералов", "desc": "Пригласи 10 друзей", "check": lambda s: s.get('referrals', 0) >= 10},
        {"id": "daily_streak_7", "name": "Недельный стрик", "desc": "Забирай ежедневный бонус 7 дней подряд", "check": lambda s: s.get('daily_streak', 0) >= 7},
        {"id": "case_opener", "name": "Кейс-опенер", "desc": "Открой 50 кейсов", "check": lambda s: s.get('cases_opened', 0) >= 50},
        {"id": "tournament_winner", "name": "Чемпион турнира", "desc": "Победи в турнире", "check": lambda s: False},  # Проверяется отдельно
    ]
    
    for ach in achievement_list:
        if ach["id"] not in achievements and ach["check"](stats[user_id]):
            achievements.append(ach["id"])
            new_achievements.append(ach)
    
    if new_achievements:
        stats[user_id]['achievements'] = achievements
        save_stats(stats)
    
    return new_achievements

# --- Реферальная система ---
def add_referral(referrer_id, user_id):
    referrals = load_referrals()
    referrer_id = str(referrer_id)
    user_id = str(user_id)
    
    if referrer_id not in referrals:
        referrals[referrer_id] = []
    
    if user_id not in referrals[referrer_id]:
        referrals[referrer_id].append(user_id)
        save_referrals(referrals)
        
        # Начисляем бонус рефереру
        stats = load_stats()
        if referrer_id in stats:
            stats[referrer_id]['referrals'] = len(referrals[referrer_id])
            stats[referrer_id]['balance'] += 100  # Бонус за реферала
            stats[referrer_id]['referral_earnings'] += 100
            save_stats(stats)
        
        return True
    return False

def get_referrals(user_id):
    referrals = load_referrals()
    return referrals.get(str(user_id), [])

# --- Ежедневный бонус ---
def claim_daily_bonus(user_id):
    stats = load_stats()
    user_id = str(user_id)
    
    if user_id not in stats:
        return None
    
    now = datetime.now()
    last_daily = stats[user_id].get('last_daily')
    
    if last_daily:
        last_date = datetime.fromisoformat(last_daily)
        if last_date.date() == now.date():
            return None  # Уже сегодня забирал
        
        # Проверяем стрик
        if (now.date() - last_date.date()).days == 1:
            stats[user_id]['daily_streak'] += 1
        else:
            stats[user_id]['daily_streak'] = 1
    else:
        stats[user_id]['daily_streak'] = 1
    
    # Расчет бонуса
    streak = stats[user_id]['daily_streak']
    bonus = 100 * streak
    
    stats[user_id]['balance'] += bonus
    stats[user_id]['last_daily'] = now.isoformat()
    save_stats(stats)
    
    return bonus, streak

# --- Кейсы ---
class Case:
    def __init__(self, case_id, name, price, items):
        self.case_id = case_id
        self.name = name
        self.price = price
        self.items = items  # Список (item_name, min_amount, max_amount, weight)
    
    def open(self):
        total_weight = sum(item[3] for item in self.items)
        r = random.uniform(0, total_weight)
        
        current = 0
        for item_name, min_amount, max_amount, weight in self.items:
            current += weight
            if r <= current:
                amount = random.randint(min_amount, max_amount)
                return item_name, amount
        
        return self.items[0][0], self.items[0][1]  # fallback

def init_cases():
    cases = {}
    cases["common"] = Case(
        "common", "📦 Обычный кейс", 100,
        [
            ("worlc", 10, 50, 70),
            ("worlc", 51, 100, 20),
            ("worlc", 101, 200, 8),
            ("worlc", 201, 500, 2),
        ]
    )
    cases["rare"] = Case(
        "rare", "🔷 Редкий кейс", 500,
        [
            ("worlc", 100, 300, 60),
            ("worlc", 301, 600, 25),
            ("worlc", 601, 1000, 10),
            ("worlc", 1001, 2000, 4),
            ("worlc", 2001, 5000, 1),
        ]
    )
    cases["legendary"] = Case(
        "legendary", "💎 Легендарный кейс", 2000,
        [
            ("worlc", 500, 1000, 50),
            ("worlc", 1001, 3000, 30),
            ("worlc", 3001, 6000, 15),
            ("worlc", 6001, 10000, 4),
            ("worlc", 10001, 50000, 1),
        ]
    )
    return cases

cases = init_cases()

# --- Магазин ---
def init_shop():
    shop = {}
    shop["daily_double"] = {
        "name": "🎰 Daily Double",
        "description": "Удвой свой ежедневный бонус навсегда",
        "price": 5000,
        "type": "upgrade",
        "effect": "daily_double"
    }
    shop["lucky_charm"] = {
        "name": "🍀 Счастливый талисман",
        "description": "+5% к шансу выигрыша в кейсах",
        "price": 10000,
        "type": "upgrade",
        "effect": "case_bonus"
    }
    shop["extra_life"] = {
        "name": "❤️ Дополнительная жизнь",
        "description": "Один раз избежишь проигрыша в Mines",
        "price": 2000,
        "type": "consumable",
        "effect": "mines_extra_life"
    }
    shop["rainbow"] = {
        "name": "🌈 Рейнбоу-кейс",
        "description": "Случайный выигрыш от 100 до 10000",
        "price": 1000,
        "type": "case",
        "effect": "rainbow"
    }
    return shop

shop_items = init_shop()

# --- Турниры ---
class Tournament:
    def __init__(self, tour_id, name, prize_pool, start_time, end_time, min_bet=0):
        self.tour_id = tour_id
        self.name = name
        self.prize_pool = prize_pool
        self.start_time = start_time
        self.end_time = end_time
        self.min_bet = min_bet
        self.leaderboard = {}
        self.active = True
    
    def add_score(self, user_id, points):
        if not self.active or datetime.now() < self.start_time or datetime.now() > self.end_time:
            return False
        if points < self.min_bet:
            return False
        
        user_id = str(user_id)
        if user_id in self.leaderboard:
            self.leaderboard[user_id] += points
        else:
            self.leaderboard[user_id] = points
        
        return True
    
    def get_leaderboard(self, limit=10):
        sorted_players = sorted(
            self.leaderboard.items(),
            key=lambda x: x[1],
            reverse=True
        )[:limit]
        return sorted_players
    
    def end_tournament(self):
        self.active = False
        winners = self.get_leaderboard(3)
        
        prizes = {
            1: int(self.prize_pool * 0.5),
            2: int(self.prize_pool * 0.3),
            3: int(self.prize_pool * 0.2)
        }
        
        stats = load_stats()
        for i, (user_id, points) in enumerate(winners, 1):
            if i <= 3 and user_id in stats:
                stats[user_id]['balance'] += prizes[i]
                stats[user_id]['tournament_points'] = stats[user_id].get('tournament_points', 0) + points
                save_stats(stats)
        
        return winners, prizes

# --- Логика сапера (Mines) ---
def create_mines(rows=5, cols=5, mines_count=5):
    board = [[0 for _ in range(cols)] for _ in range(rows)]
    positions = [(r, c) for r in range(rows) for c in range(cols)]
    mine_positions = random.sample(positions, mines_count)
    
    for r, c in mine_positions:
        board[r][c] = -1
    
    for r, c in mine_positions:
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] != -1:
                    board[nr][nc] += 1
    return board

def generate_keyboard(board, opened, game_id):
    kb_builder = InlineKeyboardBuilder()
    rows = len(board)
    cols = len(board[0])
    
    for i in range(rows):
        row_buttons = []
        for j in range(cols):
            cell_id = f"{game_id}:{i}:{j}"
            if opened[i][j]:
                value = board[i][j]
                if value == -1:
                    text = "💣"
                elif value == 0:
                    text = "⬜"
                else:
                    text = str(value)
                row_buttons.append(InlineKeyboardButton(text=text, callback_data="opened"))
            else:
                row_buttons.append(InlineKeyboardButton(text="⬛", callback_data=cell_id))
        kb_builder.row(*row_buttons)
    return kb_builder.as_markup()

# --- Логика Crash Game ---
def generate_crash_multiplier():
    r = random.random()
    if r < 0.7:
        return round(random.uniform(1.01, 2.0), 2)
    elif r < 0.9:
        return round(random.uniform(2.01, 5.0), 2)
    elif r < 0.97:
        return round(random.uniform(5.01, 20.0), 2)
    elif r < 0.995:
        return round(random.uniform(20.01, 100.0), 2)
    else:
        return round(random.uniform(100.01, 10000.0), 2)

def get_rocket_animation(multiplier, current_multiplier):
    if multiplier == 0:
        return "🚀·····"
    
    progress = min(current_multiplier / multiplier, 1.0)
    
    if progress < 0.2:
        return "🚀·····"
    elif progress < 0.4:
        return "·🚀····"
    elif progress < 0.6:
        return "··🚀···"
    elif progress < 0.8:
        return "···🚀··"
    elif progress < 1.0:
        return "····🚀·"
    else:
        return "·····💥"

async def crash_game_loop(game_id):
    game = crash_games.get(game_id)
    if not game:
        return
    
    multiplier = game['crash_point']
    start_time = time.time()
    game_duration = 15
    
    while game['active'] and time.time() - start_time < game_duration:
        elapsed = time.time() - start_time
        progress = elapsed / game_duration
        current_multiplier = round(1.0 + (multiplier - 1.0) * progress, 2)
        
        game['current_multiplier'] = current_multiplier
        rocket = get_rocket_animation(multiplier, current_multiplier)
        
        if current_multiplier >= multiplier:
            game['active'] = False
            game['crashed'] = True
            
            for user_id in list(game['bets'].keys()):
                if not game['bets'][user_id]['cashed_out']:
                    update_crash_stats(
                        int(user_id),
                        game['bets'][user_id]['username'],
                        game['bets'][user_id]['first_name'],
                        balance_change=-game['bets'][user_id]['bet_amount'],
                        games_played=1,
                        games_won=0,
                        multiplier=multiplier
                    )
            
            await game['message'].edit_text(
                f"💥 *КРАШ!*\n\n"
                f"Ракета взорвалась на x{multiplier:.2f}!\n\n"
                f"{rocket}\n\n"
                f"💸 Все кто не успел забрать - проиграли!\n\n"
                f"Начните новую игру: /crash [сумма]",
                parse_mode="Markdown"
            )
            break
        else:
            players_text = ""
            for user_id, bet_info in game['bets'].items():
                status = "✅" if bet_info['cashed_out'] else "⏳"
                if bet_info['cashed_out']:
                    win_amount = int(bet_info['bet_amount'] * bet_info['cashed_multiplier'])
                    players_text += f"{status} {bet_info['first_name']}: {bet_info['bet_amount']} worlc → {win_amount} worlc (x{bet_info['cashed_multiplier']:.2f})\n"
                else:
                    players_text += f"{status} {bet_info['first_name']}: {bet_info['bet_amount']} worlc\n"
            
            # Участие в турнирах
            for user_id in game['bets'].keys():
                for tour_id, tour in tournaments.items():
                    if tour.active:
                        tour.add_score(int(user_id), bet_info['bet_amount'])
            
            await game['message'].edit_text(
                f"🚀 *CRASH GAME*\n\n"
                f"Текущий множитель: *x{current_multiplier:.2f}*\n"
                f"Ракета: {rocket}\n\n"
                f"📊 *Ставки:*\n{players_text}\n"
                f"Нажми /cashout чтобы забрать выигрыш!",
                parse_mode="Markdown"
            )
        
        await asyncio.sleep(0.5)
    
    if game and game['active']:
        game['active'] = False
        game['crashed'] = True
        
        for user_id in list(game['bets'].keys()):
            if not game['bets'][user_id]['cashed_out']:
                update_crash_stats(
                    int(user_id),
                    game['bets'][user_id]['username'],
                    game['bets'][user_id]['first_name'],
                    balance_change=-game['bets'][user_id]['bet_amount'],
                    games_played=1,
                    games_won=0,
                    multiplier=multiplier
                )
        
        await game['message'].edit_text(
            f"💥 *КРАШ! Время вышло!*\n\n"
            f"Ракета взорвалась на x{multiplier:.2f}!",
            parse_mode="Markdown"
        )

# --- Логика игры 21 (Очко) ---
class TwentyOneGame:
    def __init__(self, user_id, bet_amount):
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.player_cards = []
        self.dealer_cards = []
        self.player_score = 0
        self.dealer_score = 0
        self.active = True
        self.player_turn = True
        self.result = None
        
        self.deck = [2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11] * 4
        random.shuffle(self.deck)
        
        self.player_cards.append(self.deck.pop())
        self.dealer_cards.append(self.deck.pop())
        self.player_cards.append(self.deck.pop())
        self.dealer_cards.append(self.deck.pop())
        
        self.update_scores()
    
    def update_scores(self):
        self.player_score = self.calculate_score(self.player_cards)
        self.dealer_score = self.calculate_score(self.dealer_cards)
    
    def calculate_score(self, cards):
        score = sum(cards)
        while score > 21 and 11 in cards:
            cards[cards.index(11)] = 1
            score = sum(cards)
        return score
    
    def player_hit(self):
        if not self.player_turn or not self.active:
            return False
        self.player_cards.append(self.deck.pop())
        self.update_scores()
        
        if self.player_score > 21:
            self.player_turn = False
            self.active = False
            self.result = "lose"
        return True
    
    def player_stand(self):
        if not self.player_turn or not self.active:
            return False
        self.player_turn = False
        self.dealer_play()
        return True
    
    def dealer_play(self):
        while self.dealer_score < 17:
            self.dealer_cards.append(self.deck.pop())
            self.update_scores()
        
        self.active = False
        if self.dealer_score > 21:
            self.result = "win"
        elif self.player_score > self.dealer_score:
            self.result = "win"
        elif self.player_score < self.dealer_score:
            self.result = "lose"
        else:
            self.result = "push"
    
    def get_result(self):
        if self.result == "win":
            return "win", self.bet_amount * 2
        elif self.result == "lose":
            return "lose", 0
        else:
            return "push", self.bet_amount
    
    def get_cards_text(self):
        player_cards_text = " + ".join([str(c) for c in self.player_cards])
        dealer_cards_text = " + ".join([str(c) for c in self.dealer_cards]) if not self.player_turn else f"{self.dealer_cards[0]} + ?"
        return player_cards_text, dealer_cards_text

def twentyone_keyboard(game_id):
    kb_builder = InlineKeyboardBuilder()
    kb_builder.row(
        InlineKeyboardButton(text="🎯 Ещё", callback_data=f"21_hit:{game_id}"),
        InlineKeyboardButton(text="⏹️ Хватит", callback_data=f"21_stand:{game_id}")
    )
    return kb_builder.as_markup()

# --- Логика игры Кости ---
class DiceGame:
    def __init__(self, user_id, bet_amount):
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.player_roll = 0
        self.bot_roll = 0
        self.result = None
        self.active = True
    
    def roll(self):
        self.player_roll = random.randint(1, 6)
        self.bot_roll = random.randint(1, 6)
        
        if self.player_roll > self.bot_roll:
            self.result = "win"
        elif self.player_roll < self.bot_roll:
            self.result = "lose"
        else:
            self.result = "push"
        
        self.active = False
        return self.player_roll, self.bot_roll
    
    def get_result(self):
        if self.result == "win":
            return "win", self.bet_amount * 2
        elif self.result == "lose":
            return "lose", 0
        else:
            return "push", self.bet_amount

# --- Логика игры Квак ---
class QuackGame:
    def __init__(self, user_id, bet_amount):
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.position = 0
        self.target = random.randint(0, 9)
        self.multiplier = 1.0
        self.active = True
        self.steps = 0
    
    def quack(self):
        if not self.active:
            return False
        
        self.steps += 1
        self.position = random.randint(0, 9)
        self.multiplier = round(1.0 + (self.steps * 0.2), 2)
        
        if self.position == self.target:
            self.active = False
            return "win", self.multiplier
        elif self.steps >= 10:
            self.active = False
            return "lose", self.multiplier
        
        return "continue", self.multiplier

def quack_keyboard(game_id):
    kb_builder = InlineKeyboardBuilder()
    kb_builder.row(
        InlineKeyboardButton(text="🦆 КВАК!", callback_data=f"quack_do:{game_id}"),
        InlineKeyboardButton(text="💰 Забрать", callback_data=f"quack_take:{game_id}")
    )
    return kb_builder.as_markup()

def get_quack_animation(position, target):
    line = ["⬜"] * 10
    if position < len(line):
        line[position] = "🦆"
    if target < len(line) and target != position:
        line[target] = "🎯"
    
    return "".join(line)

# --- Логика игры Хило ---
class HiLoGame:
    def __init__(self, user_id, bet_amount):
        self.user_id = user_id
        self.bet_amount = bet_amount
        self.current_card = random.randint(1, 13)
        self.next_card = None
        self.multiplier = 1.0
        self.active = True
        self.rounds = 0
        self.max_rounds = 8
        self.result = None
        
        self.card_names = {
            1: "Туз",
            2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8", 9: "9", 10: "10",
            11: "Валет",
            12: "Дама",
            13: "Король"
        }
    
    def get_card_name(self, card_value):
        return self.card_names.get(card_value, str(card_value))
    
    def guess(self, choice):
        if not self.active:
            return False
        
        self.next_card = random.randint(1, 13)
        self.rounds += 1
        
        if choice == "higher":
            if self.next_card > self.current_card:
                self.multiplier = round(1.0 + (self.rounds * 0.5), 2)
                self.current_card = self.next_card
                if self.rounds >= self.max_rounds:
                    self.active = False
                    self.result = "win"
                return "win", self.multiplier
            elif self.next_card < self.current_card:
                self.active = False
                self.result = "lose"
                return "lose", self.multiplier
            else:
                self.multiplier = round(1.0 + (self.rounds * 0.5), 2)
                self.active = False
                self.result = "lose"
                return "lose", self.multiplier
        else:
            if self.next_card < self.current_card:
                self.multiplier = round(1.0 + (self.rounds * 0.5), 2)
                self.current_card = self.next_card
                if self.rounds >= self.max_rounds:
                    self.active = False
                    self.result = "win"
                return "win", self.multiplier
            elif self.next_card > self.current_card:
                self.active = False
                self.result = "lose"
                return "lose", self.multiplier
            else:
                self.multiplier = round(1.0 + (self.rounds * 0.5), 2)
                self.active = False
                self.result = "lose"
                return "lose", self.multiplier
    
    def get_result(self):
        if self.result == "win":
            return "win", int(self.bet_amount * self.multiplier)
        else:
            return "lose", 0

def hilo_keyboard(game_id):
    kb_builder = InlineKeyboardBuilder()
    kb_builder.row(
        InlineKeyboardButton(text="⬆️ Выше", callback_data=f"hilo_higher:{game_id}"),
        InlineKeyboardButton(text="⬇️ Ниже", callback_data=f"hilo_lower:{game_id}")
    )
    kb_builder.row(
        InlineKeyboardButton(text="💰 Забрать", callback_data=f"hilo_take:{game_id}")
    )
    return kb_builder.as_markup()

# --- Админ-панель ---
def admin_keyboard():
    kb_builder = InlineKeyboardBuilder()
    kb_builder.row(
        InlineKeyboardButton(text="💰 Выдать worlc", callback_data="admin_give_money"),
        InlineKeyboardButton(text="🔨 Забанить", callback_data="admin_ban")
    )
    kb_builder.row(
        InlineKeyboardButton(text="✅ Разбанить", callback_data="admin_unban"),
        InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")
    )
    kb_builder.row(
        InlineKeyboardButton(text="👥 Список игроков", callback_data="admin_players"),
        InlineKeyboardButton(text="📝 Логи банов", callback_data="admin_ban_logs")
    )
    kb_builder.row(
        InlineKeyboardButton(text="🎮 Создать турнир", callback_data="admin_create_tournament"),
        InlineKeyboardButton(text="🏪 Управление магазином", callback_data="admin_shop")
    )
    kb_builder.row(
        InlineKeyboardButton(text="🔙 Выйти", callback_data="admin_exit")
    )
    return kb_builder.as_markup()

@dp.message(Command("adminpanel"))
async def cmd_adminpanel(message: types.Message):
    args = message.text.split()
    
    if len(args) != 2:
        await message.answer("❌ Использование: /adminpanel [пароль]")
        return
    
    password = args[1]
    
    if password != ADMIN_PASSWORD:
        await message.answer("❌ Неверный пароль!")
        return
    
    user_id = str(message.from_user.id)
    if user_id not in ADMIN_IDS:
        ADMIN_IDS.append(user_id)
    
    await message.answer(
        "👑 *АДМИН-ПАНЕЛЬ*\n\n"
        "Добро пожаловать в админ-панель! Выберите действие:",
        parse_mode="Markdown",
        reply_markup=admin_keyboard()
    )

@dp.callback_query(lambda c: c.data.startswith("admin_"))
async def admin_callback(callback: types.CallbackQuery):
    user_id = str(callback.from_user.id)
    
    if user_id not in ADMIN_IDS:
        await callback.answer("❌ У вас нет доступа к админ-панели!")
        return
    
    action = callback.data
    
    if action == "admin_give_money":
        await callback.message.edit_text(
            "💰 *Выдача worlc*\n\n"
            "Введите ID пользователя и сумму через пробел:\n"
            "Пример: `1847184 5000`\n\n"
            "Чтобы узнать ID пользователя, используйте /admin_players",
            parse_mode="Markdown"
        )
        await callback.message.answer("Отправьте: [user_id] [сумма]")
        
    elif action == "admin_ban":
        await callback.message.edit_text(
            "🔨 *Бан пользователя*\n\n"
            "Введите ID пользователя и причину через пробел:\n"
            "Пример: `1847184 Мошенничество`\n\n"
            "Чтобы узнать ID пользователя, используйте /admin_players",
            parse_mode="Markdown"
        )
        await callback.message.answer("Отправьте: [user_id] [причина]")
        
    elif action == "admin_unban":
        await callback.message.edit_text(
            "✅ *Разбан пользователя*\n\n"
            "Введите ID пользователя для разбана:\n"
            "Пример: `1847184`",
            parse_mode="Markdown"
        )
        await callback.message.answer("Отправьте ID пользователя:")
        
    elif action == "admin_stats":
        stats = load_stats()
        banned = load_banned()
        
        total_players = len(stats)
        total_balance = sum(p['balance'] for p in stats.values())
        total_games = sum(p.get('games_played', 0) for p in stats.values())
        
        await callback.message.edit_text(
            f"📊 *Общая статистика*\n\n"
            f"👥 Всего игроков: {total_players}\n"
            f"💰 Общий баланс: {total_balance} worlc\n"
            f"🎮 Всего игр: {total_games}\n"
            f"🔨 Забанено: {len(banned)}\n\n"
            f"Средний баланс: {total_balance // max(total_players, 1)} worlc",
            parse_mode="Markdown",
            reply_markup=admin_keyboard()
        )
        
    elif action == "admin_players":
        stats = load_stats()
        players_text = "👥 *Список игроков*\n\n"
        
        sorted_players = sorted(stats.items(), key=lambda x: x[1]['balance'], reverse=True)[:20]
        
        for user_id, user_stats in sorted_players:
            name = user_stats.get('first_name', 'Unknown')
            balance = user_stats['balance']
            players_text += f"• {name} (ID: `{user_id}`): {balance} worlc\n"
        
        if not sorted_players:
            players_text += "Игроков пока нет"
        
        await callback.message.edit_text(
            players_text,
            parse_mode="Markdown",
            reply_markup=admin_keyboard()
        )
        
    elif action == "admin_ban_logs":
        log_file = "ban_log.json"
        logs = load_json(log_file, [])
        
        logs_text = "📝 *Последние баны*\n\n"
        for log in logs[-10:]:
            logs_text += f"• Пользователь: {log['user_id']}\n"
            logs_text += f"  Админ: {log['admin_id']}\n"
            logs_text += f"  Причина: {log['reason']}\n"
            logs_text += f"  Время: {log['timestamp'][:19]}\n\n"
        
        if not logs:
            logs_text += "Логов банов пока нет"
        
        await callback.message.edit_text(
            logs_text,
            parse_mode="Markdown",
            reply_markup=admin_keyboard()
        )
        
    elif action == "admin_create_tournament":
        await callback.message.edit_text(
            "🎮 *Создание турнира*\n\n"
            "Введите данные в формате:\n"
            "`название | призовой_фонд | длительность_часов | мин_ставка`\n\n"
            "Пример: `Мега-турнир | 100000 | 24 | 100`",
            parse_mode="Markdown"
        )
        await callback.message.answer("Отправьте данные турнира:")
        
    elif action == "admin_shop":
        shop_text = "🏪 *Управление магазином*\n\n"
        for item_id, item in shop_items.items():
            shop_text += f"`{item_id}`: {item['name']} - {item['price']} worlc\n"
        
        await callback.message.edit_text(
            shop_text + "\n\n"
            "Команды:\n"
            "`/addshop id | название | цена | описание`\n"
            "`/removeshop id`",
            parse_mode="Markdown",
            reply_markup=admin_keyboard()
        )
        
    elif action == "admin_exit":
        if user_id in ADMIN_IDS:
            ADMIN_IDS.remove(user_id)
        
        await callback.message.edit_text(
            "🔙 Вы вышли из админ-панели",
            parse_mode="Markdown"
        )
    
    await callback.answer()

@dp.message()
async def handle_admin_input(message: types.Message):
    user_id = str(message.from_user.id)
    
    if user_id not in ADMIN_IDS:
        return
    
    text = message.text.strip()
    
    if ' ' in text and text.split()[0].isdigit() and text.split()[1].isdigit():
        args = text.split()
        target_id = args[0]
        amount = int(args[1])
        
        if amount <= 0:
            await message.answer("❌ Сумма должна быть положительной!")
            return
        
        stats = load_stats()
        if target_id in stats:
            old_balance = stats[target_id]['balance']
            stats[target_id]['balance'] += amount
            save_stats(stats)
            
            await message.answer(
                f"✅ Выдано {amount} worlc пользователю {stats[target_id]['first_name']}\n"
                f"Баланс был: {old_balance} worlc\n"
                f"Баланс стал: {stats[target_id]['balance']} worlc"
            )
            
            await message.answer(
                "👑 *АДМИН-ПАНЕЛЬ*",
                parse_mode="Markdown",
                reply_markup=admin_keyboard()
            )
        else:
            await message.answer("❌ Пользователь с таким ID не найден!")
    
    elif ' ' in text and text.split()[0].isdigit():
        args = text.split()
        target_id = args[0]
        reason = ' '.join(args[1:]) if len(args) > 1 else "Без причины"
        
        if ban_user(target_id, user_id, reason):
            await message.answer(f"✅ Пользователь {target_id} забанен!\nПричина: {reason}")
            
            await message.answer(
                "👑 *АДМИН-ПАНЕЛЬ*",
                parse_mode="Markdown",
                reply_markup=admin_keyboard()
            )
        else:
            await message.answer(f"❌ Пользователь {target_id} уже в бане!")
    
    elif text.isdigit():
        target_id = text
        
        if unban_user(target_id):
            await message.answer(f"✅ Пользователь {target_id} разбанен!")
            
            await message.answer(
                "👑 *АДМИН-ПАНЕЛЬ*",
                parse_mode="Markdown",
                reply_markup=admin_keyboard()
            )
        else:
            await message.answer(f"❌ Пользователь {target_id} не найден в бане!")
    
    elif '|' in text:
        # Создание турнира
        parts = [p.strip() for p in text.split('|')]
        if len(parts) >= 4:
            name = parts[0]
            try:
                prize = int(parts[1])
                hours = int(parts[2])
                min_bet = int(parts[3])
                
                tour_id = f"tour_{int(time.time())}"
                start_time = datetime.now()
                end_time = start_time + timedelta(hours=hours)
                
                tournaments[tour_id] = Tournament(
                    tour_id, name, prize, start_time, end_time, min_bet
                )
                
                await message.answer(
                    f"✅ Турнир '{name}' создан!\n"
                    f"💰 Призовой фонд: {prize} worlc\n"
                    f"⏱️ Длительность: {hours} часов"
                )
            except:
                await message.answer("❌ Ошибка в формате данных!")

# --- Основные команды ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    user = message.from_user
    args = message.text.split()
    
    # Реферальная система
    if len(args) > 1 and args[1].isdigit():
        referrer_id = args[1]
        if str(referrer_id) != str(user.id):
            add_referral(referrer_id, user.id)
    
    update_player_stats(
        user.id, 
        user.username or "NoUsername", 
        user.first_name,
        balance_change=0
    )
    
    await message.answer(
        "🦆 *Добро пожаловать в Worlc Casino!*\n\n"
        "💰 *Система богатства:*\n"
        "• Каждый игрок начинает с 1000 worlc\n"
        "• Приглашай друзей и получай бонусы\n"
        "• Ежедневные бонусы за стрик\n\n"
        "🎮 *ИГРЫ:*\n\n"
        "💣 *MINES (Сапер):*\n"
        "• /newgame - Начать игру (5×5, 5 мин)\n"
        "• Победа: +100 worlc, Поражение: -50 worlc\n\n"
        "🚀 *CRASH (Ракета):*\n"
        "• /crash [сумма] - Сделать ставку\n"
        "• /cashout - Забрать выигрыш\n"
        "• Множитель растет до 10000x!\n\n"
        "🃏 *21 (Очко):*\n"
        "• /21 [сумма] - Игра против дилера\n\n"
        "🎲 *КОСТИ:*\n"
        "• /dice [сумма] - Кто выбросит больше?\n\n"
        "🦆 *КВАК:*\n"
        "• /quack [сумма] - Найди утку!\n\n"
        "⬆️ *ХИЛО:*\n"
        "• /hilo [сумма] - Угадай выше или ниже\n\n"
        "📦 *ДОПОЛНИТЕЛЬНО:*\n"
        "• /daily - Ежедневный бонус\n"
        "• /case [название] - Открыть кейс\n"
        "• /shop - Магазин\n"
        "• /tournaments - Турниры\n"
        "• /profile - Мой профиль\n"
        "• /referrals - Мои рефералы\n"
        "• /top - Топ богачей\n"
        "• /balance - Мой баланс\n"
        "• /help - Помощь",
        parse_mode="Markdown"
    )

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    await message.answer(
        "📖 *Помощь по играм*\n\n"
        "💣 *MINES (Сапер):*\n"
        "• Открывай клетки, нажимая на ⬛\n"
        "• Цифры показывают количество мин вокруг\n"
        "• 💣 - мина, -50 worlc\n"
        "• Открой все безопасные клетки: +100 worlc\n\n"
        "🚀 *CRASH (Ракета):*\n"
        "• /crash 100 - начать игру со ставкой 100 worlc\n"
        "• /cashout - забрать выигрыш до взрыва\n"
        "• Множитель растет от 1x до 10000x\n\n"
        "🃏 *21 (Очко):*\n"
        "• /21 100 - игра против дилера\n"
        "• Ты получаешь 2 карты, дилер 2\n"
        "• 'Ещё' - взять карту\n"
        "• 'Хватит' - остановиться\n"
        "• Туз = 1 или 11, картинки = 10\n"
        "• Победа: x2, Ничья: возврат ставки\n\n"
        "🎲 *КОСТИ:*\n"
        "• /dice 100 - бросить кости\n"
        "• Ты vs Бот. У кого больше - тот победил\n"
        "• Победа: x2, Ничья: возврат ставки\n\n"
        "🦆 *КВАК:*\n"
        "• /quack 100 - искать утку\n"
        "• Нажимай 'КВАК' чтобы двигать утку\n"
        "• Утка останавливается на цели - ты проиграл\n"
        "• Чем дольше ищешь, тем выше множитель\n"
        "• 'Забрать' - забрать текущий множитель\n\n"
        "⬆️ *ХИЛО:*\n"
        "• /hilo 100 - угадай следующую карту\n"
        "• Выше/Ниже/Забрать\n"
        "• Множитель растет с каждым раундом\n\n"
        "📦 *КЕЙСЫ:*\n"
        "• /cases - список доступных кейсов\n"
        "• /case common - открыть обычный кейс\n"
        "• /case rare - открыть редкий кейс\n"
        "• /case legendary - открыть легендарный\n\n"
        "💰 *ЭКОНОМИКА:*\n"
        "• Начальный баланс: 1000 worlc\n"
        "• Ежедневный бонус: 100 × стрик\n"
        "• Реферальный бонус: +100 за друга\n"
        "• Турниры: крупные призы\n\n"
        "/profile - Мой профиль и достижения",
        parse_mode="Markdown"
    )

@dp.message(Command("balance"))
async def cmd_balance(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    user = message.from_user
    stats = load_stats()
    user_id = str(user.id)
    
    if user_id in stats:
        balance = stats[user_id]['balance']
        games_played = stats[user_id].get('games_played', 0)
        games_won = stats[user_id].get('games_won', 0)
        win_rate = (games_won / games_played * 100) if games_played > 0 else 0
        
        await message.answer(
            f"💰 *Ваш баланс:* {balance} worlc\n\n"
            f"📊 *Общая статистика:*\n"
            f"• Игр сыграно: {games_played}\n"
            f"• Побед: {games_won}\n"
            f"• WR: {win_rate:.1f}%",
            parse_mode="Markdown"
        )
    else:
        update_player_stats(user.id, user.username or "NoUsername", user.first_name)
        await message.answer("💰 Ваш баланс: 1000 worlc")

@dp.message(Command("profile"))
async def cmd_profile(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    user = message.from_user
    stats = load_stats()
    user_id = str(user.id)
    
    if user_id in stats:
        s = stats[user_id]
        
        profile_text = f"👤 *Профиль {s['first_name']}*\n\n"
        profile_text += f"💰 Баланс: {s['balance']} worlc\n"
        profile_text += f"📊 Всего игр: {s['games_played']}\n"
        profile_text += f"🏆 Побед: {s['games_won']}\n"
        profile_text += f"📈 Винрейт: {(s['games_won']/max(s['games_played'],1)*100):.1f}%\n"
        profile_text += f"🔥 Дневной стрик: {s.get('daily_streak', 0)}\n"
        profile_text += f"👥 Рефералов: {s.get('referrals', 0)}\n"
        profile_text += f"💸 Заработано с рефералов: {s.get('referral_earnings', 0)} worlc\n"
        profile_text += f"🚀 Макс. множитель: x{s.get('highest_multiplier', 0):.2f}\n\n"
        
        # Достижения
        achievements = s.get('achievements', [])
        if achievements:
            profile_text += "🏅 *Достижения:*\n"
            achievement_names = {
                "first_win": "🥇 Первая победа",
                "big_winner": "🏆 Крупный победитель",
                "millionaire": "💎 Миллионер",
                "high_roller": "🎲 Хайроллер",
                "crash_master": "🚀 Мастер краша",
                "referral_god": "👑 Бог рефералов",
                "daily_streak_7": "🔥 Недельный стрик",
                "case_opener": "📦 Кейс-опенер",
            }
            for ach in achievements[:5]:  # Показываем первые 5
                profile_text += f"  {achievement_names.get(ach, ach)}\n"
        
        await message.answer(profile_text, parse_mode="Markdown")
    else:
        await message.answer("Сначала напишите /start")

@dp.message(Command("top"))
async def cmd_top(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    top_players = get_top_players(10)
    
    if not top_players:
        await message.answer("📊 Топ игроков пока пуст! Стань первым!")
        return
    
    medal_emojis = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    
    top_text = "🏆 *ТОП БОГАТЕЙШИХ ИГРОКОВ* 🏆\n\n"
    
    for idx, (user_id, user_stats) in enumerate(top_players, 1):
        medal = medal_emojis[idx - 1] if idx <= 10 else f"{idx}."
        
        name = user_stats.get('first_name', 'Игрок')
        username = user_stats.get('username', '')
        if username and username != "NoUsername":
            display_name = f"@{username}"
        else:
            display_name = name
        
        balance = user_stats['balance']
        games_won = user_stats.get('games_won', 0)
        
        vip_icon = "👑 " if idx <= 3 else ""
        
        top_text += f"{medal} {vip_icon}{display_name}\n"
        top_text += f"   💰 {balance} worlc | 🏆 Побед: {games_won}\n\n"
    
    user = message.from_user
    stats = load_stats()
    user_id = str(user.id)
    
    if user_id in stats:
        user_balance = stats[user_id]['balance']
        user_rank = 1
        for i, (uid, _) in enumerate(top_players, 1):
            if uid == user_id:
                user_rank = i
                break
        else:
            all_players = sorted(
                stats.items(), 
                key=lambda x: x[1]['balance'], 
                reverse=True
            )
            for i, (uid, _) in enumerate(all_players, 1):
                if uid == user_id:
                    user_rank = i
                    break
        
        top_text += f"────────────────\n"
        top_text += f"📍 *Ваша позиция:* {user_rank} место\n"
        top_text += f"💰 *Ваш баланс:* {user_balance} worlc"
    
    await message.answer(top_text, parse_mode="Markdown")

@dp.message(Command("daily"))
async def cmd_daily(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    result = claim_daily_bonus(message.from_user.id)
    
    if result:
        bonus, streak = result
        await message.answer(
            f"✅ *Ежедневный бонус получен!*\n\n"
            f"💰 +{bonus} worlc\n"
            f"🔥 Стрик: {streak} дней\n\n"
            f"Возвращайся завтра!",
            parse_mode="Markdown"
        )
    else:
        await message.answer(
            "❌ Вы уже получили ежедневный бонус сегодня!\n"
            "Возвращайтесь завтра!",
            parse_mode="Markdown"
        )

@dp.message(Command("referrals"))
async def cmd_referrals(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    user_id = str(message.from_user.id)
    referrals = get_referrals(user_id)
    stats = load_stats()
    
    text = f"👥 *Ваши рефералы*\n\n"
    text += f"🔗 Ссылка для приглашения:\n"
    text += f"`https://t.me/{bot.username}?start={user_id}`\n\n"
    text += f"📊 Всего рефералов: {len(referrals)}\n\n"
    
    if referrals:
        text += "📋 *Список:*\n"
        for ref_id in referrals[:10]:
            if ref_id in stats:
                name = stats[ref_id].get('first_name', 'Unknown')
                balance = stats[ref_id].get('balance', 0)
                text += f"• {name}: {balance} worlc\n"
    
    text += f"\n💸 Вы заработали: {stats[user_id].get('referral_earnings', 0)} worlc"
    
    await message.answer(text, parse_mode="Markdown")

@dp.message(Command("cases"))
async def cmd_cases(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    text = "📦 *Доступные кейсы*\n\n"
    
    for case_id, case in cases.items():
        text += f"*{case.name}*\n"
        text += f"💰 Цена: {case.price} worlc\n"
        text += f"🎁 Возможные выигрыши:\n"
        
        # Показываем топ-3 выигрыша
        top_items = sorted(case.items, key=lambda x: x[2], reverse=True)[:3]
        for item_name, min_amt, max_amt, _ in top_items:
            text += f"  • {min_amt}-{max_amt} worlc\n"
        
        text += f"  • /case {case_id}\n\n"
    
    await message.answer(text, parse_mode="Markdown")

@dp.message(Command("case"))
async def cmd_case(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    args = message.text.split()
    if len(args) != 2:
        await message.answer("❌ Использование: /case [название]\nДоступные: common, rare, legendary")
        return
    
    case_id = args[1].lower()
    if case_id not in cases:
        await message.answer("❌ Такого кейса нет! Доступны: common, rare, legendary")
        return
    
    user_id = str(message.from_user.id)
    stats = load_stats()
    
    if user_id not in stats:
        await message.answer("Сначала напишите /start")
        return
    
    case = cases[case_id]
    
    if stats[user_id]['balance'] < case.price:
        await message.answer(f"❌ Недостаточно средств! Нужно {case.price} worlc")
        return
    
    # Открываем кейс
    item_name, amount = case.open()
    
    # Обновляем статистику
    stats[user_id]['balance'] -= case.price
    stats[user_id]['balance'] += amount
    stats[user_id]['cases_opened'] = stats[user_id].get('cases_opened', 0) + 1
    save_stats(stats)
    
    await message.answer(
        f"📦 *Открытие кейса: {case.name}*\n\n"
        f"🎁 Вы получили: *{amount} worlc*!\n\n"
        f"💰 Ваш баланс: {stats[user_id]['balance']} worlc",
        parse_mode="Markdown"
    )
    
    # Проверяем достижения
    check_achievements(user_id)

@dp.message(Command("shop"))
async def cmd_shop(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    text = "🏪 *Магазин*\n\n"
    
    for item_id, item in shop_items.items():
        text += f"*{item['name']}*\n"
        text += f"📝 {item['description']}\n"
        text += f"💰 Цена: {item['price']} worlc\n"
        text += f"🛒 Купить: /buy {item_id}\n\n"
    
    await message.answer(text, parse_mode="Markdown")

@dp.message(Command("buy"))
async def cmd_buy(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    args = message.text.split()
    if len(args) != 2:
        await message.answer("❌ Использование: /buy [id]\nСписок товаров: /shop")
        return
    
    item_id = args[1]
    if item_id not in shop_items:
        await message.answer("❌ Товар не найден!")
        return
    
    user_id = str(message.from_user.id)
    stats = load_stats()
    
    if user_id not in stats:
        await message.answer("Сначала напишите /start")
        return
    
    item = shop_items[item_id]
    
    if stats[user_id]['balance'] < item['price']:
        await message.answer(f"❌ Недостаточно средств! Нужно {item['price']} worlc")
        return
    
    # Покупка
    stats[user_id]['balance'] -= item['price']
    
    if item['type'] == "consumable":
        # Добавляем предмет в инвентарь
        if 'inventory' not in stats[user_id]:
            stats[user_id]['inventory'] = {}
        if item_id in stats[user_id]['inventory']:
            stats[user_id]['inventory'][item_id] += 1
        else:
            stats[user_id]['inventory'][item_id] = 1
        
        save_stats(stats)
        
        await message.answer(
            f"✅ *Покупка совершена!*\n\n"
            f"Вы купили: {item['name']}\n"
            f"💰 Остаток: {stats[user_id]['balance']} worlc",
            parse_mode="Markdown"
        )
    elif item['type'] == "upgrade":
        # Постоянное улучшение
        if 'upgrades' not in stats[user_id]:
            stats[user_id]['upgrades'] = []
        if item_id not in stats[user_id]['upgrades']:
            stats[user_id]['upgrades'].append(item_id)
            save_stats(stats)
            
            await message.answer(
                f"✅ *Улучшение активировано!*\n\n"
                f"Вы купили: {item['name']}\n"
                f"💰 Остаток: {stats[user_id]['balance']} worlc",
                parse_mode="Markdown"
            )
        else:
            await message.answer("❌ У вас уже есть это улучшение!")
    elif item['type'] == "case":
        # Рейнбоу-кейс
        if item_id == "rainbow":
            amount = random.randint(100, 10000)
            stats[user_id]['balance'] += amount
            
            save_stats(stats)
            
            await message.answer(
                f"🌈 *Рейнбоу-кейс*\n\n"
                f"Вы получили: *{amount} worlc*!\n\n"
                f"💰 Новый баланс: {stats[user_id]['balance']} worlc",
                parse_mode="Markdown"
            )

@dp.message(Command("tournaments"))
async def cmd_tournaments(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    if not tournaments:
        await message.answer("🏆 Активных турниров нет. Загляните позже!")
        return
    
    text = "🏆 *Активные турниры*\n\n"
    
    for tour_id, tour in tournaments.items():
        if tour.active:
            remaining = tour.end_time - datetime.now()
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            
            text += f"*{tour.name}*\n"
            text += f"💰 Призовой фонд: {tour.prize_pool} worlc\n"
            text += f"⏱️ Осталось: {hours}ч {minutes}м\n"
            text += f"📊 Топ-3:\n"
            
            leaderboard = tour.get_leaderboard(3)
            for i, (uid, points) in enumerate(leaderboard, 1):
                stats = load_stats()
                name = stats.get(uid, {}).get('first_name', 'Unknown')
                text += f"  {i}. {name}: {points} очков\n"
            
            text += f"🎮 Участвуй в играх с минимальной ставкой {tour.min_bet} worlc!\n\n"
    
    await message.answer(text, parse_mode="Markdown")

# --- Mines обработчики ---
@dp.message(Command("newgame"))
async def cmd_newgame(message: types.Message):
    if is_banned(message.from_user.id):
        await message.answer("❌ Вы забанены в этом боте!")
        return
    
    user_id = message.from_user.id
    game_id = str(user_id)
    
    board = create_mines(5, 5, 5)
    opened = [[False for _ in range(5)] for _ in range(5)]
    
    games[game_id] = {
        'board': board,
        'opened': opened,
        'active': True,
        'user_id': user_id,
        'extra_life_used': False
    }
    
    keyboard = generate_keyboard(board, opened, game_id)
    
    stats = load_stats()
    user_id_str = str(user_id)
    balance = stats.get(user_id_str, {}).get('balance', 1000)
    
    await message.answer(
        f"💣 *MINES GAME*\n💰 Баланс: {balance} worlc\n\n"
        f"Выберите клетку:",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )

@dp.callback_query(lambda c: c.data != "opened" and not c.data.startswith("admin_") and not c.data.startswith("21_") and not c.data.startswith("quack_") and not c.data.startswith("hilo_"))
async def process_cell(callback: types.CallbackQuery):
    if is_banned(callback.from_user.id):
        await callback.answer("❌ Вы забанены в этом боте!")
        return
    
    game_id, row, col = callback.data.split(':')
    row, col = int(row), int(col)
    
    game = games.get(game_id)
    if not game or not game['active']:
        await callback