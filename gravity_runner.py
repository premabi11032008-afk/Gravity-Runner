import random
import tkinter as tk
import math
import time

# =========================
# PHYSICS & MOTION SETTINGS
# =========================

GRAVITY = 9.8
INITIAL_VELOCITY = 10

last=time.time()
SUB_STEPS = 5

H_ACCEL = 40
MAX_VX  = 15

MAX_SPEED = 8
MAX_UP    = 150
MAX_DOWN  = 150

WIND_DRAG = 0
STEP_FAST=10e-4
STEP=10e-5/2.2

# Energy loss on collisions
FRICTION_FACTOR = 0.9   # horizontal damping
RESTITUTION     = 0.7   # vertical bounce (e)

# =========================
# PLAYER / BALL INITIAL STATE
# =========================

START_X = 600
START_Y = 200

TOTAL_JUMP_COUNT = 2
JUMP_HEIGHT      = 70

single_jump_count_flag = True
jump_count=2
jump_flag  = False
fall_flag  = False

# =========================
# WORLD & LEVEL SETTINGS
# =========================

WORLD_SPEED = 3

last_platform_x = START_X
last_platform_y = START_Y + 100

# =========================
# BULLET / OBSTACLE SETTINGS
# =========================

BULLET_THICKNESS = 4
BULLET_LENGTH   = 5
MAX_BULLETS_ON_SCREEN=40

# =========================
# INPUT STATE
# =========================

key_left  = False
key_right = False

# =========================
# GAME RUNTIME OBJECTS
# =========================

game = None
ball = None
pause_overlay=None
pause_text=None

speed_lines = []

start_label    = None
start_text     = None
jump_label     = None
velocity_label = None
world_speed_label = None

# =========================
# TKINTER AFTER() HANDLES
# =========================

update_after_id = None
ground_after_id = None
bullet_after_id = None

# ===========================
# GAME STARTED AND ENDED FLAG
# ===========================

game_over=False
game_started=False

# =============================
# PARALLAX LAYERS INTIALIZATION
# =============================

parallax_layers = {
    "far": [],
    "mid": [],
    "near": []}

PARALLAX_SPEED = {
    "far": 0.15,
    "mid": 0.35,
    "near": 0.6}


def bullet(x, y):
    h = BULLET_THICKNESS
    r = h / 2

    body = Canvas.create_rectangle(
        x - (BULLET_LENGTH/2), y - r,
        x+(BULLET_LENGTH/2), y + r,
        fill="#B8910E", outline="")

    head = Canvas.create_oval(
        x-BULLET_LENGTH, y -r,
        x , y + r-1,
        fill="#B8910E", outline="")

    return [body, head]

def create_cloud(x, y, r):
    x1=Canvas.create_oval(
        x - r, y - r,
        x + r, y + r,
        fill="#4a4f7c", outline="")

    x2=Canvas.create_oval(
        x - r*1.5, y - r*0.2,
        x - r*0.2, y + r*0.9,
        fill="#4a4f7c", outline="")

    x3=Canvas.create_oval(
        x + r*0.2, y - r*0.2,
        x + r*1.5, y + r*0.9,
        fill="#4a4f7c", outline="")
    
    return [x1,x2,x3]

def init_parallax():
    for i in range(20):
        x = random.randint(0, 1000)
        y = random.randint(0, 600)
        r = random.randint(1, 2)
        star = Canvas.create_oval(
            x-r, y-r, x+r, y+r,
            fill="#cccccc", outline=""
        )
        Canvas.itemconfig(star, fill="#e0e0ff")
        if random.random() < 0.3:
            Canvas.create_oval(x-3, y-3, x+3, y+3, outline="#444466")
        parallax_layers["far"].append(star)

    for i in range(8):
        clouds=create_cloud(random.randint(0, 1000),random.randint(50, 400),random.randint(10,100))
        parallax_layers["mid"].extend(clouds)

    # NEAR layer – foreground fog / hills
    for i in range(4):
        x1 = random.randint(-200, 800)
        width = random.randint(400, 800)

        hill = Canvas.create_oval(
            x1, 350,
            x1 + width, 700,
            fill="#2a2a2a",
            outline=""
        )

        parallax_layers["near"].append(hill)

