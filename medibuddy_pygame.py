# mediBuddy_fix.py
# - Mascot has its own "hero" area (lower) so it never covers notice/description
# - Dropdown & Continue positioned strictly below hero; dropdown draws last & blocks clicks
# - Uses gator_nurse.png (keeps white outfit)

import pygame, sys, textwrap, difflib, os
pygame.init()

WIDTH, HEIGHT = 1100, 760
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("MediBuddy (Pygame) — Educational health info")
clock = pygame.time.Clock()
FPS = 60

# ---- Colors / Fonts ----
BG1 = (240, 249, 255); BG2 = (255, 255, 255)
CARD = (255, 255, 255); BORDER = (229, 231, 235)
INK = (15, 23, 42); MUTED = (71, 85, 105)
ACCENT = (3, 105, 161); ACCENT_DARK = (2, 85, 130)
HILITE = (237, 244, 255); OK_BG = (230, 246, 234)
WARN_BG = (255, 247, 237); WARN_INK = (124, 45, 18)

def F(sz, bold=False):
    f = pygame.font.SysFont("segoeui", sz, bold=bold)
    return f if f else pygame.font.SysFont(None, sz, bold=bold)
F_H1, F_H2, F_H3 = F(34, True), F(24, True), F(18, True)
F_TXT, F_SM, F_XS = F(18), F(14), F(12)

def vgrad(surf, c1, c2):
    for y in range(surf.get_height()):
        t = y / surf.get_height()
        r = int(c1[0]*(1-t) + c2[0]*t)
        g = int(c1[1]*(1-t) + c2[1]*t)
        b = int(c1[2]*(1-t) + c2[2]*t)
        pygame.draw.line(surf, (r,g,b), (0,y), (surf.get_width(),y))

def roundrect(dest, rect, color, rad=16, border=0, border_color=BORDER):
    x,y,w,h = rect
    s = pygame.Surface((w,h), pygame.SRCALPHA)
    pygame.draw.rect(s, color, (0,0,w,h), border_radius=rad)
    if border:
        pygame.draw.rect(s, border_color, (0,0,w,h), border, border_radius=rad)
    dest.blit(s, (x,y))

def draw_wrapped(surf, text, pos, font, color, maxw):
    x, y = pos
    width_chars = max(10, int(maxw/max(1,font.size('a')[0])))
    for para in text.split("\n"):
        if not para:
            y += font.get_linesize(); continue
        for line in textwrap.wrap(para, width_chars):
            surf.blit(font.render(line, True, color), (x, y))
            y += font.get_linesize()
    return y

def draw_bullets(surf, items, pos, font, color, maxw):
    x, y = pos
    width_chars = max(10, int((maxw-24)/max(1,font.size('a')[0])))
    for it in items:
        first=True
        for line in textwrap.wrap(it, width_chars):
            surf.blit(font.render(("• "+line) if first else ("   "+line), True, color), (x,y))
            y += font.get_linesize(); first=False
    return y

