import os

from player import Player
from menu import Menu
from settings import *
from bean import Bean
from leaderboard import Leaderboard
from save import (load_data, save_data, reset_save, submit_score,
                  get_player_name, save_player_name, get_best_score,
                  set_best_score, rename_player, get_music_choice,
                  set_music_choice)
from shop import Shop
from floating_text import FloatingText
from index import Index
from fight import run_fight
from Enemy import Enemy, Bullet
from grenade import Grenades
from events import EventManager
from dimension import run_dimension
from minigame import run_minigame
from shield import Shield
from boss import Boss
from rebirth import (load_rebirths, add_rebirth, clear_rebirths, rebirth_bonus,
                     rebirth_cost, maxed_out, REBIRTH_FACTOR, MAX_REBIRTHS)
from upgrades import (load_upgrades, save_upgrades, clear_upgrades, can_upgrade,
                      max_grenades, max_hearts, magnet_speed, fire_cooldown,
                      bullet_damage, gun_count, spread_angles, auto_shoot_owned,
                      abilities_owned)
from abilities import Abilities, ability_for_keypress
from weapons import (load_state, clear_state, damage_mult, cooldown_mult,
                     weapon_name, run_weapon_screen)


CODES = {
    "FREE100": 100,
    "WELCOME": 67,
    "LEGEND": 50,
}

MILESTONES = [50, 75, 100, 125, 150, 175,
              200, 225, 250, 275, 300,
              325, 350, 375, 400, 425,
              450, 475, 500, 525, 550]

MUSIC_TRACKS = [
    ("TRACK 1", "music.mp3"),
    ("TRACK 2", "music2.mp3"),
    ("TRACK 3", "music3.mp3"),
    ("NO MUSIC", "")
]

SCORE_PER_ENEMY = 20
HURT_COOLDOWN = 60
BOSS_EVERY = 10

GUN_HOLD = 22
GUN_LENGTH = 38

MAX_BULLETS = 400

AUTO_BUTTON_CENTER = (74, 556)
AUTO_BUTTON_RADIUS = 40

HEART_SPACING = 46
HEART_WIDTH = 36
HUD_MARGIN = 20

WORLD_MULTIPLIER = {"end": 4}

# Every shop row whose cost and level live in upgrades.py. A new row needs an
# entry here and nothing else -- forgetting one is what made ABILITIES unbuyable.
LEVEL_ITEMS = {
    "grenades": ("grenade_level", "GRENADES"),
    "hearts": ("heart_level", "HEARTS"),
    "magnet": ("magnet_level", "MAGNET"),
    "fire": ("fire_level", "FIRE RATE"),
    "damage": ("damage_level", "DAMAGE"),
    "guns": ("gun_level", "GUNS"),
    "autoshoot": ("autoshoot_level", "AUTO SHOOT"),
    "abilities": ("ability_level", "ABILITIES"),
}

used_codes = []
speed_level = 0
auto_collect_owned = False
trap_reduction = 0
trap_chance = 0.15
current_world = "earth"
water_unlocked = False
fire_unlocked = False
moon_unlocked = False
end_unlocked = False
rebirths = load_rebirths()
upgrades = load_upgrades()
weapon_state = load_state()
max_health = max_hearts(upgrades)
auto_shoot_on = True
auto_angle = 0.0

pygame.init()
pygame.mixer.init()

clock = pygame.time.Clock()

TITLE = 'Bean island'
screen_width = 1280
screen_height = 720

HUD_Y = 24
GRENADES_Y = 14

screen = pygame.display.set_mode(size=(screen_width, screen_height))
pygame.display.set_caption(f"{TITLE}")

trap_imgs = []
for i in range(1, 4):
    img = pygame.image.load(f'../IMG/TRAP/trap{i}.png').convert_alpha()
    img = pygame.transform.smoothscale(img, (50, 50))
    trap_imgs.append(img)

normal_bean_img = pygame.transform.smoothscale(
    pygame.image.load('../IMG/coffee/coffee bean.png').convert_alpha(),
    (50, 50)
)

# Resolve asset paths relative to THIS file, not the current working directory.
_here = os.path.dirname(os.path.abspath(__file__))


def music_path(filename):
    return os.path.join(_here, '..', 'AUDIO', filename)


def apply_music(filename):
    if not filename:
        pygame.mixer.music.stop()
        return

    try:
        pygame.mixer.music.load(music_path(filename))
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(-1)
    except pygame.error as e:
        print(f"[music] could not play {music_path(filename)}: {e}")
        pygame.mixer.music.stop()


def get_bg(world):
    return backgrounds.get(world, backgrounds["earth"])


def bean_multiplier():
    return WORLD_MULTIPLIER.get(current_world, 1) * rebirth_bonus(rebirths)

BG = get_bg(current_world)

confetti_x, confetti_y = 0, 0
confetti = False
confetti_img = pygame.image.load('../IMG/confetti/confetti.png').convert_alpha()
confetti_img = pygame.transform.smoothscale(confetti_img, (1080, 675))

player_sprite = pygame.sprite.Group()
player = Player(640, 360, screen_width, screen_height)
player_sprite.add(player)

bean = Bean(
    random.randint(0, 1200),
    random.randint(0, 650),
    screen
)
bean.score = 0
floating_texts = []
grenades = Grenades(screen, max_grenades(upgrades))
abilities = Abilities(screen)
events = EventManager(screen, screen_width, screen_height)

collected_beans = {
    "normal": False,
    "gold": False,
    "rainbow": False,
    "legendary": False
}


def wipe_progress():
    global speed_level, auto_collect_owned, trap_reduction, trap_chance
    global used_codes, current_world, water_unlocked, fire_unlocked, moon_unlocked
    global end_unlocked, collected_beans, BG, peak_score, confetti_scores
    global upgrades, max_health, weapon_state

    upgrades = clear_upgrades()
    weapon_state = clear_state()
    max_health = max_hearts(upgrades)
    grenades.max_count = max_grenades(upgrades)

    bean.score = 0
    # Start a fresh run -- don't let the old peak get resubmitted.
    peak_score = 0
    speed_level = 0
    auto_collect_owned = False
    trap_reduction = 0
    trap_chance = 0.15
    used_codes = []
    current_world = "earth"
    water_unlocked = False
    fire_unlocked = False
    moon_unlocked = False
    end_unlocked = False
    collected_beans = {
        "normal": False,
        "gold": False,
        "rainbow": False,
        "legendary": False
    }
    confetti_scores = list(MILESTONES)
    BG = get_bg("earth")
    player.base_speed = 5
    player.speed = player.base_speed
    clear_combat()
    apply_music(get_music_choice())