def move_parallax():
    for layer, objs in parallax_layers.items():
        speed = WORLD_SPEED * PARALLAX_SPEED[layer]
        for obj in objs:
            Canvas.move(obj, -speed, 0)
            x1, y1, x2, y2 = Canvas.coords(obj)
            if x2 < 0:
                Canvas.move(obj, 1000 + (x2-x1), 0)

def spawn_dust(x, y):
    for _ in range(8):
        dx = random.uniform(-1.5, 1.5)
        dy = random.uniform(-3, -1)
        life = random.randint(8, 14)

        p = Canvas.create_oval(
            x-2, y-2, x+2, y+2,
            fill="#bbbbbb", outline="")

        def animate(p=p, dx=dx, dy=dy, life=life):
            if life <= 0:
                Canvas.delete(p)
                return
            Canvas.move(p, dx, dy)
            Canvas.after(30, animate, p, dx*0.9, dy+0.4, life-1)

        animate()

class Ball:
    def __init__(self, x: int, y: int, velocity=(0,0), colour: str="#C21124", radius: int=10, trail_lenght: int=0, tracking: bool=False):
        self.x = x
        self.y = y
        self.color = colour
        self.radius = radius
        self.vx, self.vy = velocity
        self.trail_length = trail_lenght
        self.trail_ids = [] 
        self.tracking = tracking
    
        self.id = Canvas.create_oval(
                self.x-self.radius, self.y-self.radius,
                self.x+self.radius, self.y+self.radius,
                fill="#e63946",
                outline="#ffb703",
                width=2)
        
