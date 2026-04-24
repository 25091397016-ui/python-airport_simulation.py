"""
╔══════════════════════════════════════════════════════════╗
║   KASUS 5: Simulasi Loket Tiket Bandara                  ║
║   Struktur Data & Algoritma — Queue                      ║
╚══════════════════════════════════════════════════════════╝

Kontrol:
  [+] / [-]   Tambah / kurangi jumlah loket aktif
  [←] / [→]   Perlambat / percepat simulasi
  [SPACE]     Pause / Resume
  [R]         Reset simulasi
  [ESC]       Keluar
"""

import pygame
import sys
import math
import random
from collections import deque

pygame.init()
pygame.display.set_caption("✈  Simulasi Loket Tiket Bandara — Queue")

# ─── Layar ────────────────────────────────────────────────
W, H = 1200, 720
screen = pygame.display.set_mode((W, H))
clock  = pygame.time.Clock()
FPS    = 60

# ─── Warna ────────────────────────────────────────────────
C = {
    "bg":       (8,  14,  28),
    "panel":    (16, 24,  48),
    "panel2":   (22, 34,  62),
    "border":   (40, 60, 100),
    "accent":   (56, 189, 248),   # biru langit
    "green":    (52, 211, 153),
    "red":      (248, 113, 113),
    "gold":     (251, 191,  36),
    "purple":   (167, 139, 250),
    "orange":   (251, 146,  60),
    "gray":     ( 71,  85, 105),
    "white":    (226, 232, 240),
    "dark":     (  5,  8,  18),
    "teal":     ( 20, 184, 166),
    "runway":   ( 30,  42,  68),
}

# ─── Font ─────────────────────────────────────────────────
try:
    F_TITLE = pygame.font.SysFont("consolas",  28, bold=True)
    F_MED   = pygame.font.SysFont("consolas",  18, bold=True)
    F_SM    = pygame.font.SysFont("consolas",  14)
    F_TINY  = pygame.font.SysFont("consolas",  12)
    F_HUGE  = pygame.font.SysFont("consolas",  42, bold=True)
except:
    F_TITLE = pygame.font.SysFont(None, 28, bold=True)
    F_MED   = pygame.font.SysFont(None, 18, bold=True)
    F_SM    = pygame.font.SysFont(None, 14)
    F_TINY  = pygame.font.SysFont(None, 12)
    F_HUGE  = pygame.font.SysFont(None, 42, bold=True)

# ─── Helper ───────────────────────────────────────────────
def txt(surf, msg, x, y, font=F_SM, color=None, center=False, right=False):
    color = color or C["white"]
    s = font.render(str(msg), True, color)
    r = s.get_rect()
    if center: r.center = (x, y)
    elif right: r.right = x; r.top = y
    else:       r.topleft = (x, y)
    surf.blit(s, r)

def rrect(surf, rect, color, radius=10, border_w=0, border_c=None, alpha=255):
    if alpha < 255:
        s = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        pygame.draw.rect(s, (*color, alpha), (0, 0, rect[2], rect[3]), border_radius=radius)
        surf.blit(s, (rect[0], rect[1]))
    else:
        pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border_w and border_c:
        pygame.draw.rect(surf, border_c, rect, border_w, border_radius=radius)

def lerp(a, b, t):
    return a + (b - a) * t

def arrow(surf, x1, y1, x2, y2, color, w=2):
    pygame.draw.line(surf, color, (x1, y1), (x2, y2), w)
    ang = math.atan2(y2-y1, x2-x1)
    for da in (2.6, -2.6):
        ex = x2 - 10*math.cos(ang+da)
        ey = y2 - 10*math.sin(ang+da)
        pygame.draw.line(surf, color, (x2,y2), (int(ex),int(ey)), w)

# ─── Partikel ────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        ang = random.uniform(0, math.pi*2)
        spd = random.uniform(1, 4)
        self.x  = x
        self.y  = y
        self.vx = math.cos(ang)*spd
        self.vy = math.sin(ang)*spd - 2
        self.life = random.randint(20, 50)
        self.max_life = self.life
        self.color = color
        self.r = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.15
        self.life -= 1

    def draw(self, surf):
        t = self.life / self.max_life
        r = int(self.r * t)
        if r < 1: return
        a = int(220 * t)
        s = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, a), (r,r), r)
        surf.blit(s, (int(self.x)-r, int(self.y)-r))