def do_reset():
    global rebirths

    reset_save()
    clear_rebirths()
    rebirths = 0
    wipe_progress()

    # reset_save() cleared the name, so ask who's playing now. Defined further
    # down the file, but both are module level so it resolves at call time.
    pygame.event.clear()
    name_screen()
    pygame.event.clear()


def buy_upgrade(key, cost, label):
    global shop_cooldown, upgrades, max_health

    bean.score -= cost
    upgrades[key] += 1
    save_upgrades(upgrades)

    max_health = max_hearts(upgrades)
    grenades.max_count = max_grenades(upgrades)

    floating_texts.append(FloatingText(640, 360, f"{label} LV{upgrades[key]}!"))
    click_sound.play()
    shop_cooldown = 20

    save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
              used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
              moon_unlocked, end_unlocked)


def can_rebirth():
    return not maxed_out(rebirths) and bean.score >= rebirth_cost(rebirths)


def do_rebirth():
    global rebirths

    if not can_rebirth():
        return

    # A rebirth keeps who you are -- only the progress goes.
    name = get_player_name()
    reset_save()

    if name:
        save_player_name(name)

    rebirths = add_rebirth()
    wipe_progress()


def draw_center_text(text, font, color, rect):
    surface = font.render(text, False, color)
    screen.blit(
        surface,
        (
            rect.centerx - surface.get_width() // 2,
            rect.centery - surface.get_height() // 2
        )
    )