class Game:
    def __init__(self):
        self.grounds=[]
        self.bullets=[]
        self.paused=False
        self.cur_speed=3

    def toggle_pause(self):
        global  pause_overlay, pause_text

        if game_over or not game_started:
            return

        self.paused = not self.paused

        if self.paused:
            pause_overlay = Canvas.create_rectangle(
                0, 0, 1000, 600,
                fill="black",
                stipple="gray50",
                outline=""
            )

            pause_text = Canvas.create_text(
                500, 300,
                text="PAUSED\n\nEsc - Resume\nR - Restart",
                font=("Consolas", 36, "bold"),
                fill="#ffffff",
                justify="center"
            )

        else:
            Canvas.delete(pause_overlay)
            Canvas.delete(pause_text)

    def move_math(self, vx, vy):
        self.ball.x += vx
        self.ball.y += vy

    def update_visuals(self):
        global velocity_label,STEP_FAST,WORLD_SPEED,world_speed_label,WIND_DRAG

        move_parallax()
        world_speed_label.config(text=f"World Speed: {WORLD_SPEED:.3f} m/s")
        velocity_label.config(text=f"Velocity: ({self.ball.vx:.2f}, {self.ball.vy:.2f}) m/s")
        jump_label.config(text=f"Total jumps Left:{jump_count}")

        if game_started:
            self.cur_speed += STEP_FAST
            WORLD_SPEED = min(MAX_SPEED, self.cur_speed)
            STEP_FAST += STEP
        else:
            WORLD_SPEED = 0

        should_be_deleted_grounds=[]

        if WORLD_SPEED > 5:
            WIND_DRAG+=10e-4
            for _ in range(2):
                y = random.randint(0, 600)
                line = Canvas.create_line(
                    1000, y,
                    1000 + random.randint(20, 60), y,
                    fill="#555555",width=2)
                speed_lines.append(line)

        for line in speed_lines[:]:
            Canvas.move(line, -WORLD_SPEED*3, 0)
            if Canvas.coords(line)[2] < 0:
                Canvas.delete(line)
                speed_lines.remove(line)

        for ground_index in range(len(self.grounds)):
            ground_coords=Canvas.bbox(self.grounds[ground_index])
            Canvas.move(self.grounds[ground_index],-WORLD_SPEED,0)

            if ground_coords[2]<0:
                should_be_deleted_grounds.append(ground_index)

        for ground_index in reversed(should_be_deleted_grounds):
            Canvas.delete(self.grounds[ground_index])
            self.grounds.pop(ground_index)

        should_be_deleted_bullets=[]

        for bullet_index in range(len(self.bullets)):
            Canvas.move(self.bullets[bullet_index], -WORLD_SPEED, 0)
            bullet_hitbox=Canvas.bbox(self.bullets[bullet_index])
            if bullet_hitbox[2]<0:
                should_be_deleted_bullets.append(bullet_index)

        for bullet_index in reversed(should_be_deleted_bullets):
            Canvas.delete(self.bullets[bullet_index])
            self.bullets.pop(bullet_index)

        # main ball
        Canvas.move(self.ball.id,self.ball.x,self.ball.y)
        self.ball.trail_ids.append((self.ball.x, self.ball.y))

        if len(self.ball.trail_ids) > self.ball.trail_length:
            self.ball.trail_ids.pop(0)

        for dot in getattr(self.ball, "trail_drawings", []):
            Canvas.delete(dot)

        self.ball.trail_drawings = []

        for i, (tx, ty) in enumerate(self.ball.trail_ids):
            scale = (i + 1) / len(self.ball.trail_ids)
            r = max(1, int(self.ball.radius * scale))

            dot = Canvas.create_oval(
                tx - r, ty - r,
                tx + r, ty + r,
                fill="#e63946",outline="")
            self.ball.trail_drawings.append(dot)

        if self.ball.tracking:
            Canvas.create_oval(
                self.ball.x-1, self.ball.y-1,
                self.ball.x+1, self.ball.y+1,
                fill="black", outline="")

    def update(self):
        global jump_count,single_jump_count_flag,last

        now=time.time()
        DT=now-last
        last=now

        if jump_flag and jump_count and single_jump_count_flag:
            self.ball.vy=0
            self.ball.vy-=JUMP_HEIGHT
            jump_count-=1
            single_jump_count_flag=False
        
        if fall_flag:
            self.ball.vy+=5
        
        if key_left:
            self.ball.vx -= H_ACCEL * DT

        if key_right:
            self.ball.vx += H_ACCEL * DT


        self.ball.vx = max(-MAX_VX, min(MAX_VX, self.ball.vx))
        
        self.ball.vy += GRAVITY*DT 
        self.ball.vx -= WIND_DRAG*DT
        step_vx = self.ball.vx*DT / SUB_STEPS
        step_vy = self.ball.vy * DT / SUB_STEPS

        for _ in range(SUB_STEPS):
            if not game_over:
                self.move_math(step_vx, step_vy) 
                self.check_collisions(self.grounds)

        self.update_visuals()

    def game_over(self):
        global game_over

        game_over=True
        Canvas.create_text(
        500, 300,
        text="GAME OVER",
        font=("Consolas", 40, "bold"),
        fill="#ff5555")

        Canvas.create_text(
        500, 390,
        text="Press R to Restart",
        font=("Consolas", 20),
        fill="#ff5555")

    def check_collisions(self, grounds):
        global jump_count
        # Wall Collisions
        if self.ball.x + self.ball.radius > Canvas.winfo_width():
            self.ball.x = Canvas.winfo_width() - self.ball.radius
            self.ball.vx *= -RESTITUTION
            jump_count=TOTAL_JUMP_COUNT

        elif self.ball.x - self.ball.radius < 0:
            self.ball.x = self.ball.radius
            self.ball.vx *= -RESTITUTION
            jump_count=TOTAL_JUMP_COUNT

        if self.ball.y + self.ball.radius > Canvas.winfo_height():
            #self.y = Canvas.winfo_height() - self.radius
            #self.vx *= friction_factor
            #self.vy*=e
            #jump_count=TOTAL_JUMP_COUNT
            self.game_over()
            return
            
        elif self.ball.y - self.ball.radius < 0:
            self.ball.y = self.ball.radius
            self.ball.vy *= -RESTITUTION
            jump_count=TOTAL_JUMP_COUNT

        # Platform Collisions
        for g in grounds:
            gx1, gy1, gx2, gy2 = Canvas.coords(g)
            
            # Check if ball is inside the platform area
            if (self.ball.x + self.ball.radius > gx1 and self.ball.x - self.ball.radius < gx2 and
                self.ball.y + self.ball.radius > gy1 and self.ball.y - self.ball.radius < gy2):
                
                overlap_top = (self.ball.y + self.ball.radius) - gy1
                overlap_bottom = gy2 - (self.ball.y - self.ball.radius)
                overlap_left = (self.ball.x + self.ball.radius) - gx1
                overlap_right = gx2 - (self.ball.x - self.ball.radius)

                min_overlap = min(overlap_top, overlap_bottom, overlap_left, overlap_right)

                if min_overlap == overlap_top and self.ball.vy > 0:
                    self.ball.y = gy1 - self.ball.radius
                    spawn_dust(self.ball.x,gy1)
                    self.ball.vy *= -RESTITUTION
                    self.ball.vx *= FRICTION_FACTOR
                    jump_count=TOTAL_JUMP_COUNT

                elif min_overlap == overlap_bottom and self.ball.vy < 0:
                    self.ball.y = gy2 + self.ball.radius
                    self.ball.vy *= -RESTITUTION
                    jump_count=TOTAL_JUMP_COUNT

                elif min_overlap == overlap_left and self.ball.vx > 0:
                    self.ball.x = gx1 - self.ball.radius
                    self.ball.vx *= -RESTITUTION
                    jump_count=TOTAL_JUMP_COUNT

                elif min_overlap == overlap_right and self.ball.vx < 0:
                    self.ball.x = gx2 + self.ball.radius
                    self.ball.vx *= -RESTITUTION
                    jump_count=TOTAL_JUMP_COUNT

        for b in self.bullets:
            bx1,by1,bx2,by2=Canvas.coords(b)
            if (self.ball.x + self.ball.radius > bx1 and self.ball.x - self.ball.radius < bx2 and
                self.ball.y + self.ball.radius > by1 and self.ball.y - self.ball.radius < by2):
                self.game_over()


    def update_events(self):
        global update_after_id
        if not game_over :
            if not self.paused:
                self.update()
            update_after_id=root.after(12,lambda:self.update_events())

    def generate_bullet(self, game):
        global bullet_after_id
        if game_over:
            return

        if len(self.bullets) < MAX_BULLETS_ON_SCREEN:
            reaction_time = 0.35  
            spawn_x = self.ball.x + WORLD_SPEED * reaction_time + 200

            safe_low = self.ball.y + self.ball.radius + 15
            safe_high = self.ball.y - JUMP_HEIGHT * 0.5

            min_y = 30
            max_y = Canvas.winfo_height() - 50

            safe_low  = self.ball.y + self.ball.radius + 15
            safe_high = self.ball.y - JUMP_HEIGHT * 0.6

            valid_zones = []

            if safe_low < max_y:
                valid_zones.append((int(safe_low), max_y))

            if safe_high > min_y:
                valid_zones.append((min_y, int(safe_high)))

            if not valid_zones:
                return

            zone = random.choice(valid_zones)
            y_min, y_max = zone
            y = random.randint(y_min, y_max)
            if not self.paused:
                bullet_parts = bullet(spawn_x, y)
                self.bullets.extend(bullet_parts)

        delay = max(500, int(1200/ (WORLD_SPEED + 1)))
        bullet_after_id = root.after(delay, lambda: self.generate_bullet(game))


    def generate_ground(self,game:Game):
        global ground_after_id
        if not game_over:
            if not self.paused:
                game.grounds.extend(self.generate_random_grounds(1))
            ground_after_id=root.after(2500,lambda:self.generate_ground(game))

    def generate_random_grounds(self, n, canvas_height=600, x1_min=1200):
        global last_platform_x, last_platform_y, WORLD_SPEED

        grounds = []

        PLATFORM_HEIGHT = 20
        MIN_WIDTH = 100
        MAX_WIDTH = 220

        # --- PLAYER REACH LIMITS ---
        jump_v = JUMP_HEIGHT
        g = GRAVITY

        airtime = (2 * jump_v) / g
        max_gap_x = MAX_VX * airtime * 0.75   # safety margin

        max_up = min(MAX_UP, jump_v * 0.9)
        max_down = min(MAX_DOWN, jump_v * 1.2)

        for _ in range(n):
            # Horizontal gap (always reachable)
            gap_x = random.uniform(0.4 * max_gap_x, 0.8 * max_gap_x)
            x1 = last_platform_x + gap_x
            width = random.randint(MIN_WIDTH, MAX_WIDTH)
            x2 = x1 + width

            # Vertical position (clamped to reach)
            min_y = max(50, last_platform_y - max_up)
            max_y = min(canvas_height - PLATFORM_HEIGHT, last_platform_y + max_down)
            y1 = random.randint(int(min_y), int(max_y))
            y2 = y1 + PLATFORM_HEIGHT

            ground = Canvas.create_rectangle(
                x1, y1, x2, y2,
                fill=random.choice(["#3a3a3a", "#404040", "#363636"]),
                outline="#6b6b6b",
                width=2
            )

            grounds.append(ground)

            last_platform_x = x1
            last_platform_y = y1

        return grounds


    def pack_main_elementS(self):
        global Canvas,ball,start_label,start_text,jump_count

        jump_count=2
        angle=math.pi/3
        velocity=[INITIAL_VELOCITY*math.cos(angle),INITIAL_VELOCITY*math.sin(angle)]

        for i in range(600):
            color = f"#{20+i//6:02x}{20+i//6:02x}{40+i//3:02x}"
            Canvas.create_line(0, i, 1000, i, fill=color)

        Canvas.create_rectangle(
            0, 0, 1000, 600,
            outline="",
            fill="",
            stipple="gray25"
        )

        init_parallax()

        start_label=Canvas.create_text(
                    500, 300,
                    text="Press Any Key To Start",
                    font=("Consolas", 40, "bold"),
                    fill="#308C17")

        start_text=Canvas.create_text(
                    500, 390,
                    text="Use Left, Right Arrows for moving\nUse Space for Jump",
                    font=("Consolas", 20),
                    fill="#308C17")

        self.ball=Ball(START_X,START_Y,velocity=velocity,trail_lenght=5,tracking=0)

    def clear_world_state(self):
        global speed_lines, parallax_layers

        speed_lines.clear()
        self.grounds.clear()
        self.bullets.clear()
        for layer in parallax_layers:
            parallax_layers[layer].clear()