# ---- Content ----
CONDITIONS = {
    "COVID-19":{"what":"A contagious respiratory illness caused by SARS-CoV-2.",
        "symptoms":["Fever or chills","Cough","Sore throat","Runny/stuffy nose","Fatigue/body aches","Loss of taste or smell (may occur)"],
        "selfCare":["Rest & hydrate","OTC pain/fever reducers per label","Isolate if sick; follow public guidance","Mask around others if symptomatic"],
        "redFlags":["Breathing trouble or chest pain","Blue/gray lips/face","Confusion/difficulty staying awake","Severe dehydration"],
        "seeDoctor":["High-risk conditions","Worsening symptoms or persistent high fever","Questions about testing/treatment"]},
    "Influenza (Flu)":{"what":"Viral respiratory infection with fever, aches, fatigue.",
        "symptoms":["Fever","Cough","Sore throat","Body aches","Fatigue","Headache"],
        "selfCare":["Fluids & rest","OTC pain/fever reducers per label","Stay home while ill"],
        "redFlags":["Shortness of breath","Chest pain","Severe weakness/confusion","Dehydration"],
        "seeDoctor":["High-risk groups","No improvement after a few days","Questions about antivirals"]},
    "Tension Headache":{"what":"Dull, aching head pain with muscle tightness.",
        "symptoms":["Dull, aching head pain","Band-like pressure","Neck/shoulder tenderness"],
        "selfCare":["Hydration & meals","Quiet/dark rest","Gentle stretch/heat","OTC pain relievers per label","Stress & sleep"],
        "redFlags":["Sudden severe ('thunderclap')","Fever/stiff neck/confusion/weakness","Head injury or vision loss"],
        "seeDoctor":["Frequent/worsening","No response to OTC","New pattern vs usual"]},
    "UTI (Urinary Tract Infection)":{"what":"Infection in urinary system; burning urination & frequency.",
        "symptoms":["Burning/pain with urination","Frequent urge","Cloudy/strong urine","Lower abdominal discomfort"],
        "selfCare":["Hydrate well","Don’t delay urination","Ask pharmacist re: OTC relief"],
        "redFlags":["Fever + back/flank pain","Blood in urine","Severe pain or vomiting"],
        "seeDoctor":[">1–2 days symptoms","Recurring UTIs","Pregnancy or risk factors"]},
    "Strep Throat":{"what":"Group A strep; usually needs testing & antibiotics.",
        "symptoms":["Sore throat/painful swallowing","Fever","Red/swollen tonsils (± white patches)","Swollen neck nodes"],
        "selfCare":["Hydration/soft foods","Warm saltwater gargles","OTC pain/fever reducers per label"],
        "redFlags":["Drooling or trouble breathing","Rash with fever","Dehydration/persistent high fever"],
        "seeDoctor":["Rapid test or culture","Antibiotics if confirmed"]},
    "Syphilis":{"what":"STI caused by Treponema pallidum; curable with Rx antibiotics.",
        "symptoms":["Painless sore(s) (early)","Rash on body/palms/soles (secondary)","Swollen nodes, fever, fatigue","Sometimes mild/unnoticed"],
        "selfCare":["Avoid sexual contact until tested/cleared","Notify partners if suspected","Follow treatment exactly if prescribed"],
        "redFlags":["Neurologic symptoms (vision changes, severe headache, confusion)","Pregnancy — prompt evaluation"],
        "seeDoctor":["Testing required for diagnosis","Prescription antibiotics","Follow-up testing to confirm cure"]},
}
TOPICS = list(CONDITIONS.keys())
SEARCH_TEXT = {n: " ".join([n, CONDITIONS[n]["what"]] + CONDITIONS[n]["symptoms"]).lower() for n in TOPICS}

# ---- Load mascot surface ----
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MASCOT_FILE = "gator_nurse.png"
for p in [os.path.join(SCRIPT_DIR, MASCOT_FILE),
          os.path.join(SCRIPT_DIR, "assets", MASCOT_FILE),
          os.path.join(SCRIPT_DIR, ".venv", "Scripts", MASCOT_FILE)]:
    if os.path.isfile(p):
        try: gator_img = pygame.image.load(p).convert_alpha(); break
        except Exception as e: print("[MediBuddy] Mascot load error:", e)
else:
    gator_img = None

def scaled_img_and_rect(img, center_xy, box_w, box_h):
    w,h = img.get_size(); s = min(box_w/w, box_h/h)
    sz = (int(w*s), int(h*s))
    img2 = pygame.transform.smoothscale(img, sz)
    return img2, img2.get_rect(center=center_xy)

def blit_center_box(surf, img, center_xy, box_w, box_h):
    im, r = scaled_img_and_rect(img, center_xy, box_w, box_h)
    surf.blit(im, r.topleft); return r

