import pygame, random, sys, time
import json
import os

# ============= ДОБАВЛЕНО ДЛЯ ANDROID =============
try:
    import android
    from android import activity
    android.init()
    ANDROID = True
except ImportError:
    ANDROID = False

# Настройка размеров экрана для Android
if ANDROID:
    # Получаем размеры экрана устройства
    import pygame.display
    info = pygame.display.Info()
    # Если еще не инициализирован дисплей, используем стандартные размеры
    if info.current_w == 0 or info.current_h == 0:
        W, H = 500, 650
    else:
        W, H = info.current_w, info.current_h
        # Адаптируем размеры для лучшего отображения
        if W > H:
            # Ландшафтная ориентация
            W, H = H, W
        # Немного уменьшаем для отступов
        W = min(W, 500)
        H = min(H, 650)
else:
    W, H = 500, 650

# Путь для сохранений на Android
if ANDROID:
    # На Android используем защищенное хранилище
    SAVE_FILE = os.path.join(os.environ.get('ANDROID_PRIVATE', '/sdcard'), 'highscore.json')
else:
    SAVE_FILE = "highscore.json"
# =================================================

# Инициализация pygame
pygame.init()

# Настройка экрана для Android
if ANDROID:
    # Полноэкранный режим на Android
    screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF)
else:
    screen = pygame.display.set_mode((W, H))

# Остальные настройки
TILE = 50
GRID_W, GRID_H = 7, 7
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 36, True)
small_font = pygame.font.SysFont("Arial", 24, True)
big_font = pygame.font.SysFont("Arial", 48, True)

# Файл для сохранения рекорда (уже определен выше)

# Загрузка рекорда
def load_highscore():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, 'r') as f:
                data = json.load(f)
                return data.get('highscore', 0)
        except:
            return 0
    return 0

def save_highscore(score):
    # Создаем директорию, если её нет
    if ANDROID:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
    with open(SAVE_FILE, 'w') as f:
        json.dump({'highscore': score}, f)

themes = [
    {"bg":(30,30,40),"grid":(60,60,80)},
    {"bg":(20,28,34),"grid":(55,70,90)},
    {"bg":(25,22,35),"grid":(70,55,95)},
    {"bg":(18,26,22),"grid":(50,80,60)}
]
theme_idx = 0

colors = [(255,0,0),(0,255,0),(0,0,255),(255,255,0),(255,165,0),(0,255,255),(255,0,255)]
grid = [[0]*GRID_W for _ in range(GRID_H)]
score, display_score = 0, 0
highscore = load_highscore()
game_over, need_check_moves = False, False
last_move_time = None

# Состояния игры
MENU = 0
GAME = 1
SETTINGS = 2
ADMIN_PANEL = 3
PAUSE = 4
game_state = MENU

shapes = [
    [(0,0)],[(0,0),(1,0)],[(0,0),(0,1)],[(0,0),(1,0),(0,1),(1,1)],
    [(0,0),(1,0),(2,0)],[(0,0),(0,1),(0,2)],[(0,0),(1,0),(2,0),(3,0)],
    [(0,0),(0,1),(0,2),(0,3)],[(0,0),(1,0),(2,0),(1,1)],[(0,0),(0,1),(1,1),(2,1)],
    [(1,0),(0,1),(1,1),(2,1)],[(0,0),(1,0),(1,1),(2,1)],[(1,0),(0,1),(1,1),(1,2)],
    [(0,0),(0,1),(1,1),(1,2)]
]

class Piece:
    def __init__(self):
        self.shape = random.choice(shapes)
        self.color = random.choice(colors)
        self.anim_progress = 1.0
    def draw(self, surf, ox, oy, s, alpha=255):
        surface = pygame.Surface((s*5, s*5), pygame.SRCALPHA)
        for x,y in self.shape:
            r = pygame.Rect(x*s, y*s, s-2, s-2)
            pygame.draw.rect(surface, (*self.color, alpha), r, border_radius=6)
        surf.blit(surface, (ox, oy))