def start_sim(event):
    global game_started,key_left,key_right,game_over
    global jump_flag,fall_flag
    global last_platform_x, last_platform_y
    global WORLD_SPEED, WIND_DRAG, STEP_FAST
    global game

    if not game_started:
        game.update_events()
        root.after(1000,lambda:game.generate_ground(game))
        root.after(1500,lambda:game.generate_bullet(game))
        game_started=True
        Canvas.delete(start_label)
        Canvas.delete(start_text)
        Canvas.update()

    if event.keysym=="Left":
        key_left=True
    
    if event.keysym=="Right":
        key_right=True
    
    if event.keysym=="space":
        jump_flag=True
    
    if event.keysym=="Down":
        fall_flag=True

    if event.keysym=="r":
        if (not game_over) and not game.paused:
            return  

        Canvas.delete("all")
        game.clear_world_state()

        game_over = False
        game_started = False
        game.cur_speed=3

        last_platform_y = START_Y + 100
        last_platform_x = START_X
        WORLD_SPEED = 3
        WIND_DRAG = 0
        STEP_FAST = 10e-5

        for id in (bullet_after_id,update_after_id,ground_after_id):
            root.after_cancel(id)

        game.pack_main_elementS()

def handle_key_release(event):
    global key_left,key_right,jump_flag
    global fall_flag,single_jump_count_flag,fall_flag

    if event.keysym=="Right":
        key_right=False
    
    if event.keysym=="Left":
        key_left=False

    if event.keysym=="space":
        jump_flag=False                                                                 
        single_jump_count_flag=True

    if event.keysym=="Down":
        fall_flag=False

    if event.keysym=="Escape":
        game.toggle_pause()