# ─── Penumpang (animasi visual) ───────────────────────────
class Passenger:
    NAMES = ["Andi","Budi","Citra","Dedi","Eka","Fani","Gery","Hani",
             "Irma","Joko","Kiki","Lina","Mira","Niko","Ona","Pita",
             "Qori","Rudi","Sari","Tono","Una","Vino","Wati","Xena",
             "Yogi","Zara","Ayu","Bayu","Caca","Dino"]
    COLORS = [C["accent"], C["green"], C["gold"], C["purple"],
              C["orange"], C["teal"], C["red"]]

    _counter = 0

    def __init__(self, arrive_tick):
        Passenger._counter += 1
        self.id          = Passenger._counter
        self.name        = self.NAMES[(self.id-1) % len(self.NAMES)]
        self.color       = self.COLORS[(self.id-1) % len(self.COLORS)]
        self.arrive_tick = arrive_tick
        self.wait        = 0
        # posisi visual (animasi)
        self.x   = float(W + 40)
        self.y   = float(random.randint(180, 220))
        self.tx  = 0.0   # target x
        self.ty  = 0.0   # target y
        self.done = False

    def set_target(self, x, y):
        self.tx = float(x)
        self.ty = float(y)

    def update(self):
        self.x = lerp(self.x, self.tx, 0.12)
        self.y = lerp(self.y, self.ty, 0.12)

    def draw(self, surf, highlight=False):
        ix, iy = int(self.x), int(self.y)
        r = 18
        glow = C["gold"] if highlight else self.color
        if highlight:
            pygame.draw.circle(surf, (*glow, 60), (ix,iy), r+8)
        pygame.draw.circle(surf, C["panel2"], (ix,iy), r+2)
        pygame.draw.circle(surf, self.color, (ix,iy), r)
        pygame.draw.circle(surf, glow, (ix,iy), r, 2 if not highlight else 3)
        txt(surf, self.name[:3], ix, iy, F_TINY, C["dark"], center=True)


# ─── Loket ────────────────────────────────────────────────
class Counter:
    def __init__(self, idx, x, y):
        self.idx      = idx
        self.x        = x
        self.y        = y
        self.active   = True
        self.passenger = None   # Passenger sedang dilayani
        self.end_tick  = 0
        self.progress  = 0.0
        self.served    = 0
        self.pulse     = 0

    def assign(self, pax, cur_tick, service_ticks):
        self.passenger = pax
        self.end_tick  = cur_tick + service_ticks
        self.progress  = 0.0
        pax.set_target(self.x, self.y - 20)

    def update(self, cur_tick):
        self.pulse = (self.pulse + 1) % 60
        if self.passenger:
            done = self.end_tick - cur_tick
            total = self.end_tick - (self.end_tick - 90)  # approx
            self.progress = 1 - max(0, done / 90)
            if cur_tick >= self.end_tick:
                self.served += 1
                p = self.passenger
                self.passenger = None
                return p   # selesai
        return None

    def draw(self, surf):
        W_BOX, H_BOX = 160, 110
        bx = self.x - W_BOX//2
        by = self.y - 10
        # Shadow
        rrect(surf, (bx+4, by+4, W_BOX, H_BOX), C["dark"], 12, alpha=120)
        # Body
        border_c = C["green"] if (self.active and self.passenger) else \
                   C["accent"] if self.active else C["gray"]
        rrect(surf, (bx, by, W_BOX, H_BOX), C["panel2"], 12, 2, border_c)

        # Header
        header_c = C["green"] if (self.active and self.passenger) else \
                   C["accent"] if self.active else C["gray"]
        rrect(surf, (bx, by, W_BOX, 28), header_c, 12)
        pygame.draw.rect(surf, header_c, (bx, by+14, W_BOX, 14))
        txt(surf, f"LOKET {self.idx+1}", self.x, by+14, F_TINY, C["dark"], center=True)

        if not self.active:
            txt(surf, "TUTUP", self.x, by+65, F_MED, C["gray"], center=True)
            return

        if self.passenger:
            # Progress bar
            rrect(surf, (bx+10, by+78, W_BOX-20, 10), C["dark"], 4)
            bw = int((W_BOX-20) * self.progress)
            if bw > 0:
                rrect(surf, (bx+10, by+78, bw, 10), C["green"], 4)
            txt(surf, f"{int(self.progress*100)}%", self.x, by+97, F_TINY, C["green"], center=True)
        else:
            # Idle — pulsing
            t = math.sin(self.pulse * 0.1) * 0.5 + 0.5
            clr = tuple(int(C["accent"][i]*t + C["panel2"][i]*(1-t)) for i in range(3))
            txt(surf, "SIAP", self.x, by+65, F_MED, clr, center=True)

        txt(surf, f"Layani: {self.served}", self.x, by+97, F_TINY, C["gray"], center=True)