def worlds_screen():
    global current_world, BG, water_unlocked, fire_unlocked, moon_unlocked
    global end_unlocked

    font = pygame.font.SysFont("slkscr", 45)
    small = pygame.font.SysFont("slkscr", 25)
    tiny = pygame.font.SysFont("slkscr", 20)

    def draw_center_text_local(text, fnt, color, rect):
        surface = fnt.render(text, False, color)
        screen.blit(
            surface,
            (
                rect.centerx - surface.get_width() // 2,
                rect.centery - surface.get_height() // 2
            )
        )

    def draw_card(rect, color, title, subtitle, locked=False, perk=None):
        mouse = pygame.mouse.get_pos()
        card_color = color
        if rect.collidepoint(mouse):
            card_color = tuple(min(c + 20, 255) for c in color)

        pygame.draw.rect(screen, card_color, rect, border_radius=25)
        pygame.draw.rect(screen, (255, 255, 255), rect, 3, border_radius=25)

        title_rect = pygame.Rect(rect.x, rect.y + 35, rect.width, 50)
        draw_center_text_local(title, font, (255, 255, 255), title_rect)

        sub_rect = pygame.Rect(rect.x + 10, rect.y + 150, rect.width - 20, 80)
        draw_center_text_local(subtitle, small, (255, 255, 255), sub_rect)

        if perk:
            perk_rect = pygame.Rect(rect.x + 10, rect.y + 212, rect.width - 20, 34)
            draw_center_text_local(perk, small, (255, 225, 120), perk_rect)

        if locked:
            lock_rect = pygame.Rect(rect.x, rect.y + 260, rect.width, 40)
            draw_center_text_local("LOCKED", tiny, (255, 220, 220), lock_rect)

    # 5 cards: earth, water, fire, moon, end — laid out in a row
    earth = pygame.Rect(42,   170, 220, 330)
    water = pygame.Rect(286,  170, 220, 330)
    fire  = pygame.Rect(530,  170, 220, 330)
    moon_r = pygame.Rect(774, 170, 220, 330)
    end_r = pygame.Rect(1018, 170, 220, 330)
    back  = pygame.Rect(40, 620, 160, 50)

    while True:
        screen.fill((35, 45, 70))

        title = font.render("SELECT WORLD", False, (255, 255, 255))
        screen.blit(title, (screen_width // 2 - title.get_width() // 2, 50))

        draw_card(earth,  (70, 140, 70),   "EARTH", "STARTER WORLD")
        draw_card(water,  (50, 120, 200),  "WATER", "500 BEANS",   not water_unlocked)
        draw_card(fire,   (190, 70, 35),   "FIRE",  "1000 BEANS",  not fire_unlocked)
        draw_card(moon_r, (100, 100, 120), "MOON",  "1500 BEANS",  not moon_unlocked)
        draw_card(end_r,  (62, 45, 85),    "END",   "2500 BEANS",  not end_unlocked,
                  perk="4X BEANS")

        mouse = pygame.mouse.get_pos()
        back_color = (90, 90, 90) if back.collidepoint(mouse) else (60, 60, 60)
        pygame.draw.rect(screen, back_color, back, border_radius=12)
        pygame.draw.rect(screen, (255, 255, 255), back, 2, border_radius=12)
        draw_center_text_local("BACK", small, (255, 255, 255), back)

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    pos = event.pos

                    if back.collidepoint(pos):
                        return

                    # EARTH
                    if earth.collidepoint(pos):
                        current_world = "earth"
                        BG = get_bg("earth")

                    # WATER
                    elif water.collidepoint(pos):
                        if water_unlocked:
                            current_world = "water"
                            BG = get_bg("water")
                        elif bean.score >= 500:
                            bean.score -= 500
                            pygame.event.clear()
                            won = run_fight(screen, "water", fight_loadout())
                            pygame.event.clear()
                            if won:
                                water_unlocked = True
                                current_world = "water"
                                BG = get_bg("water")
                            else:
                                bean.score += 500
                                continue
                        else:
                            continue

                    # FIRE
                    elif fire.collidepoint(pos):
                        if fire_unlocked:
                            current_world = "fire"
                            BG = get_bg("fire")
                        elif bean.score >= 1000:
                            bean.score -= 1000
                            pygame.event.clear()
                            won = run_fight(screen, "fire", fight_loadout())
                            pygame.event.clear()
                            if won:
                                fire_unlocked = True
                                current_world = "fire"
                                BG = get_bg("fire")
                            else:
                                bean.score += 1000
                                continue
                        else:
                            continue

                    # MOON
                    elif moon_r.collidepoint(pos):
                        if moon_unlocked:
                            current_world = "moon"
                            BG = get_bg("moon")
                        elif bean.score >= 1500:
                            bean.score -= 1500
                            pygame.event.clear()
                            won = run_fight(screen, "moon", fight_loadout())
                            pygame.event.clear()
                            if won:
                                moon_unlocked = True
                                current_world = "moon"
                                BG = get_bg("moon")
                            else:
                                bean.score += 1500
                                continue
                        else:
                            continue

                    # END
                    elif end_r.collidepoint(pos):
                        if end_unlocked:
                            current_world = "end"
                            BG = get_bg("end")
                        elif bean.score >= 2500:
                            bean.score -= 2500
                            pygame.event.clear()
                            won = run_fight(screen, "end", fight_loadout())
                            pygame.event.clear()
                            if won:
                                end_unlocked = True
                                current_world = "end"
                                BG = get_bg("end")
                            else:
                                bean.score += 2500
                                continue
                        else:
                            continue

                    else:
                        continue

                    save_data(
                        bean,
                        speed_level,
                        auto_collect_owned,
                        trap_reduction,
                        trap_chance,
                        used_codes,
                        current_world,
                        water_unlocked,
                        fire_unlocked,
                        collected_beans,
                        moon_unlocked,
                        end_unlocked
                    )

                    return

        pygame.display.flip()


def codes_screen():
    global speed_level, auto_collect_owned, trap_reduction, trap_chance
    font = pygame.font.SysFont("slkscr", 40)
    small_font = pygame.font.SysFont("slkscr", 25)

    entered_text = ""

    while True:
        screen.fill((80, 120, 90))

        title = font.render("ENTER CODE", False, (255, 255, 255))
        screen.blit(title, (screen_width // 2 - title.get_width() // 2, 120))

        box = pygame.Rect(390, 250, 500, 70)
        pygame.draw.rect(screen, (30, 30, 30), box)
        pygame.draw.rect(screen, (255, 255, 255), box, 2)

        text = font.render(entered_text, False, (255, 255, 255))
        screen.blit(text, (box.x + 10, box.y + 15))

        hint = small_font.render("ENTER = redeem | ESC = back", False, (220, 220, 220))
        screen.blit(hint, (screen_width // 2 - hint.get_width() // 2, 350))

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    return

                elif event.key == pygame.K_RETURN:
                    code = entered_text.upper()

                    if code in CODES and code not in used_codes:
                        bean.score += CODES[code]
                        used_codes.append(code)

                        save_data(
                            bean,
                            speed_level,
                            auto_collect_owned,
                            trap_reduction,
                            trap_chance,
                            used_codes,
                            current_world,
                            water_unlocked,
                            fire_unlocked,
                            collected_beans,
                            moon_unlocked,
                            end_unlocked
                        )

                        print("Code redeemed!")
                    else:
                        print("Invalid or already used.")

                    entered_text = ""

                elif event.key == pygame.K_BACKSPACE:
                    entered_text = entered_text[:-1]

                else:
                    entered_text += event.unicode

        pygame.display.flip()


def music_screen():
    font = pygame.font.SysFont("slkscr", 45)
    small = pygame.font.SysFont("slkscr", 25)
    tiny = pygame.font.SysFont("slkscr", 20)

    rows = [
        (pygame.Rect(390, 170 + i * 90, 500, 70), label, filename)
        for i, (label, filename) in enumerate(MUSIC_TRACKS)
    ]

    back = pygame.Rect(40, 620, 160, 50)

    while True:
        screen.fill((80, 120, 90))

        title = font.render("MUSIC", False, (255, 255, 255))
        screen.blit(title, (screen_width // 2 - title.get_width() // 2, 80))

        current = get_music_choice()
        mouse = pygame.mouse.get_pos()

        for rect, label, filename in rows:
            if filename == current:
                color = (70, 150, 80)
            elif rect.collidepoint(mouse):
                color = (60, 60, 60)
            else:
                color = (35, 35, 35)

            pygame.draw.rect(screen, color, rect, border_radius=12)
            pygame.draw.rect(screen, (255, 255, 255), rect, 2, border_radius=12)
            draw_center_text(label, small, (255, 255, 255), rect)

            if filename == current:
                marker = tiny.render("PLAYING", False, (220, 245, 220))
                screen.blit(marker, (rect.right + 15, rect.centery - 10))

        back_color = (90, 90, 90) if back.collidepoint(mouse) else (60, 60, 60)
        pygame.draw.rect(screen, back_color, back, border_radius=12)
        pygame.draw.rect(screen, (255, 255, 255), back, 2, border_radius=12)
        draw_center_text("BACK", small, (255, 255, 255), back)

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

                if back.collidepoint(event.pos):
                    click_sound.play()
                    return

                for rect, label, filename in rows:
                    if rect.collidepoint(event.pos):
                        click_sound.play()
                        set_music_choice(filename)
                        apply_music(filename)

        pygame.display.flip()
        clock.tick(60)


def rebirth_screen():
    font = pygame.font.SysFont("slkscr", 48)
    small = pygame.font.SysFont("slkscr", 24)
    tiny = pygame.font.SysFont("slkscr", 20)

    yes = pygame.Rect(350, 470, 240, 70)
    no = pygame.Rect(690, 470, 240, 70)

    while True:
        screen.fill((46, 28, 68))

        title = font.render("REBIRTH", False, (255, 255, 255))
        screen.blit(title, (screen_width // 2 - title.get_width() // 2, 100))

        maxed = maxed_out(rebirths)
        cost = rebirth_cost(rebirths)
        allowed = can_rebirth()

        if maxed:
            lines = [
                f"YOU HAVE ALL {MAX_REBIRTHS} REBIRTHS",
                f"EVERY BEAN IS ALREADY WORTH {rebirth_bonus(rebirths)}X",
                "",
                f"A BEAN IN THE END IS {4 * rebirth_bonus(rebirths)}",
            ]
        else:
            lines = [
                "WIPE EVERY BEAN, UPGRADE AND WORLD",
                f"IN RETURN EVERY BEAN IS WORTH {REBIRTH_FACTOR}X MORE",
                "",
                f"NOW {rebirth_bonus(rebirths)}X       AFTER {rebirth_bonus(rebirths + 1)}X",
                f"A BEAN IN THE END WOULD BE {4 * rebirth_bonus(rebirths + 1)}",
            ]

        for index, line in enumerate(lines):
            if not line:
                continue
            color = (255, 225, 140) if index >= 3 else (235, 225, 245)
            surface = small.render(line, False, color)
            screen.blit(surface, (screen_width // 2 - surface.get_width() // 2, 190 + index * 42))

        if not maxed:
            price = tiny.render(f"COST {cost} BEANS       YOU HAVE {bean.score}", False,
                                (190, 240, 190) if allowed else (245, 180, 180))
            screen.blit(price, (screen_width // 2 - price.get_width() // 2, 408))

        badge = tiny.render(f"REBIRTHS USED: {rebirths} / {MAX_REBIRTHS}", False, (210, 190, 230))
        screen.blit(badge, (screen_width // 2 - badge.get_width() // 2, 438))

        mouse = pygame.mouse.get_pos()

        if maxed:
            yes_label = "MAXED OUT"
        elif allowed:
            yes_label = f"REBIRTH  {cost}"
        else:
            yes_label = f"NEED {cost - bean.score} MORE"

        yes_base = (130, 60, 170) if allowed else (62, 52, 72)
        yes_hover = (160, 80, 205) if allowed else (62, 52, 72)

        for rect, label, base, hover in ((yes, yes_label, yes_base, yes_hover),
                                        (no, "NOT YET", (60, 60, 60), (90, 90, 90))):
            color = hover if rect.collidepoint(mouse) else base
            pygame.draw.rect(screen, color, rect, border_radius=14)
            pygame.draw.rect(screen, (255, 255, 255), rect, 2, border_radius=14)
            draw_center_text(label, small, (255, 255, 255), rect)

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if no.collidepoint(event.pos):
                    click_sound.play()
                    return

                if yes.collidepoint(event.pos) and allowed:
                    click_sound.play()
                    do_rebirth()
                    return

        pygame.display.flip()
        clock.tick(60)


# Load save
_save = load_data()
speed_level = _save.get("speed_level", 0)
auto_collect_owned = _save.get("auto_collect_owned", False)
trap_reduction = _save.get("trap_reduction", 0)
trap_chance = _save.get("trap_chance", 0.15)
bean.score = _save.get("score", 0)
used_codes = _save.get("used_codes", [])
current_world = _save.get("current_world", "earth")
water_unlocked = _save.get("water_unlocked", False)
fire_unlocked = _save.get("fire_unlocked", False)
moon_unlocked = _save.get("moon_unlocked", False)
end_unlocked = _save.get("end_unlocked", False)
collected_beans = _save.get(
    "collected_beans",
    {
        "normal": False,
        "gold": False,
        "rainbow": False,
        "legendary": False
    }
)

BG = get_bg(current_world)

apply_music(get_music_choice())


def name_screen(changing=False):
    """Ask the player what name should appear on the leaderboard.

    changing=True means they already have a name and are fixing it, so ESC
    can back out and the leaderboard row gets carried over to the new name.
    """
    font = pygame.font.SysFont("slkscr", 40)
    small_font = pygame.font.SysFont("slkscr", 25)
    tiny_font = pygame.font.SysFont("slkscr", 20)

    old_name = get_player_name()
    entered_text = old_name

    while True:
        screen.fill((80, 120, 90))

        heading = "CHANGE NAME" if changing else "WHO ARE YOU?"
        title = font.render(heading, False, (255, 255, 255))
        screen.blit(title, (screen_width // 2 - title.get_width() // 2, 130))

        sub = tiny_font.render(
            "THIS NAME GOES ON THE HIGH SCORE BOARD", False, (215, 235, 215))
        screen.blit(sub, (screen_width // 2 - sub.get_width() // 2, 195))

        box = pygame.Rect(390, 250, 500, 70)
        pygame.draw.rect(screen, (30, 30, 30), box)
        pygame.draw.rect(screen, (255, 255, 255), box, 2)

        text = font.render(entered_text, False, (255, 255, 255))
        screen.blit(text, (box.x + 15, box.y + 15))

        # Blinking cursor.
        if (pygame.time.get_ticks() // 400) % 2 == 0:
            cursor_x = box.x + 18 + text.get_width()
            pygame.draw.line(screen, (255, 255, 255),
                             (cursor_x, box.y + 18),
                             (cursor_x, box.y + 52), 2)

        hint_text = ("ENTER = save  |  ESC = cancel" if changing
                     else "ENTER = confirm (max 12)")
        hint = small_font.render(hint_text, False, (220, 220, 220))
        screen.blit(hint, (screen_width // 2 - hint.get_width() // 2, 350))

        if changing and old_name:
            cur = tiny_font.render(
                f"CURRENTLY: {old_name}", False, (200, 225, 200))
            screen.blit(cur, (screen_width // 2 - cur.get_width() // 2, 395))

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:

                # Only allow backing out if they already have a name --
                # on first launch we need one before anything else.
                if event.key == pygame.K_ESCAPE and changing:
                    return old_name

                elif event.key == pygame.K_RETURN:
                    if entered_text.strip():
                        # rename_player carries the existing board row over
                        # so a typo fix doesn't leave a ghost entry behind.
                        return rename_player(entered_text)

                elif event.key == pygame.K_BACKSPACE:
                    entered_text = entered_text[:-1]

                elif event.unicode.isprintable() and len(entered_text) < 12:
                    entered_text += event.unicode

        pygame.display.flip()
        clock.tick(60)


def submit_current_run():
    """Push this run's peak score onto the leaderboard."""
    set_best_score(peak_score)

    name = get_player_name()
    if not name:
        name = name_screen()

    return submit_score(name, peak_score)


def hearts_origin():
    strip = (max_health - 1) * HEART_SPACING + HEART_WIDTH
    return screen_width - HUD_MARGIN - strip + 10


def grenades_origin():
    return hearts_origin() - 10 - HUD_MARGIN - grenades.width()


def draw_hearts():
    origin = hearts_origin()

    for i in range(max_health):
        x = origin + i * HEART_SPACING
        y = HUD_Y

        color = (210, 60, 60) if i < player_health else (70, 70, 70)

        pygame.draw.circle(screen, color, (x, y), 10)
        pygame.draw.circle(screen, color, (x + 16, y), 10)
        pygame.draw.polygon(
            screen,
            color,
            [(x - 10, y + 4), (x + 26, y + 4), (x + 8, y + 24)]
        )


def draw_grenades():
    grenades.draw(grenades_origin(), GRENADES_Y)


def aim_angle():
    px, py = player.rect.center
    mx, my = pygame.mouse.get_pos()

    if math.hypot(mx - px, my - py) < 1:
        return None

    return math.atan2(my - py, mx - px)


def draw_gun():
    base = aim_angle()

    if base is None:
        return

    for angle in spread_angles(base, gun_count(upgrades)):
        draw_barrel(angle)


def draw_barrel(angle):
    px, py = player.rect.center
    dx, dy = math.cos(angle), math.sin(angle)

    grip = (px + dx * GUN_HOLD, py + dy * GUN_HOLD)
    tip = (px + dx * (GUN_HOLD + GUN_LENGTH), py + dy * (GUN_HOLD + GUN_LENGTH))

    pygame.draw.line(screen, (40, 40, 50), grip, tip, 9)
    pygame.draw.line(screen, (125, 130, 145), grip, tip, 4)
    pygame.draw.circle(screen, (55, 55, 65), (int(grip[0]), int(grip[1])), 7)
    pygame.draw.circle(screen, (235, 190, 90), (int(tip[0]), int(tip[1])), 4)


def shot_cooldown():
    return max(1, int(fire_cooldown(upgrades) * cooldown_mult(weapon_state)))


def shot_damage():
    return max(1, int(bullet_damage(upgrades) * damage_mult(weapon_state)))


def auto_firing():
    return auto_shoot_owned(upgrades) and auto_shoot_on


def fight_loadout():
    """Everything the boss arenas need to know about your kit."""
    return {
        "hearts": max_health,
        "damage": shot_damage(),
        "cooldown": shot_cooldown(),
        "guns": gun_count(upgrades),
        "auto": auto_firing(),
        "weapon": weapon_name(weapon_state),
        "abilities": abilities if abilities_owned(upgrades) else None,
    }


def use_ability(key):
    global enemy

    if not abilities_owned(upgrades) or not abilities.trigger(key):
        return

    if key != "superkill":
        return

    bullets.clear()

    if enemy is not None:
        reward_kill(enemy)
        enemy = None


def reward_kill(dead):
    floating_texts.append(
        FloatingText(dead.rect.centerx, dead.rect.top, "ENEMY DOWN!"))

    bounty = getattr(dead, "reward_beans", 0) * bean_multiplier()

    if bounty:
        bean.score += bounty
        floating_texts.append(
            FloatingText(dead.rect.centerx, dead.rect.top - 80, f"+{bounty} BOUNTY!"))

    for _ in range(getattr(dead, "reward_grenades", 0)):
        grenades.add()

    if not grenades.is_full():
        grenades.add()
        floating_texts.append(
            FloatingText(dead.rect.centerx, dead.rect.top - 40, "+1 GRENADE!"))


def fire_bullets():
    if auto_firing():
        base = auto_angle
    else:
        base = aim_angle()

    if base is None:
        return

    px, py = player.rect.centerx, player.rect.centery

    for angle in spread_angles(base, gun_count(upgrades), auto_firing()):
        if len(bullets) >= MAX_BULLETS:
            return

        target = (px + math.cos(angle) * 400, py + math.sin(angle) * 400)
        bullets.append(Bullet(px, py, int(target[0]), int(target[1])))


def auto_button_hit(pos):
    dx = pos[0] - AUTO_BUTTON_CENTER[0]
    dy = pos[1] - AUTO_BUTTON_CENTER[1]
    return math.hypot(dx, dy) <= AUTO_BUTTON_RADIUS


def draw_auto_button():
    if not auto_shoot_owned(upgrades):
        return

    centre = AUTO_BUTTON_CENTER
    hovered = auto_button_hit(pygame.mouse.get_pos())

    body = (225, 55, 55) if auto_shoot_on else (105, 48, 52)
    shine = (255, 130, 125) if auto_shoot_on else (140, 80, 82)

    pygame.draw.circle(screen, (232, 232, 236), centre, AUTO_BUTTON_RADIUS + 7)
    pygame.draw.circle(screen, (150, 152, 160), centre, AUTO_BUTTON_RADIUS + 7, 3)
    pygame.draw.circle(screen, (58, 58, 64), centre, AUTO_BUTTON_RADIUS + 2)
    pygame.draw.circle(screen, body, centre, AUTO_BUTTON_RADIUS)

    if hovered:
        pygame.draw.circle(screen, (255, 245, 180), centre, AUTO_BUTTON_RADIUS, 3)

    pygame.draw.circle(screen, shine, (centre[0] - 12, centre[1] - 14), 11)

    label = hint_font.render("AUTO SHOOT", False, (235, 235, 240))
    screen.blit(label, (centre[0] - label.get_width() // 2, centre[1] + AUTO_BUTTON_RADIUS + 12))

    state = hint_font.render("ON" if auto_shoot_on else "OFF", False,
                             (190, 255, 190) if auto_shoot_on else (235, 170, 170))
    screen.blit(state, (centre[0] - state.get_width() // 2, centre[1] + AUTO_BUTTON_RADIUS + 34))


def spawn_enemy(kind=Enemy):
    edge = random.choice(("top", "bottom", "left", "right"))

    if edge == "top":
        return kind(random.randint(0, screen_width - 60), -70)

    if edge == "bottom":
        return kind(random.randint(0, screen_width - 60), screen_height + 10)

    if edge == "left":
        return kind(-70, random.randint(0, screen_height - 60))

    return kind(screen_width + 10, random.randint(0, screen_height - 60))


def draw_first_frame():
    screen.blit(BG, (0, 0))
    player_sprite.draw(screen)
    draw_gun()
    bean.draw()
    bean.draw_score()
    draw_hearts()
    draw_grenades()
    draw_auto_button()


def fade_in(step=24):
    snapshot = screen.copy()

    overlay = pygame.Surface((screen_width, screen_height))
    overlay.fill((0, 0, 0))

    for alpha in range(255, -1, -step):
        overlay.set_alpha(alpha)

        screen.blit(snapshot, (0, 0))
        screen.blit(overlay, (0, 0))

        pygame.display.flip()
        pygame.time.delay(10)


def fade_out(step=24):
    snapshot = screen.copy()

    overlay = pygame.Surface((screen_width, screen_height))
    overlay.fill((0, 0, 0))

    for alpha in range(0, 256, step):
        overlay.set_alpha(alpha)

        screen.blit(snapshot, (0, 0))
        screen.blit(overlay, (0, 0))

        pygame.display.flip()
        pygame.time.delay(10)


def handle_menu_choice(choice):
    """Dispatch a menu button. Shared by the pre-game menu and the m key."""
    global weapon_state

    if choice == "reset":
        do_reset()

    elif choice == "rename":
        pygame.event.clear()
        name_screen(changing=True)
        pygame.event.clear()

    elif choice == "codes":
        pygame.event.clear()
        codes_screen()
        pygame.event.clear()

    elif choice == "worlds":
        pygame.event.clear()
        worlds_screen()
        pygame.event.clear()

    elif choice == "music":
        pygame.event.clear()
        music_screen()
        pygame.event.clear()

    elif choice == "minigames":
        pygame.event.clear()
        bean.score += run_minigame(screen, bean_multiplier(), bean)
        save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
                  used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
                  moon_unlocked, end_unlocked)
        pygame.event.clear()

    elif choice == "guns":
        pygame.event.clear()
        weapon_state = run_weapon_screen(screen, bean, weapon_state)
        save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
                  used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
                  moon_unlocked, end_unlocked)
        pygame.event.clear()

    elif choice == "rebirth":
        pygame.event.clear()
        rebirth_screen()
        pygame.event.clear()

    elif choice == "index":
        pygame.event.clear()
        worlds = {
            "earth": True,
            "water": water_unlocked,
            "fire": fire_unlocked,
            "moon": moon_unlocked,
            "end": end_unlocked
        }
        Index(screen).run(worlds, collected_beans)
        pygame.event.clear()


def clear_combat():
    global player_health, hurt_timer, enemy_progress, enemy, bullets, enemy_shield
    global shoot_timer, enemies_spawned

    player_health = max_health
    hurt_timer = 0
    shoot_timer = 0
    enemies_spawned = 0
    enemy_progress = 0
    enemy = None
    enemy_shield = None
    bullets = []
    grenades.reset()
    abilities.reset()
    events.clear()


def throw_grenade():
    global enemy, bullets

    if enemy is None:
        return

    if not grenades.use():
        return

    floating_texts.append(
        FloatingText(enemy.rect.centerx, enemy.rect.top, "BOOM!"))
    floating_texts.append(
        FloatingText(enemy.rect.centerx, enemy.rect.top - 40, "ENEMY DOWN!"))

    enemy = None
    bullets = []


def enter_dimension():
    global player_health

    fade_out()

    hearts = run_dimension(screen, player, player_sprite, bean, grenades)
    player_health = min(player_health + hearts, max_health)
    events.clear()

    save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
              used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
              moon_unlocked, end_unlocked)

    pygame.event.clear()
    draw_first_frame()
    fade_in()


def game_over():
    submit_current_run()
    fade_out()
    clear_combat()

    pygame.event.clear()
    choice = menu.run(fade=True)
    pygame.event.clear()
    handle_menu_choice(choice)

    draw_first_frame()
    fade_in()


menu = Menu(screen, TITLE)

# Ask for a name once, on first ever launch.
if not get_player_name():
    pygame.event.clear()
    name_screen()
    pygame.event.clear()

while True:
    choice = menu.run()

    if choice == "start":
        break

    handle_menu_choice(choice)


shop = Shop(screen)
shop_open = False
shop_buttons = []
shop_cooldown = 0

hint_font = pygame.font.SysFont("slkscr", 22)
milestone_font = pygame.font.SysFont("slkscr", 75)
fps_font = pygame.font.SysFont("slkscr", 25)

player.base_speed = 5 + speed_level
player.speed = player.base_speed


def spawn_bean():
    bean.rect.topleft = (random.randint(0, 1200), random.randint(0, 650))
    bean.trap_checked = False

    roll = random.random()
    gold_edge = bean.gold_chance
    rainbow_edge = gold_edge + bean.rainbow_chance
    trap_edge = rainbow_edge + trap_chance * events.trap_mult()
    crate_edge = trap_edge + bean.crate_bean_chance
    heart_edge = crate_edge + bean.heart_crate_chance

    if roll < bean.legendary_chance:
        bean.become("legendary", bean.legendary_bean)

    elif roll < gold_edge:
        bean.become("gold", bean.gold_bean)

    elif roll < rainbow_edge:
        bean.become("rainbow", bean.rainbow_bean)

    elif roll < trap_edge:
        bean.hidden_trap_img = random.choice(trap_imgs)
        bean.become("trap", normal_bean_img)

    elif roll < crate_edge:
        bean.become("crate", bean.crate_bean)

    elif roll < heart_edge and player_health < max_health:
        bean.become("heart", bean.heart_crate)

    else:
        bean.become("normal", normal_bean_img)

    bean.rect = bean.img.get_rect(topleft=bean.rect.topleft)


bean_visible = True
bean_respawn_time = 0
bean_delay = 250

confetti_scores = list(MILESTONES)
confetti_active = False
confetti_x, confetti_y = 0, 0
# Peak score is what the leaderboard ranks on. bean.score is spendable
# (shop + world unlocks), so the current value is not a measure of skill.
peak_score = max(bean.score, get_best_score())

player_health = max_health
hurt_timer = 0
shoot_timer = 0
# Counts beans earned in THIS run. Keyed off the saved peak it would never
# fire for a returning player, who starts with their all-time best loaded.
enemy_progress = 0
enemies_spawned = 0
enemy = None
enemy_shield = None
bullets = []

draw_first_frame()
fade_in()

running = True
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            save_data(
                bean,
                speed_level,
                auto_collect_owned,
                trap_reduction,
                trap_chance,
                used_codes,
                current_world,
                water_unlocked,
                fire_unlocked,
                collected_beans,
                moon_unlocked,
                end_unlocked
            )
            submit_current_run()
            running = False
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            ability_key = ability_for_keypress(event.key)

            if event.key == pygame.K_b:
                shop_open = not shop_open
                click_sound.play()

            elif event.key == pygame.K_i and not shop_open:
                throw_grenade()

            elif ability_key and not shop_open:
                use_ability(ability_key)

            elif event.key == pygame.K_g and not shop_open:
                click_sound.play()
                handle_menu_choice("minigames")

            elif event.key == pygame.K_r and not shop_open:
                click_sound.play()
                handle_menu_choice("rebirth")

            elif event.key == pygame.K_m:
                click_sound.play()
                # Submit before showing the menu so the board is up to date
                # when the player looks at it.
                fade_out()
                submit_current_run()
                pygame.event.clear()
                choice = menu.run(fade=True)
                pygame.event.clear()
                handle_menu_choice(choice)

                if choice == "start":
                    draw_first_frame()
                    fade_in()

        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and not shop_open and auto_shoot_owned(upgrades)
                and auto_button_hit(event.pos)):
            auto_shoot_on = not auto_shoot_on
            click_sound.play()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and shop_open:
            if shop_cooldown <= 0:
                for btn_rect, item_key, cost in shop_buttons:
                    if btn_rect.collidepoint(event.pos) and bean.score >= cost:
                        if item_key == "speed":
                            bean.score -= cost
                            speed_level += 1
                            player.base_speed += 1
                            player.speed = player.base_speed
                            floating_texts.append(FloatingText(640, 360, f"SPEED LV{speed_level}!"))
                            click_sound.play()
                            shop_cooldown = 20
                            save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
                                      used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
                      moon_unlocked, end_unlocked)

                        elif item_key == "auto" and not auto_collect_owned:
                            bean.score -= cost
                            auto_collect_owned = True
                            floating_texts.append(FloatingText(640, 360, "AUTO COLLECT!"))
                            click_sound.play()
                            shop_cooldown = 20
                            save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
                                      used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
                      moon_unlocked, end_unlocked)

                        elif item_key == "trap":
                            bean.score -= cost
                            trap_reduction += 1
                            trap_chance = max(0.01, 0.15 - trap_reduction * 0.03)
                            floating_texts.append(FloatingText(640, 360, f"TRAP SHIELD LV{trap_reduction}!"))
                            click_sound.play()
                            shop_cooldown = 20
                            save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
                                      used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
                      moon_unlocked, end_unlocked)

                        elif item_key in LEVEL_ITEMS:
                            level_key, label = LEVEL_ITEMS[item_key]

                            if can_upgrade(upgrades, level_key):
                                buy_upgrade(level_key, cost, label)

                                if item_key == "hearts":
                                    player_health = min(player_health + 1, max_health)
                                elif item_key == "autoshoot":
                                    auto_shoot_on = True

    if shop_cooldown > 0:
        shop_cooldown -= 1

    if not shop_open:
        events.update(current_world)

        player.speed = player.base_speed * events.speed_mult()
        player_sprite.update()
        events.apply_pull(player.rect, 2)

        if events.hole_hit(player.rect):
            enter_dimension()

        if events.jitter() and bean_visible and random.random() < 0.012:
            bean.rect.topleft = (random.randint(0, 1200), random.randint(0, 650))

        if bean_visible:
            events.apply_pull(bean.rect, 3)

        bean_range = bean.rect.inflate(100, 100)

        if player.rect.colliderect(bean_range):
            if not bean.triggered:
                bean.triggered = True
                if bean.is_trap:
                    bean.img = bean.hidden_trap_img
        else:
            bean.triggered = False

        if auto_collect_owned and bean_visible:
            bx, by = bean.rect.centerx, bean.rect.centery
            px, py = player.rect.centerx, player.rect.centery
            ddx, ddy = px - bx, py - by
            dist = math.sqrt(ddx * ddx + ddy * ddy)
            if dist > 1:
                speed_drift = magnet_speed(upgrades)
                bean.rect.x += (ddx / dist) * speed_drift
                bean.rect.y += (ddy / dist) * speed_drift

        current_time = pygame.time.get_ticks()

        if bean_visible and player.rect.colliderect(bean.rect):
            collect_sound.play()
            collect_sound.set_volume(0.3)
            player.boost_timer = 135
            events.count_bean()

            if not (bean.is_trap or bean.is_crate_bean or bean.is_heart_crate):
                if bean.is_gold:
                    collected_beans["gold"] = True
                elif bean.is_rainbow:
                    collected_beans["rainbow"] = True
                elif bean.is_legendary:
                    collected_beans["legendary"] = True
                else:
                    collected_beans["normal"] = True

            if bean.is_trap:
                bean.score -= 1
                floating_texts.append(FloatingText(player.rect.centerx, bean.rect.top, "-1 TRAP!"))

            elif bean.is_crate_bean:
                if grenades.is_full():
                    floating_texts.append(
                        FloatingText(player.rect.centerx, bean.rect.top, "GRENADES FULL!"))
                else:
                    grenades.add()
                    floating_texts.append(
                        FloatingText(player.rect.centerx, bean.rect.top, "+1 GRENADE!"))

            elif bean.is_heart_crate:
                player_health = min(player_health + 1, max_health)
                floating_texts.append(
                    FloatingText(player.rect.centerx, bean.rect.top, "+1 HEART!"))

            else:
                if getattr(bean, "is_gold", False):
                    gain, kind = 3, " GOLD"
                elif getattr(bean, "is_rainbow", False):
                    gain, kind = 5, " RAINBOW"
                elif getattr(bean, "is_legendary", False):
                    gain, kind = 10, " LEGENDARY"
                else:
                    gain, kind = 1, ""

                gain *= bean_multiplier() * events.bean_bonus()
                bean.score += gain
                enemy_progress += gain

                floating_texts.append(
                    FloatingText(player.rect.centerx, bean.rect.top, f"+{gain}{kind}!"))

            bean.become("normal", bean.img)

            save_data(bean, speed_level, auto_collect_owned, trap_reduction, trap_chance,
                      used_codes, current_world, water_unlocked, fire_unlocked, collected_beans,
                      moon_unlocked, end_unlocked)

            bean_visible = False
            bean_respawn_time = current_time + int(bean_delay * events.respawn_mult())

        if not bean_visible and pygame.time.get_ticks() >= bean_respawn_time:
            spawn_bean()
            bean_visible = True
            bean.triggered = False

        if bean.score < 0:
            bean.score = 0

        if enemy is not None and events.is_active():
            if enemy_shield is None:
                enemy_shield = Shield()
        else:
            enemy_shield = None

        abilities.tick()

        if enemy is not None and not abilities.is_active("freeze"):
            enemy.chase(player.rect)

        if hurt_timer > 0:
            hurt_timer -= 1

        elif (enemy is not None and player.rect.colliderect(enemy.rect)
                and not abilities.is_active("shield")):
            player_health -= 1
            hurt_timer = HURT_COOLDOWN
            floating_texts.append(
                FloatingText(player.rect.centerx, player.rect.top, "-1 HEART!"))

        if shoot_timer > 0:
            shoot_timer -= 1

        auto_angle += 0.17

        holding = (pygame.mouse.get_pressed()[0]
                   and not auto_button_hit(pygame.mouse.get_pos()))

        if (auto_firing() or holding) and shoot_timer <= 0:
            fire_bullets()
            shoot_timer = shot_cooldown()

        for bullet in bullets:
            bullet.update()

        bullets = [
            b for b in bullets
            if not b.off_screen(screen_width, screen_height)
        ]

        if enemy is not None:
            for bullet in list(bullets):
                if enemy is None:
                    break

                if bullet.rect.colliderect(enemy.rect):
                    bullets.remove(bullet)

                    if enemy_shield and enemy_shield.blocks(bullet.rect, enemy.rect):
                        floating_texts.append(
                            FloatingText(bullet.rect.centerx, bullet.rect.centery, "BLOCKED!"))
                        continue

                    for _ in range(shot_damage()):
                        enemy.take_hit()

                    if not enemy.alive():
                        reward_kill(enemy)
                        enemy = None

        if player_health <= 0:
            game_over()

        # Remember the highest we ever got, before the shop can spend it.
        # Push it to the board straight away -- waiting until quit/menu meant
        # a new player saw "NO SCORES YET" the whole time they were playing.
        if bean.score > peak_score:
            peak_score = bean.score
            set_best_score(peak_score)
            submit_score(get_player_name(), peak_score)

        if events.rush() and enemy is None:
            enemy_progress = SCORE_PER_ENEMY

        if enemy_progress >= SCORE_PER_ENEMY and enemy is None:
            enemy_progress -= SCORE_PER_ENEMY
            enemies_spawned += 1

            if enemies_spawned % BOSS_EVERY == 0:
                enemy = spawn_enemy(Boss)
                floating_texts.append(
                    FloatingText(500, 240, "MEGA GOOBER!"))
            else:
                enemy = spawn_enemy()
                floating_texts.append(
                    FloatingText(540, 240, "ENEMY INCOMING!"))

    shake_x, shake_y = events.shake_offset()

    if shake_x or shake_y:
        screen.fill((15, 15, 20))

    screen.blit(BG, (shake_x, shake_y))
    events.draw_backdrop()

    if bean.score in confetti_scores and not confetti_active:
        confetti_scores.remove(bean.score)
        confetti_active = True
        milestone_timer = 180

    if confetti_active:
        confetti_img.set_alpha(min(255, milestone_timer * 4))
        screen.blit(confetti_img, (screen_width // 2 - confetti_img.get_width() // 2,
                                   screen_height // 2 - confetti_img.get_height() // 2))

        text = milestone_font.render('MILESTONE!', False, (220, 220, 220))
        screen.blit(text, (screen_width // 2 - text.get_width() // 2, 100))
        milestone_timer -= 1
        if milestone_timer <= 0:
            confetti_active = False

    player_sprite.draw(screen)
    draw_gun()

    if enemy is not None:
        enemy.draw(screen)

        if enemy_shield:
            enemy_shield.draw(screen, enemy.rect)

    for bullet in bullets:
        bullet.draw(screen)

    if bean_visible:
        bean.draw()

    events.draw()

    bean.draw_score()

    hud_line = 56

    if rebirths:
        rebirth_text = hint_font.render(
            f"REBIRTH {rebirths}  -  {rebirth_bonus(rebirths)}X BEANS", False, (235, 200, 255))
        screen.blit(rebirth_text, (14, hud_line))
        hud_line += 22

    gun_text = hint_font.render(
        f"GUN: {weapon_name(weapon_state)}  x{gun_count(upgrades)}", False, (205, 220, 245))
    screen.blit(gun_text, (14, hud_line))

    draw_hearts()
    draw_grenades()
    draw_auto_button()

    if abilities_owned(upgrades):
        abilities.draw(screen_width // 2 - abilities.width() // 2, 650)

    for text in floating_texts:
        text.update()
        text.draw(screen)

    floating_texts = [t for t in floating_texts if t.alive()]

    hint_surf = hint_font.render("b = SHOP", False, (220, 220, 220))
    screen.blit(hint_surf, (screen_width - hint_surf.get_width() - 12, screen_height - 30))

    hint_surf = hint_font.render("m = MENU", False, (220, 220, 220))
    screen.blit(hint_surf, (screen_width - hint_surf.get_width() - 12, screen_height - 50))

    hint_surf = hint_font.render("i = GRENADE", False, (220, 220, 220))
    screen.blit(hint_surf, (screen_width - hint_surf.get_width() - 12, screen_height - 70))

    hint_surf = hint_font.render("HOLD CLICK = SHOOT", False, (220, 220, 220))
    screen.blit(hint_surf, (screen_width - hint_surf.get_width() - 12, screen_height - 90))

    hint_surf = hint_font.render("g = MINIGAME", False, (220, 220, 220))
    screen.blit(hint_surf, (screen_width - hint_surf.get_width() - 12, screen_height - 110))

    if shop_open:
        shop_buttons = shop.draw(bean, speed_level, auto_collect_owned, trap_reduction,
                                 upgrades)

    fps = clock.get_fps()
    fps_text = fps_font.render(f"FPS: {int(fps)}", False, (255, 255, 255))
    screen.blit(fps_text, (17, 675))


    pygame.display.flip()
    clock.tick(60)