if __name__=="__main__":

    root=tk.Tk()

    root.title("Gravity Runner")
    root.geometry("1200x800")
    root.configure(bg="#1e1e1e")

    Canvas = tk.Canvas(root,width=1000,height=600,bg="#2b2b2b",highlightthickness=0)
    Canvas.pack(pady=20)

    for i in range(600):
        color = f"#{20+i//6:02x}{20+i//6:02x}{40+i//3:02x}"
        Canvas.create_line(0, i, 1000, i, fill=color)

    Canvas.create_rectangle(
        0, 0, 1000, 600,
        outline="",
        fill="",
        stipple="gray25"
    )

    hud = tk.Frame(root, bg="#1e1e1e")
    hud.pack(fill="x", padx=20)

    label_style = {
        "font": ("Consolas", 13),
        "fg": "#e6e6e6",
        "bg": "#1e1e1e"
    }

    velocity_label = tk.Label(hud, **label_style)
    velocity_label.pack(side="left", padx=15)

    jump_label = tk.Label(hud, **label_style)
    jump_label.pack(side="left", padx=15)

    world_speed_label = tk.Label(hud, **label_style)
    world_speed_label.pack(side="right", padx=15)

    game=Game()
    game.pack_main_elementS()

    root.bind("<KeyPress>",start_sim)
    root.bind("<KeyRelease>",handle_key_release)

    root.mainloop()