# ─── Simulasi Utama ───────────────────────────────────────
class AirportSim:
    MAX_AGENTS   = 5
    SERVICE_MIN  = 60    # ticks minimum layanan
    SERVICE_MAX  = 120   # ticks maksimum layanan
    ARRIVE_PROB_BASE = 0.025   # base prob kedatangan per tick

    def __init__(self):
        self.reset()

    def reset(self):
        Passenger._counter = 0
        self.tick         = 0
        self.paused       = False
        self.speed        = 2
        self.num_agents   = 2

        # Posisi loket (baris bawah)
        self.counters = []
        for i in range(self.MAX_AGENTS):
            cx = 680 + i * 100
            cy = 420
            self.counters.append(Counter(i, cx, cy))
        self._sync_agents()

        self.queue        = deque()    # deque of Passenger
        self.all_pax      = []         # semua passenger (untuk animasi)
        self.finished     = []         # yang sudah selesai
        self.particles    = []

        self.total_wait   = 0
        self.num_served   = 0
        self.wait_history = []         # untuk grafik
        self.queue_history = []        # panjang queue per tick (downsample)
        self.hist_timer   = 0

        self.msg          = ""
        self.msg_timer    = 0

    def _sync_agents(self):
        for i, c in enumerate(self.counters):
            c.active = (i < self.num_agents)

    def set_msg(self, m, color=None):
        self.msg       = m
        self.msg_color = color or C["white"]
        self.msg_timer = 120

    def spawn_passenger(self):
        p = Passenger(self.tick)
        p.set_target(W - 80, 200)
        self.queue.append(p)
        self.all_pax.append(p)
        self.set_msg(f"✈  {p.name} tiba — antri #{len(self.queue)}", C["accent"])

    def update_queue_positions(self):
        # Atur posisi visual antrian (horizontal, dari kanan ke kiri)
        q_list = list(self.queue)
        for i, p in enumerate(q_list):
            tx = W - 100 - i * 42
            ty = 200
            if tx < 420:
                tx = 420 + (i - (W - 100 - 420)//42) * 0
                ty = 240
            p.set_target(tx, ty)

    def update(self):
        if self.paused:
            for p in self.all_pax:
                p.update()
            return

        for _ in range(self.speed):
            self.tick += 1

            # Kedatangan acak
            if random.random() < self.ARRIVE_PROB_BASE * (1 + len(self.queue)*0.02):
                self.spawn_passenger()

            # Distribusi ke loket
            for c in self.counters:
                if c.active and c.passenger is None and self.queue:
                    pax = self.queue.popleft()
                    wait = self.tick - pax.arrive_tick
                    pax.wait = wait
                    self.total_wait += wait
                    self.num_served  += 1
                    self.wait_history.append(wait)
                    if len(self.wait_history) > 200:
                        self.wait_history.pop(0)
                    svc = random.randint(self.SERVICE_MIN, self.SERVICE_MAX)
                    c.assign(pax, self.tick, svc)
                    self.set_msg(f"🎫 {pax.name} dilayani Loket {c.idx+1} (tunggu {wait} tick)", C["green"])

                done = c.update(self.tick)
                if done:
                    self.finished.append(done)
                    done.set_target(done.x + 60, done.y - 80)
                    done.done = True
                    for _ in range(18):
                        self.particles.append(Particle(done.x, done.y, done.color))
                    self.set_msg(f"✅ {done.name} selesai — tunggu {done.wait} tick", C["gold"])

            self.update_queue_positions()

            # History
            self.hist_timer += 1
            if self.hist_timer % 10 == 0:
                self.queue_history.append(len(self.queue))
                if len(self.queue_history) > 300:
                    self.queue_history.pop(0)

        # Animasi semua pax
        for p in self.all_pax:
            p.update()

        # Partikel
        self.particles = [p for p in self.particles if p.life > 0]
        for p in self.particles:
            p.update()

        # Hapus finished yang sudah jauh
        self.all_pax = [p for p in self.all_pax if not (p.done and p.y < 50)]
        if self.msg_timer > 0:
            self.msg_timer -= 1

    def handle_key(self, key):
        if key == pygame.K_SPACE:
            self.paused = not self.paused
        elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self.num_agents = min(self.MAX_AGENTS, self.num_agents + 1)
            self._sync_agents()
            self.set_msg(f"Loket aktif: {self.num_agents}", C["accent"])
        elif key == pygame.K_MINUS or key == pygame.K_KP_MINUS:
            self.num_agents = max(1, self.num_agents - 1)
            self._sync_agents()
            self.set_msg(f"Loket aktif: {self.num_agents}", C["orange"])
        elif key == pygame.K_RIGHT:
            self.speed = min(8, self.speed + 1)
            self.set_msg(f"Kecepatan: x{self.speed}", C["gold"])
        elif key == pygame.K_LEFT:
            self.speed = max(1, self.speed - 1)
            self.set_msg(f"Kecepatan: x{self.speed}", C["gold"])
        elif key == pygame.K_r:
            self.reset()

    # ── DRAW ─────────────────────────────────────────────
    def draw(self):
        screen.fill(C["bg"])
        self._draw_bg_deco()
        self._draw_header()
        self._draw_stats()
        self._draw_queue_area()
        self._draw_counters()
        self._draw_graph()
        self._draw_controls()
        self._draw_particles()
        self._draw_passengers()
        self._draw_msg()

    def _draw_bg_deco(self):
        # Runway strip
        pygame.draw.rect(screen, C["runway"], (640, 0, 4, H))
        # Garis grid halus
        for x in range(0, W, 80):
            pygame.draw.line(screen, (15, 22, 42), (x, 0), (x, H), 1)
        for y in range(0, H, 60):
            pygame.draw.line(screen, (15, 22, 42), (0, y), (W, y), 1)
        # Separator area
        pygame.draw.line(screen, C["border"], (644, 0), (644, H), 2)

    def _draw_header(self):
        # Judul kiri
        txt(screen, "✈  SIMULASI LOKET TIKET BANDARA", 20, 16, F_TITLE, C["accent"])
        txt(screen, "Kasus 5 — Queue (FIFO) | Struktur Data & Algoritma", 22, 52, F_SM, C["gray"])

        # Pause / Speed badge
        if self.paused:
            rrect(screen, (W-180, 14, 160, 34), C["red"], 8)
            txt(screen, "⏸  PAUSED", W-100, 31, F_SM, C["dark"], center=True)
        else:
            rrect(screen, (W-180, 14, 160, 34), C["panel2"], 8, 1, C["border"])
            txt(screen, f"▶  x{self.speed}", W-100, 31, F_SM, C["green"], center=True)

        # Tick
        txt(screen, f"TICK: {self.tick:,}", W-180, 52, F_SM, C["gray"])

    def _draw_stats(self):
        stats = [
            ("ANTRIAN", str(len(self.queue)), C["orange"]),
            ("DILAYANI", str(self.num_served), C["green"]),
            ("AVG TUNGGU", f"{(self.total_wait/self.num_served if self.num_served else 0):.1f} tk", 
             C["red"] if (self.num_served and self.total_wait/self.num_served > 40) else C["gold"]),
            ("LOKET AKTIF", f"{self.num_agents}/{self.MAX_AGENTS}", C["accent"]),
        ]
        for i, (label, val, color) in enumerate(stats):
            x = 22 + i * 152
            rrect(screen, (x, 80, 144, 72), C["panel"], 10, 1, C["border"])
            txt(screen, label, x+72, 96, F_TINY, C["gray"], center=True)
            txt(screen, val, x+72, 122, F_HUGE if len(val)<=4 else F_MED, color, center=True)

    def _draw_queue_area(self):
        # Panel antrian
        rrect(screen, (14, 165, 620, 240), C["panel"], 12, 1, C["border"])
        txt(screen, f"▶ ANTRIAN PENUMPANG  ({len(self.queue)} orang)", 30, 178, F_SM, C["accent"])

        # Arrow masuk
        arrow(screen, 630, 280, 648, 280, C["accent"], 2)
        txt(screen, "enqueue →", 570, 265, F_TINY, C["gray"])

        if not self.queue:
            txt(screen, "Antrian kosong", 320, 280, F_MED, C["gray"], center=True)

    def _draw_counters(self):
        # Area loket
        rrect(screen, (648, 165, 546, 420), C["panel"], 0, 1, C["border"])
        txt(screen, "LOKET TIKET  (dequeue → layani)", 920, 178, F_SM, C["teal"], center=True)

        for c in self.counters:
            c.draw(screen)

        # Arrow dequeue
        arrow(screen, 648, 380, 668, 380, C["teal"], 2)
        txt(screen, "dequeue", 650, 362, F_TINY, C["gray"])

        # Keterangan priority/rule
        rules = [
            "R1: Penumpang tiba → enqueue",
            "R2: Loket free + queue ada → dequeue & layani",
            "R3: Layanan selesai → loket free",
        ]
        for i, r in enumerate(rules):
            txt(screen, r, 656, 600 + i*22, F_TINY, C["gray"])

    def _draw_graph(self):
        # Panel grafik
        GX, GY, GW, GH = 14, 420, 620, 265
        rrect(screen, (GX, GY, GW, GH), C["panel"], 12, 1, C["border"])
        txt(screen, "GRAFIK PANJANG ANTRIAN & WAKTU TUNGGU", GX+GW//2, GY+14, F_SM, C["gray"], center=True)

        # Grafik queue length
        if self.queue_history:
            max_q = max(max(self.queue_history), 1)
            gh2   = (GH - 80) // 2
            # Background strip
            rrect(screen, (GX+10, GY+35, GW-20, gh2), C["panel2"], 6)
            txt(screen, "Panjang Antrian", GX+14, GY+38, F_TINY, C["accent"])
            # Bars
            bar_w = max(1, (GW-20) // len(self.queue_history))
            for i, q in enumerate(self.queue_history):
                bh = int(q / max_q * (gh2-20))
                bx = GX + 10 + i * bar_w
                by = GY + 35 + gh2 - bh
                color = C["red"] if q > 8 else C["gold"] if q > 4 else C["green"]
                pygame.draw.rect(screen, color, (bx, by, max(1, bar_w-1), bh))

        # Grafik wait time
        if self.wait_history:
            max_w = max(max(self.wait_history), 1)
            gh2   = (GH - 80) // 2
            gy2   = GY + 35 + gh2 + 8
            rrect(screen, (GX+10, gy2, GW-20, gh2), C["panel2"], 6)
            txt(screen, "Waktu Tunggu (tick)", GX+14, gy2+4, F_TINY, C["orange"])
            bar_w = max(1, (GW-20) // max(len(self.wait_history), 1))
            for i, w in enumerate(self.wait_history[-((GW-20)//max(bar_w,1)):]):
                bh = int(w / max_w * (gh2-20))
                bx = GX + 10 + i * bar_w
                by = gy2 + gh2 - bh
                color = C["red"] if w > 40 else C["gold"] if w > 20 else C["green"]
                pygame.draw.rect(screen, color, (bx, by, max(1,bar_w-1), bh))

            # Avg line
            avg = self.total_wait / self.num_served if self.num_served else 0
            avg_y = int(gy2 + gh2 - avg/max_w*(gh2-20))
            pygame.draw.line(screen, C["white"], (GX+10, avg_y), (GX+GW-10, avg_y), 1)
            txt(screen, f"avg={avg:.1f}", GX+GW-80, avg_y-14, F_TINY, C["white"])

        # Legenda warna
        for i, (label, color) in enumerate([("rendah",C["green"]),("sedang",C["gold"]),("tinggi",C["red"])]):
            pygame.draw.rect(screen, color, (GX+14+i*90, GY+GH-18, 12, 12), border_radius=2)
            txt(screen, label, GX+30+i*90, GY+GH-18, F_TINY, C["gray"])

    def _draw_controls(self):
        ctrl = [
            ("[+/-]", "Jumlah loket"),
            ("[←/→]", "Kecepatan"),
            ("[SPC]", "Pause"),
            ("[R]",   "Reset"),
            ("[ESC]", "Keluar"),
        ]
        y = 540
        for i, (k, desc) in enumerate(ctrl):
            x = 660 + i * 100
            rrect(screen, (x, y, 92, 42), C["panel2"], 6, 1, C["border"])
            txt(screen, k, x+46, y+12, F_TINY, C["gold"], center=True)
            txt(screen, desc, x+46, y+28, F_TINY, C["gray"], center=True)

    def _draw_particles(self):
        for p in self.particles:
            p.draw(screen)

    def _draw_passengers(self):
        # Gambar semua passenger
        for p in self.all_pax:
            serving = any(c.passenger is p for c in self.counters)
            p.draw(screen, highlight=serving)

    def _draw_msg(self):
        if self.msg_timer > 0 and self.msg:
            alpha = min(255, self.msg_timer * 4)
            s = pygame.Surface((W, 36), pygame.SRCALPHA)
            s.fill((0, 0, 0, 0))
            surf = F_SM.render(self.msg, True, self.msg_color)
            s.blit(surf, (20, 8))
            screen.blit(s, (0, H-42))


# ─── Main Loop ────────────────────────────────────────────
def main():
    sim = AirportSim()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                sim.handle_key(event.key)

        sim.update()
        sim.draw()
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()