# ---- UI widgets ----
class Button:
    def __init__(self, rect, text, on_click, bg=ACCENT, fg=(255,255,255)):
        self.rect = pygame.Rect(rect); self.text=text; self.on_click=on_click; self.bg=bg; self.fg=fg
    def draw(self, surf, hover=False):
        roundrect(surf, self.rect, ACCENT_DARK if hover else ACCENT, 12)
        t = F_TXT.render(self.text, True, self.fg)
        surf.blit(t, (self.rect.centerx - t.get_width()//2, self.rect.centery - t.get_height()//2))
    def handle(self, ev, block_rect=None):
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
            if block_rect and block_rect.collidepoint(ev.pos): return  # block clicks under open menu
            if self.rect.collidepoint(ev.pos): self.on_click()
    def is_hover(self): return self.rect.collidepoint(pygame.mouse.get_pos())

class Dropdown:
    def __init__(self, x,y,w, options, idx=0):
        self.rect = pygame.Rect(x,y,w,38); self.open=False; self.options=options; self.idx=idx
    def open_height(self): return 36*min(6, len(self.options))  # cap menu height
    def list_rect(self):
        if not self.open: return pygame.Rect(0,0,0,0)
        return pygame.Rect(self.rect.x, self.rect.bottom+2, self.rect.w, self.open_height())
    def draw(self, surf):
        roundrect(surf, self.rect, CARD, 10, 1)
        surf.blit(F_TXT.render(self.options[self.idx], True, INK), (self.rect.x+10, self.rect.y+8))
        tri=[(self.rect.right-22,self.rect.y+14),(self.rect.right-10,self.rect.y+14),(self.rect.right-16,self.rect.y+24)]
        pygame.draw.polygon(surf, MUTED, tri)
        if self.open:
            box=self.list_rect()
            roundrect(surf, box, CARD, 10, 1)
            visible=self.options[:min(6,len(self.options))]
            for i,opt in enumerate(visible):
                r=pygame.Rect(box.x, box.y+i*36, box.w, 36)
                if i==self.idx: pygame.draw.rect(surf, HILITE, r, border_radius=6)
                surf.blit(F_TXT.render(opt, True, INK), (r.x+10, r.y+8))
    def handle(self, ev):
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
            if self.rect.collidepoint(ev.pos): self.open = not self.open
            elif self.open:
                box=self.list_rect()
                if box.collidepoint(ev.pos):
                    i=(ev.pos[1]-box.y)//36
                    if 0<=i<min(6,len(self.options)): self.idx=int(i)
                self.open=False

class TextInput:
    def __init__(self, x,y,w, placeholder=""):
        self.rect=pygame.Rect(x,y,w,38); self.text=""; self.active=False; self.placeholder=placeholder
    def draw(self, surf):
        roundrect(surf, self.rect, CARD, 10, 1)
        txt=self.text if self.text or self.active else self.placeholder
        color=INK if (self.text or self.active) else MUTED
        surf.blit(F_TXT.render(txt, True, color),(self.rect.x+10,self.rect.y+8))
        if self.active: pygame.draw.rect(surf, ACCENT, self.rect, 2, border_radius=10)
    def handle(self, ev):
        if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1: self.active=self.rect.collidepoint(ev.pos)
        if ev.type==pygame.KEYDOWN and self.active:
            if ev.key==pygame.K_BACKSPACE: self.text=self.text[:-1]
            elif ev.key==pygame.K_RETURN: self.active=False
            else:
                ch=ev.unicode
                if ch and ch.isprintable(): self.text+=ch

class ChatBox:
    def __init__(self, rect):
        self.rect=pygame.Rect(rect); self.lines=[]
        self.input=TextInput(self.rect.x+10, self.rect.bottom-46, self.rect.w-20, "Type a question and press Enter…")
    def add(self, who, msg):
        self.lines.append((who,msg)); self.lines=self.lines[-200:]
    def draw(self, surf):
        roundrect(surf, self.rect, CARD, 14, 1)
        hx=self.rect.x+12; hy=self.rect.y+12; maxw=self.rect.w-24
        for who,msg in self.lines[-12:]:
            head=F_H3.render("MediBuddy: " if who!="you" else "You: ", True, ACCENT if who!="you" else MUTED)
            surf.blit(head,(hx,hy)); hy+=head.get_height()
            hy=draw_wrapped(surf, msg, (hx,hy), F_TXT, INK, maxw); hy+=6
        self.input.draw(surf)
    def handle(self, ev, on_submit):
        self.input.handle(ev)
        if ev.type==pygame.KEYDOWN and ev.key==pygame.K_RETURN and self.input.text.strip():
            t=self.input.text.strip(); self.input.text=""; on_submit(t)

# ---- Recommender ----
def recommend(q, k=3):
    q=q.lower(); scores=[]
    for name, blob in SEARCH_TEXT.items():
        qset=set(q.split()); bset=set(blob.split())
        overlap=len(qset & bset)/max(1,len(qset))
        ratio=difflib.SequenceMatcher(None,q,name.lower()).ratio()
        scores.append((0.6*overlap+0.4*ratio, name))
    scores.sort(reverse=True); return [n for _,n in scores[:k]]

# ---- Layout constants ----
TITLE_Y   = 70
NOTICE_Y  = 118
DESC_Y    = 168

# Reserve a hero area for the mascot (no text goes here)
HERO_TOP  = 200           # lower the image
HERO_H    = 200           # make it larger
HERO_CY   = HERO_TOP + HERO_H // 2

NOTICE = "MediBuddy shares general info only — not a diagnosis. For emergencies, call local services."

# ---- App state / widgets ----
STATE="WELCOME"
selected=TOPICS[0]; suggested=[]; chip_rects=[]

dropdown    = Dropdown(0,0,440, TOPICS + ["Other…"], idx=0)
other_input = TextInput(0,0,440, "Describe symptoms or a condition…")
btn_continue= Button((0,0,180,42), "Continue", lambda: None)
home_btn    = Button((26,30,120,36), "← Home", lambda: None)
chat        = ChatBox(pygame.Rect(620, 420, 460, 300))

def go_home():
    global STATE, suggested
    STATE="WELCOME"; suggested=[]

def start_main():
    global STATE, selected, suggested
    opt = dropdown.options[dropdown.idx]
    if opt=="Other…":
        q = other_input.text.strip()
        suggested = recommend(q, 3) if q else []
        selected = suggested[0] if suggested else TOPICS[0]
    else:
        suggested=[]; selected=opt
    STATE="MAIN"
    chat.lines.clear()
    chat.add("bot", f"Hi! I’m MediBuddy. You’re looking at **{selected}**.")
    chat.add("bot", "Ask about “home care tips” or “red flags”, or describe symptoms to see similar topics.")
btn_continue.on_click = start_main
home_btn.on_click = go_home

def layout_welcome():
    """Place dropdown/other/button strictly below the hero area."""
    cx = WIDTH // 2
    drop_w = 440

    # hero rect (used even if image missing)
    hero_bottom = HERO_TOP + HERO_H

    dropdown.rect.topleft = (cx - drop_w//2, hero_bottom + 24)
    list_h = dropdown.open_height() if dropdown.open else 0
    other_input.rect.topleft = (cx - drop_w//2, dropdown.rect.bottom + (2 + list_h) + 14)

    if dropdown.options[dropdown.idx] == "Other…":
        btn_y = other_input.rect.bottom + 20
    else:
        btn_y = dropdown.rect.bottom + (2 + list_h) + 20
    btn_continue.rect.topleft = (cx - btn_continue.rect.w//2, min(btn_y, HEIGHT - 150))

# ---- Main loop ----
running=True
while running:
    clock.tick(FPS)
    for ev in pygame.event.get():
        if ev.type==pygame.QUIT: running=False
        if ev.type==pygame.KEYDOWN and ev.key==pygame.K_ESCAPE: go_home()

        if STATE=="WELCOME":
            dropdown.handle(ev)
            btn_continue.handle(ev, block_rect=dropdown.list_rect())
            if dropdown.options[dropdown.idx]=="Other…":
                other_input.handle(ev)

        elif STATE=="MAIN":
            home_btn.handle(ev)
            def on_submit(msg):
                chat.add("you", msg)
                picks = recommend(msg,3)
                top = picks[0] if picks else selected
                chat.add("bot", f"Similar topics: {', '.join(picks) if picks else '—'}")
                chat.add("bot", (f"{top}: {CONDITIONS[top]['what']}\n\n"
                                 f"Self-care: " + "; ".join(CONDITIONS[top]['selfCare']) +
                                 "\n\nRed flags: " + "; ".join(CONDITIONS[top]['redFlags']) +
                                 "\n\nReminder: This is general info, not a diagnosis."))
            chat.handle(ev, on_submit)
            if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                for nm, r in chip_rects:
                    if r.collidepoint(ev.pos): selected = nm

    # ---- Draw ----
    vgrad(screen, BG1, BG2)
    roundrect(screen, (60, 40, WIDTH-120, HEIGHT-80), CARD, 24, 1)

    if STATE=="WELCOME":
        layout_welcome()

        # Title & short notice
        screen.blit(F_H1.render("Welcome to MediBuddy", True, INK),
                    (WIDTH//2 - F_H1.size("Welcome to MediBuddy")[0]//2, TITLE_Y))
        roundrect(screen, (80, NOTICE_Y, WIDTH-160, 40), WARN_BG, 10, 1, (250,220,190))
        draw_wrapped(screen, NOTICE, (96, NOTICE_Y+8), F_SM, WARN_INK, WIDTH-192)

        # Description ABOVE the hero area so it's never occluded
        desc = ("Friendly health info — not a diagnosis.\n"
                "Pick a topic from the list, or choose Other and describe your situation.\n"
                "We’ll suggest similar topics and simple self-care steps.")
        draw_wrapped(screen, desc, (WIDTH//2-420, DESC_Y), F_TXT, MUTED, 840)

        # Hero mascot (centered, large, lower on the card)
        if gator_img:
            blit_center_box(screen, gator_img, (WIDTH//2, HERO_CY), 680, 460)
        else:
            pygame.draw.ellipse(screen, (121,200,124), (WIDTH//2-70, HERO_CY-40, 140, 80))

        # Controls — draw button/other first, dropdown LAST so its menu overlays
        btn_continue.draw(screen, hover=btn_continue.is_hover())
        if dropdown.options[dropdown.idx] == "Other…":
            other_input.draw(screen)
        dropdown.draw(screen)

    else:  # MAIN
        roundrect(screen, (20, 20, WIDTH-40, 90), CARD, 16, 1)
        home_btn.draw(screen, hover=home_btn.is_hover())
        h2 = F_H2.render(selected, True, INK); screen.blit(h2, (160, 32))
        draw_wrapped(screen, CONDITIONS[selected]["what"], (160, 62), F_TXT, INK, WIDTH-180)

        roundrect(screen, (20, 120, 560, 600), CARD, 16, 1)
        if gator_img:
            blit_center_box(screen, gator_img, (300, 420), 520, 520)
        else:
            pygame.draw.ellipse(screen, (121,200,124), (300-100, 420-60, 200, 120))

        roundrect(screen, (600, 120, 480, 280), CARD, 16, 1)
        y = 136
        chip_rects=[]
        screen.blit(F_H3.render("Common Symptoms", True, INK), (620, y)); y+=24
        y = draw_bullets(screen, CONDITIONS[selected]["symptoms"], (620, y), F_TXT, INK, 440); y+=8
        screen.blit(F_H3.render("Simple Self-Care", True, INK), (620, y)); y+=24
        y = draw_bullets(screen, CONDITIONS[selected]["selfCare"], (620, y), F_TXT, INK, 440); y+=8
        chat.draw(screen)

    foot = F_XS.render("© 2025 MediBuddy · Educational use only", True, MUTED)
    screen.blit(foot, (WIDTH-foot.get_width()-16, HEIGHT-foot.get_height()-8))
    pygame.display.flip()

pygame.quit()
sys.exit()