pieces = [Piece() for _ in range(3)]
selected = None
particle_list, animating_cells, clear_animations = [], [], []
anim_timer, placing_piece, placing_coords = 0, None, None

def spawn_particles(cx, cy, color):
    for _ in range(15):
        vx, vy = random.uniform(-2,2), random.uniform(-2,2)
        particle_list.append([cx, cy, vx, vy, color, random.randint(15,30)])

def update_particles():
    for p in particle_list[:]:
        p[0]+=p[2]; p[1]+=p[3]; p[5]-=1
        if p[5]<=0: particle_list.remove(p)

def draw_particles(surf):
    for x,y,_,_,c,l in particle_list:
        pygame.draw.circle(surf, c, (int(x),int(y)), max(1,l//8))

def can_place(piece, gx, gy):
    for x,y in piece.shape:
        nx,ny=gx+x,gy+y
        if nx<0 or ny<0 or nx>=GRID_W or ny>=GRID_H: return False
        if grid[ny][nx]!=0: return False
    return True

def any_moves():
    for p in pieces:
        if not p: continue
        for gy in range(GRID_H):
            for gx in range(GRID_W):
                if can_place(p,gx,gy): return True
    return False

def place(piece,gx,gy):
    global score, placing_piece, placing_coords, need_check_moves, last_move_time
    placing_piece, placing_coords = piece,(gx,gy)
    score += 10*len(piece.shape)
    need_check_moves=True
    last_move_time=time.time()

def finalize_place(piece,gx,gy):
    global placing_piece, placing_coords
    for x,y in piece.shape:
        nx,ny=gx+x,gy+y; grid[ny][nx]=piece.color
        spawn_particles(50+nx*TILE+TILE//2,50+ny*TILE+TILE//2,piece.color)
    placing_piece=placing_coords=None; check_lines()

def check_lines():
    global animating_cells, anim_timer
    full_rows=[i for i in range(GRID_H) if all(grid[i])]
    full_cols=[j for j in range(GRID_W) if all(grid[i][j] for i in range(GRID_H))]
    if full_rows or full_cols: animating_cells=[(full_rows,full_cols)]; anim_timer=20

def clear_lines(rows, cols):
    global score, highscore
    for r in rows:
        for j in range(GRID_W):
            if grid[r][j]!=0: grid[r][j]=0; clear_animations.append([r,j,20])
    for c in cols:
        for i in range(GRID_H):
            if grid[i][c]!=0: grid[i][c]=0; clear_animations.append([i,c,20])
    score += 50*len(rows)+50*len(cols)
    
    # Обновление рекорда
    if score > highscore:
        highscore = score
        save_highscore(highscore)

def reset_game():
    global grid,pieces,score,display_score,game_over,selected
    grid=[[0]*GRID_W for _ in range(GRID_H)]
    pieces=[Piece() for _ in range(3)]
    score=display_score=0
    game_over=False
    selected=None

def draw_button(text, x, y, w, h, color, text_color):
    # На Android увеличиваем область касания
    if ANDROID:
        touch_padding = 20
        touch_rect = pygame.Rect(x - touch_padding//2, y - touch_padding//2, w + touch_padding, h + touch_padding)
    else:
        touch_rect = pygame.Rect(x, y, w, h)
    
    mouse = pygame.mouse.get_pos()
    rect = pygame.Rect(x, y, w, h)
    
    # Используем touch_rect для определения касания
    if touch_rect.collidepoint(mouse):
        pygame.draw.rect(screen, (min(color[0]+30,255), min(color[1]+30,255), min(color[2]+30,255)), rect, border_radius=10)
    else:
        pygame.draw.rect(screen, color, rect, border_radius=10)
    
    text_surf = small_font.render(text, 1, text_color)
    text_rect = text_surf.get_rect(center=rect.center)
    screen.blit(text_surf, text_rect)
    
    return touch_rect

def draw_pause_menu():
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))
    
    # Заголовок
    pause_text = big_font.render("ПАУЗА", 1, (255, 255, 255))
    screen.blit(pause_text, (W//2 - pause_text.get_width()//2, H//2 - 100))
    
    # Кнопки
    resume_btn = pygame.Rect(W//2 - 100, H//2 - 30, 200, 50)
    menu_btn = pygame.Rect(W//2 - 100, H//2 + 40, 200, 50)
    
    pygame.draw.rect(screen, (50, 150, 50), resume_btn, border_radius=10)
    pygame.draw.rect(screen, (150, 50, 50), menu_btn, border_radius=10)
    
    resume_text = small_font.render("Продолжить", 1, (255, 255, 255))
    menu_text = small_font.render("В меню", 1, (255, 255, 255))
    
    screen.blit(resume_text, (resume_btn.centerx - resume_text.get_width()//2, resume_btn.centery - resume_text.get_height()//2))
    screen.blit(menu_text, (menu_btn.centerx - menu_text.get_width()//2, menu_btn.centery - menu_text.get_height()//2))
    
    return resume_btn, menu_btn

# Переменные для админ-панели
admin_password = ""
password_input_active = False
admin_authenticated = False
temp_score_input = ""

# ============= ДОБАВЛЕНО ДЛЯ ANDROID: Обработка кнопки "Назад" =============
def handle_android_back():
    global game_state
    if game_state == GAME:
        game_state = PAUSE
        return True
    elif game_state == PAUSE:
        game_state = GAME
        return True
    elif game_state == SETTINGS:
        game_state = MENU
        return True
    elif game_state == ADMIN_PANEL:
        if admin_authenticated:
            admin_authenticated = False
        else:
            game_state = SETTINGS
        return True
    elif game_state == MENU:
        # Выход из приложения
        save_highscore(highscore)
        pygame.quit()
        sys.exit()
    return False
# ============================================================================

while True:
    screen.fill(themes[theme_idx]["bg"])
    
    # Обработка событий
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            save_highscore(highscore)
            pygame.quit()
            sys.exit()
        
        # ============= ДОБАВЛЕНО ДЛЯ ANDROID: Обработка кнопки "Назад" =============
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_AC_BACK:  # Кнопка "Назад" на Android
                if not handle_android_back():
                    # Если не обработано, выходим
                    save_highscore(highscore)
                    pygame.quit()
                    sys.exit()
        # ============================================================================
            
        if e.type == pygame.KEYDOWN:
            if password_input_active:
                if e.key == pygame.K_RETURN:
                    if admin_password == "KernelScripts":
                        admin_authenticated = True
                    password_input_active = False
                    admin_password = ""
                elif e.key == pygame.K_BACKSPACE:
                    admin_password = admin_password[:-1]
                else:
                    admin_password += e.unicode
            elif game_state == ADMIN_PANEL and admin_authenticated:
                if e.key == pygame.K_RETURN:
                    try:
                        new_score = int(temp_score_input)
                        score = new_score
                        if score > highscore:
                            highscore = score
                            save_highscore(highscore)
                        temp_score_input = ""
                    except:
                        pass
                elif e.key == pygame.K_BACKSPACE:
                    temp_score_input = temp_score_input[:-1]
                else:
                    if e.unicode.isdigit():
                        temp_score_input += e.unicode
        
        # ============= ДОБАВЛЕНО ДЛЯ ANDROID: Обработка касаний =============
        if e.type == pygame.MOUSEBUTTONDOWN or (ANDROID and e.type == pygame.FINGERDOWN):
            if ANDROID and e.type == pygame.FINGERDOWN:
                # Преобразуем координаты касания в пиксели
                mouse_pos = (int(e.x * W), int(e.y * H))
            else:
                mouse_pos = e.pos
        else:
            mouse_pos = None
            
        if e.type == pygame.MOUSEBUTTONUP or (ANDROID and e.type == pygame.FINGERUP):
            if ANDROID and e.type == pygame.FINGERUP:
                mouse_pos_up = (int(e.x * W), int(e.y * H))
            else:
                mouse_pos_up = e.pos
        # ====================================================================
        
        if e.type == pygame.MOUSEBUTTONDOWN or (ANDROID and e.type == pygame.FINGERDOWN):
            # Используем mouse_pos для координат
            if ANDROID:
                if e.type == pygame.FINGERDOWN:
                    mouse_pos = (int(e.x * W), int(e.y * H))
                else:
                    mouse_pos = e.pos
            else:
                mouse_pos = e.pos
            
            if game_state == MENU:
                # Кнопки в меню
                play_btn = pygame.Rect(W//2 - 100, 250, 200, 50)
                settings_btn = pygame.Rect(W//2 - 100, 320, 200, 50)
                quit_btn = pygame.Rect(W//2 - 100, 390, 200, 50)
                
                if play_btn.collidepoint(mouse_pos):
                    game_state = GAME
                    reset_game()
                elif settings_btn.collidepoint(mouse_pos):
                    game_state = SETTINGS
                    admin_authenticated = False
                elif quit_btn.collidepoint(mouse_pos):
                    save_highscore(highscore)
                    pygame.quit()
                    sys.exit()
                    
            elif game_state == SETTINGS:
                # Кнопки в настройках
                theme_left = pygame.Rect(150, 190, 40, 40)
                theme_right = pygame.Rect(310, 190, 40, 40)
                admin_btn = pygame.Rect(W//2 - 100, 280, 200, 50)
                back_btn = pygame.Rect(W//2 - 100, 550, 200, 50)
                
                if theme_left.collidepoint(mouse_pos):
                    theme_idx = (theme_idx - 1) % len(themes)
                elif theme_right.collidepoint(mouse_pos):
                    theme_idx = (theme_idx + 1) % len(themes)
                elif admin_btn.collidepoint(mouse_pos):
                    game_state = ADMIN_PANEL
                    password_input_active = True
                elif back_btn.collidepoint(mouse_pos):
                    game_state = MENU
                    
            elif game_state == ADMIN_PANEL:
                if not admin_authenticated:
                    back_btn = pygame.Rect(W//2 - 100, 350, 200, 50)
                    if back_btn.collidepoint(mouse_pos):
                        game_state = SETTINGS
                        password_input_active = False
                        admin_password = ""
                else:
                    apply_btn = pygame.Rect(270, 330, 150, 40)
                    back_btn = pygame.Rect(W//2 - 100, 550, 200, 50)
                    
                    if apply_btn.collidepoint(mouse_pos) and temp_score_input:
                        try:
                            new_score = int(temp_score_input)
                            score = new_score
                            if score > highscore:
                                highscore = score
                                save_highscore(highscore)
                            temp_score_input = ""
                        except:
                            pass
                    elif back_btn.collidepoint(mouse_pos):
                        game_state = SETTINGS
                        admin_authenticated = False
                        temp_score_input = ""
            
            elif game_state == GAME and not game_over:
                # Проверяем, не нажата ли кнопка паузы
                pause_btn = pygame.Rect(W - 60, 10, 40, 40)
                if pause_btn.collidepoint(mouse_pos):
                    game_state = PAUSE
                else:
                    # Проверяем, нажат ли пазл
                    for i, p in enumerate(pieces):
                        if p:
                            rect = pygame.Rect(60 + i*130, 550, 90, 90)
                            if rect.collidepoint(mouse_pos):
                                selected = i
                                break
            
            elif game_state == GAME and game_over:
                # Кнопка "Начать заново" при game over
                restart_btn = pygame.Rect(W//2-80, H//2+40, 160, 50)
                if restart_btn.collidepoint(mouse_pos):
                    reset_game()
            
            elif game_state == PAUSE:
                resume_btn, menu_btn = draw_pause_menu()
                if resume_btn.collidepoint(mouse_pos):
                    game_state = GAME
                elif menu_btn.collidepoint(mouse_pos):
                    game_state = MENU
                    reset_game()
        
        if e.type == pygame.MOUSEBUTTONUP or (ANDROID and e.type == pygame.FINGERUP):
            if ANDROID:
                if e.type == pygame.FINGERUP:
                    mouse_pos_up = (int(e.x * W), int(e.y * H))
                else:
                    mouse_pos_up = e.pos
            else:
                mouse_pos_up = e.pos
            
            if game_state == GAME and selected is not None and not game_over:
                if pieces[selected]:
                    mx, my = mouse_pos_up
                    gx, gy = (mx-50)//TILE, (my-50)//TILE
                    
                    # Проверяем, не отпустили ли мы пазл над панелью с пазлами
                    if 60 <= mx <= 60 + 3*130 + 90 and 550 <= my <= 640:
                        # Отпустили над панелью - ничего не делаем
                        pass
                    elif 0 <= gx < GRID_W and 0 <= gy < GRID_H and can_place(pieces[selected], gx, gy):
                        place(pieces[selected], gx, gy)
                        pieces[selected] = None
                        
                        # Проверяем, все ли пазлы использованы
                        if all(p is None for p in pieces):
                            pieces = [Piece() for _ in range(3)]
                            need_check_moves = True
                    
                    selected = None
    
    # Отрисовка в зависимости от состояния (ваш существующий код)
    if game_state == MENU:
        # Главное меню
        title = big_font.render("BLOCK PUZZLE", 1, (255, 255, 255))
        screen.blit(title, (W//2 - title.get_width()//2, 100))
        
        # Кнопки меню
        draw_button("Играть", W//2 - 100, 250, 200, 50, (50, 150, 50), (255, 255, 255))
        draw_button("Настройки", W//2 - 100, 320, 200, 50, (100, 100, 100), (255, 255, 255))
        draw_button("Выход", W//2 - 100, 390, 200, 50, (150, 50, 50), (255, 255, 255))
        
        # Рекорд
        hs_text = small_font.render(f"Рекорд: {highscore}", 1, (255, 255, 100))
        screen.blit(hs_text, (W//2 - hs_text.get_width()//2, 500))
            
    elif game_state == SETTINGS:
        # Настройки
        title = big_font.render("НАСТРОЙКИ", 1, (255, 255, 255))
        screen.blit(title, (W//2 - title.get_width()//2, 50))
        
        # Тема
        theme_text = small_font.render(f"Тема {theme_idx + 1}/4", 1, (255, 255, 255))
        screen.blit(theme_text, (W//2 - theme_text.get_width()//2, 150))
        
        draw_button("<", 150, 190, 40, 40, (100, 100, 100), (255, 255, 255))
        draw_button(">", 310, 190, 40, 40, (100, 100, 100), (255, 255, 255))
        
        # Кнопка админ-панели
        draw_button("Админ панель", W//2 - 100, 280, 200, 50, (150, 50, 150), (255, 255, 255))
        draw_button("Назад", W//2 - 100, 550, 200, 50, (100, 100, 100), (255, 255, 255))
        
        # Текст by KernelScripts
        credits = small_font.render("by KernelScripts", 1, (150, 150, 150))
        screen.blit(credits, (W//2 - credits.get_width()//2, 350))
            
    elif game_state == ADMIN_PANEL:
        # Админ-панель
        if not admin_authenticated:
            # Ввод пароля
            title = big_font.render("АДМИН ПАНЕЛЬ", 1, (255, 255, 255))
            screen.blit(title, (W//2 - title.get_width()//2, 100))
            
            pass_text = small_font.render("Введите пароль:", 1, (255, 255, 255))
            screen.blit(pass_text, (W//2 - pass_text.get_width()//2, 200))
            
            # Поле ввода пароля
            pass_rect = pygame.Rect(W//2 - 100, 250, 200, 40)
            pygame.draw.rect(screen, (100, 100, 100), pass_rect, border_radius=5)
            pygame.draw.rect(screen, (200, 200, 200), pass_rect, 2, border_radius=5)
            
            # Отображаем звездочки вместо символов
            stars = "*" * len(admin_password)
            pass_display = small_font.render(stars, 1, (255, 255, 255))
            screen.blit(pass_display, (pass_rect.centerx - pass_display.get_width()//2, pass_rect.centery - pass_display.get_height()//2))
            
            draw_button("Назад", W//2 - 100, 350, 200, 50, (100, 100, 100), (255, 255, 255))
        else:
            # Панель администратора
            title = big_font.render("АДМИН ПАНЕЛЬ", 1, (255, 255, 255))
            screen.blit(title, (W//2 - title.get_width()//2, 50))
            
            # Текущий счет и рекорд
            score_text = small_font.render(f"Текущий счет: {score}", 1, (255, 255, 255))
            screen.blit(score_text, (50, 150))
            
            hs_text = small_font.render(f"Рекорд: {highscore}", 1, (255, 255, 100))
            screen.blit(hs_text, (50, 200))
            
            # Изменение счета
            set_score_text = small_font.render("Установить счет:", 1, (255, 255, 255))
            screen.blit(set_score_text, (50, 280))
            
            # Поле ввода
            input_rect = pygame.Rect(50, 330, 200, 40)
            pygame.draw.rect(screen, (100, 100, 100), input_rect, border_radius=5)
            pygame.draw.rect(screen, (200, 200, 200), input_rect, 2, border_radius=5)
            
            input_display = small_font.render(temp_score_input, 1, (255, 255, 255))
            screen.blit(input_display, (input_rect.x + 10, input_rect.centery - input_display.get_height()//2))
            
            draw_button("Применить", 270, 330, 150, 40, (50, 150, 50), (255, 255, 255))
            draw_button("Назад", W//2 - 100, 550, 200, 50, (100, 100, 100), (255, 255, 255))
    
    elif game_state == GAME:
        # Игровой процесс
        for y in range(GRID_H):
            for x in range(GRID_W):
                rect=(50+x*TILE,50+y*TILE,TILE-2,TILE-2)
                pygame.draw.rect(screen,themes[theme_idx]["grid"],rect,border_radius=4)
                if grid[y][x]:
                    col=grid[y][x]
                    s=pygame.Surface((TILE-2,TILE-2),pygame.SRCALPHA)
                    s.fill((*col,255)); screen.blit(s,(50+x*TILE,50+y*TILE))

        for i,p in enumerate(pieces):
            if p and i!=selected: p.draw(screen,60+i*130,550,30)

        # Отрисовка полупрозрачной фигуры при наведении на сетку
        if selected is not None and pieces[selected]:
            # Получаем позицию мыши/касания
            if ANDROID:
                # На Android используем последнюю позицию касания
                mx, my = pygame.mouse.get_pos()
            else:
                mx, my = pygame.mouse.get_pos()
            
            gx, gy = (mx-50)//TILE, (my-50)//TILE
            
            # Проверяем, находится ли мышь над игровым полем
            if 0 <= gx < GRID_W and 0 <= gy < GRID_H:
                if can_place(pieces[selected], gx, gy):
                    # Рисуем полупрозрачную фигуру зеленого оттенка (можно поставить)
                    for x,y in pieces[selected].shape:
                        nx, ny = gx+x, gy+y
                        if 0 <= nx < GRID_W and 0 <= ny < GRID_H:
                            rect = (50+nx*TILE, 50+ny*TILE, TILE-2, TILE-2)
                            g = pygame.Surface((TILE-2, TILE-2), pygame.SRCALPHA)
                            # Зеленоватый полупрозрачный цвет для указания возможности установки
                            g.fill((*pieces[selected].color, 150))
                            screen.blit(g, rect[:2])
                else:
                    # Рисуем красноватую полупрозрачную фигуру (нельзя поставить)
                    for x,y in pieces[selected].shape:
                        nx, ny = gx+x, gy+y
                        if 0 <= nx < GRID_W and 0 <= ny < GRID_H:
                            rect = (50+nx*TILE, 50+ny*TILE, TILE-2, TILE-2)
                            g = pygame.Surface((TILE-2, TILE-2), pygame.SRCALPHA)
                            # Красноватый полупрозрачный цвет для указания невозможности установки
                            g.fill((255, 100, 100, 150))
                            screen.blit(g, rect[:2])
            
            # Рисуем пазл, следующий за мышью
            pieces[selected].draw(screen, mx-20, my-20, 30)

        if placing_piece and placing_coords:
            gx,gy=placing_coords; placing_piece.anim_progress-=0.15
            if placing_piece.anim_progress<=0: finalize_place(placing_piece,gx,gy)
            else:
                k=placing_piece.anim_progress
                for x,y in placing_piece.shape:
                    nx,ny=gx+x,gy+y
                    rect=(50+nx*TILE,50+ny*TILE-int(TILE*k),TILE-2,TILE-2)
                    pygame.draw.rect(screen,placing_piece.color,rect,border_radius=6)

        for c in clear_animations[:]:
            i,j,t=c
            px,py=50+j*TILE,50+i*TILE; size=int((TILE-2)*(t/20))
            s=pygame.Surface((size,size),pygame.SRCALPHA)
            s.fill((255,255,255,int(200*(t/20))))
            screen.blit(s,(px+(TILE-2-size)//2,py+(TILE-2-size)//2))
            c[2]-=1
            if c[2]<=0: clear_animations.remove(c)

        if animating_cells:
            anim_timer-=1
            if anim_timer<=0:
                rows,cols=animating_cells.pop(0); clear_lines(rows,cols)

        if need_check_moves and last_move_time and time.time()-last_move_time>=1:
            if not any_moves(): game_over=True
            need_check_moves=False

        update_particles(); draw_particles(screen)

        if display_score<score:
            display_score += max(1,(score-display_score)//10)
        sc=font.render(f"Score: {display_score}",1,(255,255,255))
        screen.blit(sc,(W//2-sc.get_width()//2,10))
        
        # Кнопка паузы
        pause_btn = pygame.Rect(W - 60, 10, 40, 40)
        pygame.draw.rect(screen, (100, 100, 100), pause_btn, border_radius=5)
        pygame.draw.rect(screen, (200, 200, 200), pause_btn, 2, border_radius=5)
        
        # Символ паузы (две вертикальные линии)
        pygame.draw.line(screen, (255, 255, 255), (W - 45, 20), (W - 45, 40), 3)
        pygame.draw.line(screen, (255, 255, 255), (W - 35, 20), (W - 35, 40), 3)

        if game_over:
            overlay=pygame.Surface((W,H),pygame.SRCALPHA); overlay.fill((0,0,0,180)); screen.blit(overlay,(0,0))
            txt=font.render("Вы проиграли",1,(255,255,255))
            screen.blit(txt,(W//2-txt.get_width()//2,H//2-40))
            btn=pygame.Rect(W//2-80,H//2+40,160,50)
            pygame.draw.rect(screen,(200,50,50),btn,border_radius=10)
            cap=small_font.render("Начать заново",1,(255,255,255))
            screen.blit(cap,(btn.centerx-cap.get_width()//2,btn.centery-cap.get_height()//2))
    
    elif game_state == PAUSE:
        # Отрисовываем игру на заднем плане
        for y in range(GRID_H):
            for x in range(GRID_W):
                rect=(50+x*TILE,50+y*TILE,TILE-2,TILE-2)
                pygame.draw.rect(screen,themes[theme_idx]["grid"],rect,border_radius=4)
                if grid[y][x]:
                    col=grid[y][x]
                    s=pygame.Surface((TILE-2,TILE-2),pygame.SRCALPHA)
                    s.fill((*col,255)); screen.blit(s,(50+x*TILE,50+y*TILE))
        
        # Рисуем меню паузы поверх
        draw_pause_menu()

    pygame.display.flip()
    clock.tick(60)