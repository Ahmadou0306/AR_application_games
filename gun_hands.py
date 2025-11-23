import cv2
import numpy as np
import mediapipe as mp
import random
import time

# Initialiser MediaPipe Hands
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

class Laser:
    """Classe pour gérer un tir laser"""
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = 15
        self.length = 30
        self.thickness = 4
        self.color = (0, 255, 255)  # Cyan brillant
        self.active = True
        
    def update(self):
        """Déplacer le laser"""
        self.x += self.speed * np.cos(self.angle)
        self.y += self.speed * np.sin(self.angle)
        
    def draw(self, frame):
        """Dessiner le laser avec effet de glow amélioré"""
        if not self.active:
            return frame

        end_x = int(self.x + self.length * np.cos(self.angle))
        end_y = int(self.y + self.length * np.sin(self.angle))

        # Effet de traînée/motion blur
        overlay = frame.copy()

        # Halo externe (effet de diffusion)
        for i in range(3, 0, -1):
            thickness = self.thickness + i * 3
            alpha_color = tuple(int(c * 0.3) for c in self.color)
            cv2.line(overlay,
                    (int(self.x), int(self.y)),
                    (end_x, end_y),
                    alpha_color,
                    thickness)

        frame = cv2.addWeighted(frame, 0.6, overlay, 0.4, 0)

        # Ligne externe cyan
        cv2.line(frame,
                (int(self.x), int(self.y)),
                (end_x, end_y),
                self.color,
                self.thickness + 3)

        # Ligne centrale blanche brillante
        cv2.line(frame,
                (int(self.x), int(self.y)),
                (end_x, end_y),
                (255, 255, 255),
                self.thickness)

        # Point de départ avec effet
        cv2.circle(frame, (int(self.x), int(self.y)), 8, self.color, -1)
        cv2.circle(frame, (int(self.x), int(self.y)), 5, (255, 255, 255), -1)

        # Point d'arrivée lumineux avec halo
        cv2.circle(frame, (end_x, end_y), 12, self.color, -1)
        cv2.circle(frame, (end_x, end_y), 7, (255, 255, 255), -1)
        cv2.circle(frame, (end_x, end_y), 15, self.color, 2)

        # Particules autour du laser
        for i in range(3):
            offset = i * 10
            mid_x = int(self.x + offset * np.cos(self.angle))
            mid_y = int(self.y + offset * np.sin(self.angle))
            cv2.circle(frame, (mid_x, mid_y), 2, (255, 255, 255), -1)

        return frame
    
    def is_out_of_bounds(self, width, height):
        """Vérifier si le laser est sorti de l'écran"""
        return (self.x < 0 or self.x > width or 
                self.y < 0 or self.y > height)

class Target:
    """Classe pour gérer une cible"""
    def __init__(self, frame_width, frame_height):
        self.radius = 30
        self.x = random.randint(self.radius + 50, frame_width - self.radius - 50)
        self.y = random.randint(self.radius + 100, frame_height - self.radius - 100)
        self.color = (0, 0, 255)  # Rouge
        self.hit = False
        self.hit_time = 0
        
    def draw(self, frame, current_time):
        """Dessiner la cible avec effet moderne"""
        if self.hit:
            # Animation d'explosion améliorée
            explosion_duration = 0.3
            if current_time - self.hit_time < explosion_duration:
                progress = (current_time - self.hit_time) / explosion_duration
                explosion_radius = int(self.radius * (1 + progress * 3))
                alpha = 1 - progress

                overlay = frame.copy()

                # Onde de choc
                for i in range(3):
                    wave_radius = int(explosion_radius * (1 - i * 0.2))
                    wave_alpha = alpha * (1 - i * 0.3)
                    cv2.circle(overlay, (self.x, self.y), wave_radius,
                              (0, 165, 255), 3)

                frame = cv2.addWeighted(frame, 1, overlay, alpha * 0.6, 0)

                # Particules multidirectionnelles
                num_particles = 16
                for i in range(num_particles):
                    angle = (2 * np.pi * i) / num_particles
                    distance = int(explosion_radius * random.uniform(0.4, 1.2))
                    px = self.x + int(distance * np.cos(angle))
                    py = self.y + int(distance * np.sin(angle))

                    # Particules avec traînée
                    particle_size = int(5 * (1 - progress))
                    cv2.circle(frame, (px, py), particle_size + 2, (0, 255, 255), -1)
                    cv2.circle(frame, (px, py), particle_size, (255, 255, 255), -1)

                # Flash central
                flash_size = int(self.radius * (1.5 - progress))
                cv2.circle(frame, (self.x, self.y), flash_size,
                          (255, 255, 255), -1)

            return frame

        # Dessiner la cible normale avec effet 3D
        # Ombre portée
        shadow_offset = 4
        cv2.circle(frame, (self.x + shadow_offset, self.y + shadow_offset),
                  self.radius, (20, 20, 20), -1)

        # Dégradé circulaire externe
        cv2.circle(frame, (self.x, self.y), self.radius + 3, (100, 0, 0), -1)
        cv2.circle(frame, (self.x, self.y), self.radius, (0, 0, 200), -1)
        cv2.circle(frame, (self.x, self.y), self.radius, (0, 0, 255), 4)

        # Anneau blanc
        cv2.circle(frame, (self.x, self.y), int(self.radius * 0.65),
                  (255, 255, 255), -1)
        cv2.circle(frame, (self.x, self.y), int(self.radius * 0.65),
                  (0, 0, 255), 3)

        # Centre rouge avec effet brillant
        cv2.circle(frame, (self.x, self.y), int(self.radius * 0.3),
                  (0, 0, 255), -1)

        # Point brillant pour effet 3D
        highlight_x = self.x - int(self.radius * 0.15)
        highlight_y = self.y - int(self.radius * 0.15)
        cv2.circle(frame, (highlight_x, highlight_y), int(self.radius * 0.12),
                  (100, 100, 255), -1)

        # Cercle de visée animé
        pulse = int(5 * abs(np.sin(current_time * 3)))
        cv2.circle(frame, (self.x, self.y), self.radius + pulse,
                  (255, 200, 0), 2)

        return frame
    
    def check_collision(self, laser):
        """Vérifier si le laser touche la cible"""
        distance = np.sqrt((laser.x - self.x)**2 + (laser.y - self.y)**2)
        return distance < self.radius

def calculate_angle(point1, point2):
    """Calculer l'angle entre deux points"""
    return np.arctan2(point2[1] - point1[1], point2[0] - point1[0])

def is_finger_gun(hand_landmarks, frame_width, frame_height):
    """
    Détecter si la main fait le geste de pistolet
    Index pointé, autres doigts repliés
    Retourne (is_gun, index_tip_x, index_tip_y, angle)
    """
    # Landmarks importants
    index_tip = hand_landmarks.landmark[8]      # Bout de l'index
    index_mcp = hand_landmarks.landmark[5]      # Base de l'index
    middle_tip = hand_landmarks.landmark[12]    # Bout du majeur
    ring_tip = hand_landmarks.landmark[16]      # Bout de l'annulaire
    pinky_tip = hand_landmarks.landmark[20]     # Bout de l'auriculaire
    wrist = hand_landmarks.landmark[0]          # Poignet
    
    # Convertir en coordonnées pixel
    index_tip_pos = (int(index_tip.x * frame_width), int(index_tip.y * frame_height))
    index_mcp_pos = (int(index_mcp.x * frame_width), int(index_mcp.y * frame_height))
    middle_tip_pos = (int(middle_tip.x * frame_width), int(middle_tip.y * frame_height))
    wrist_pos = (int(wrist.x * frame_width), int(wrist.y * frame_height))
    
    # Calculer les distances
    index_length = np.sqrt((index_tip_pos[0] - index_mcp_pos[0])**2 + 
                           (index_tip_pos[1] - index_mcp_pos[1])**2)
    middle_length = np.sqrt((middle_tip_pos[0] - wrist_pos[0])**2 + 
                            (middle_tip_pos[1] - wrist_pos[1])**2)
    
    # L'index doit être étendu et les autres doigts repliés
    is_gun = index_length > 80 and middle_length < 120
    
    # Calculer l'angle de tir
    angle = calculate_angle(index_mcp_pos, index_tip_pos)
    
    return is_gun, index_tip_pos[0], index_tip_pos[1], angle

def is_thumb_up(hand_landmarks, frame_width, frame_height):
    """
    Détecter si le pouce est levé (pour recharger)
    """
    thumb_tip = hand_landmarks.landmark[4]
    thumb_mcp = hand_landmarks.landmark[2]
    index_mcp = hand_landmarks.landmark[5]
    
    # Convertir en coordonnées
    thumb_tip_y = thumb_tip.y * frame_height
    thumb_mcp_y = thumb_mcp.y * frame_height
    index_mcp_y = index_mcp.y * frame_height
    
    # Le pouce doit être au-dessus de sa base et de l'index
    return thumb_tip_y < thumb_mcp_y - 30 and thumb_tip_y < index_mcp_y

def draw_crosshair(frame, x, y, size=20, color=(0, 255, 0)):
    """Dessiner un viseur (crosshair) moderne"""
    thickness = 3

    # Cercle externe animé
    pulse = int(3 * abs(np.sin(cv2.getTickCount() / 500000000)))
    cv2.circle(frame, (x, y), size + pulse, color, 2)

    # Cercle intermédiaire
    cv2.circle(frame, (x, y), size // 2, color, 1)

    # Lignes horizontales et verticales avec effet
    gap = size // 3

    # Ombre des lignes
    cv2.line(frame, (x - size + 1, y + 1), (x - gap + 1, y + 1), (0, 0, 0), thickness + 1)
    cv2.line(frame, (x + gap + 1, y + 1), (x + size + 1, y + 1), (0, 0, 0), thickness + 1)
    cv2.line(frame, (x + 1, y - size + 1), (x + 1, y - gap + 1), (0, 0, 0), thickness + 1)
    cv2.line(frame, (x + 1, y + gap + 1), (x + 1, y + size + 1), (0, 0, 0), thickness + 1)

    # Lignes colorées
    cv2.line(frame, (x - size, y), (x - gap, y), color, thickness)
    cv2.line(frame, (x + gap, y), (x + size, y), color, thickness)
    cv2.line(frame, (x, y - size), (x, y - gap), color, thickness)
    cv2.line(frame, (x, y + gap), (x, y + size), color, thickness)

    # Point central brillant
    cv2.circle(frame, (x, y), 5, (255, 255, 255), -1)
    cv2.circle(frame, (x, y), 3, color, -1)
    cv2.circle(frame, (x, y), 7, color, 2)

def main():
    """
    Application AR : Jeu de tir avec pistolet laser
    """
    # Initialiser la caméra
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ Erreur : Impossible d'ouvrir la caméra")
        return

    # Définir une résolution optimale
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)

    # Obtenir les dimensions réelles de la caméra
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print("✅ Caméra activée !")
    print("📹 Dimensions :", frame_width, "x", frame_height)
    print("🔫 === JEU DE TIR LASER ===")
    print("👉 Pointez l'index pour viser")
    print("🔥 Faites le geste de pistolet pour tirer")
    print("👍 Levez le pouce pour recharger")
    print("🎯 Détruisez toutes les cibles !")
    print("🎮 Appuyez sur 'q' pour quitter")
    
    # Initialiser MediaPipe Hands
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )
    
    # Variables du jeu
    lasers = []
    targets = []
    max_targets = 5
    score = 0
    ammo = 10
    max_ammo = 10
    last_shot_time = 0
    shot_cooldown = 0.3  # Secondes entre chaque tir
    
    # Créer les cibles initiales
    for _ in range(max_targets):
        targets.append(Target(frame_width, frame_height))
    
    # État du jeu
    was_gun_gesture = False
    is_reloading = False
    reload_start_time = 0
    reload_duration = 2.0
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("❌ Erreur de lecture de la frame")
            break
        
        # Flip horizontal pour effet miroir
        frame = cv2.flip(frame, 1)
        current_time = time.time()
        
        # Convertir en RGB pour MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Détecter les mains
        results = hands.process(rgb_frame)
        
        gun_detected = False
        gun_x, gun_y, gun_angle = 0, 0, 0
        thumb_up = False
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Dessiner les landmarks (version discrète)
                mp_drawing.draw_landmarks(
                    frame, 
                    hand_landmarks, 
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(100, 100, 100), thickness=1, circle_radius=1),
                    mp_drawing.DrawingSpec(color=(150, 150, 150), thickness=1)
                )
                
                # Détecter le geste de pistolet
                gun_detected, gun_x, gun_y, gun_angle = is_finger_gun(
                    hand_landmarks, frame_width, frame_height
                )
                
                # Détecter le pouce levé pour recharger
                thumb_up = is_thumb_up(hand_landmarks, frame_width, frame_height)
        
        # Gestion du rechargement
        if thumb_up and not is_reloading and ammo < max_ammo:
            is_reloading = True
            reload_start_time = current_time
            print("🔄 Rechargement en cours...")
        
        if is_reloading:
            reload_progress = (current_time - reload_start_time) / reload_duration
            if reload_progress >= 1.0:
                ammo = max_ammo
                is_reloading = False
                print("✅ Rechargement terminé !")
        
        # Tirer un laser
        if gun_detected and not was_gun_gesture and not is_reloading:
            if ammo > 0 and current_time - last_shot_time > shot_cooldown:
                lasers.append(Laser(gun_x, gun_y, gun_angle))
                ammo -= 1
                last_shot_time = current_time
                print(f"💥 PEW! Munitions restantes: {ammo}")
        
        was_gun_gesture = gun_detected
        
        # Afficher le viseur si pistolet détecté
        if gun_detected:
            draw_crosshair(frame, gun_x, gun_y, size=25, color=(0, 255, 0))
            # Ligne de visée
            end_x = int(gun_x + 100 * np.cos(gun_angle))
            end_y = int(gun_y + 100 * np.sin(gun_angle))
            cv2.line(frame, (gun_x, gun_y), (end_x, end_y), (0, 255, 0), 1)
        
        # Mettre à jour et dessiner les lasers
        lasers_to_remove = []
        for laser in lasers:
            laser.update()
            frame = laser.draw(frame)
            
            if laser.is_out_of_bounds(frame_width, frame_height):
                lasers_to_remove.append(laser)
        
        # Supprimer les lasers hors écran
        for laser in lasers_to_remove:
            lasers.remove(laser)
        
        # Vérifier les collisions et dessiner les cibles
        targets_to_remove = []
        for target in targets:
            if not target.hit:
                # Vérifier collision avec les lasers
                for laser in lasers:
                    if target.check_collision(laser):
                        target.hit = True
                        target.hit_time = current_time
                        laser.active = False
                        score += 10
                        print(f"🎯 TOUCHÉ! Score: {score}")
                        # Créer une nouvelle cible
                        targets.append(Target(frame_width, frame_height))
                        break
            
            frame = target.draw(frame, current_time)
            
            # Supprimer les cibles avec animation terminée
            if target.hit and current_time - target.hit_time > 0.3:
                targets_to_remove.append(target)
        
        for target in targets_to_remove:
            targets.remove(target)
        
        # === INTERFACE UTILISATEUR MODERNE ===

        # Barre supérieure avec dégradé sombre
        overlay_top = frame.copy()
        cv2.rectangle(overlay_top, (0, 0), (frame_width, 120), (15, 15, 15), -1)
        frame = cv2.addWeighted(frame, 0.65, overlay_top, 0.35, 0)

        # Titre avec effet futuriste
        title = "JEU DE TIR LASER"
        title_size = cv2.getTextSize(title, cv2.FONT_HERSHEY_DUPLEX, 1.2, 3)[0]
        title_x = (frame_width - title_size[0]) // 2

        # Ombre portée
        cv2.putText(frame, title, (title_x + 3, 53), cv2.FONT_HERSHEY_DUPLEX, 1.2, (0, 0, 0), 5)
        # Texte principal cyan électrique
        cv2.putText(frame, title, (title_x, 50), cv2.FONT_HERSHEY_DUPLEX, 1.2, (255, 255, 0), 3)

        # Ligne décorative sous le titre
        line_y = 65
        cv2.rectangle(frame, (title_x, line_y), (title_x + title_size[0], line_y + 3),
                     (0, 255, 255), -1)

        # Panneau Score (coin supérieur gauche)
        panel_score_x, panel_score_y = 15, 75
        panel_w, panel_h = 200, 65
        overlay_score = frame.copy()
        cv2.rectangle(overlay_score, (panel_score_x, panel_score_y),
                     (panel_score_x + panel_w, panel_score_y + panel_h), (25, 25, 25), -1)
        frame = cv2.addWeighted(frame, 0.6, overlay_score, 0.4, 0)
        cv2.rectangle(frame, (panel_score_x, panel_score_y),
                     (panel_score_x + panel_w, panel_score_y + panel_h), (0, 255, 100), 3)

        # Score avec effet brillant
        score_text = f"SCORE: {score}"
        cv2.putText(frame, score_text, (panel_score_x + 8, panel_score_y + 30),
                   cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 0, 0), 3)
        cv2.putText(frame, score_text, (panel_score_x + 6, panel_score_y + 28),
                   cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 255, 100), 2)

        # Icône étoile pour le score
        star_x, star_y = panel_score_x + 15, panel_score_y + 50
        cv2.circle(frame, (star_x, star_y), 8, (255, 215, 0), -1)
        cv2.circle(frame, (star_x, star_y), 9, (255, 255, 0), 2)

        # Panneau Munitions (coin supérieur droit)
        panel_ammo_x = frame_width - 230
        panel_ammo_y = 75
        overlay_ammo = frame.copy()
        cv2.rectangle(overlay_ammo, (panel_ammo_x, panel_ammo_y),
                     (panel_ammo_x + 215, panel_ammo_y + 90), (25, 25, 25), -1)
        frame = cv2.addWeighted(frame, 0.6, overlay_ammo, 0.4, 0)
        cv2.rectangle(frame, (panel_ammo_x, panel_ammo_y),
                     (panel_ammo_x + 215, panel_ammo_y + 90), (255, 200, 0), 3)

        # Titre munitions
        ammo_text = f"MUNITIONS"
        cv2.putText(frame, ammo_text, (panel_ammo_x + 10, panel_ammo_y + 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)

        # Compteur munitions
        ammo_count = f"{ammo}/{max_ammo}"
        cv2.putText(frame, ammo_count, (panel_ammo_x + 10, panel_ammo_y + 55),
                   cv2.FONT_HERSHEY_DUPLEX, 0.9, (255, 255, 255), 2)

        # Barre de munitions stylisée
        bar_x, bar_y = panel_ammo_x + 10, panel_ammo_y + 65
        bar_width, bar_height = 195, 18
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height),
                     (50, 50, 50), -1)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height),
                     (100, 100, 100), 2)

        ammo_bar_width = int((ammo / max_ammo) * bar_width)
        if ammo > 3:
            ammo_color = (0, 255, 100)
        elif ammo > 0:
            ammo_color = (0, 200, 255)
        else:
            ammo_color = (0, 0, 255)

        if ammo_bar_width > 0:
            cv2.rectangle(frame, (bar_x, bar_y),
                         (bar_x + ammo_bar_width, bar_y + bar_height),
                         ammo_color, -1)

        # Indicateur de rechargement centré
        if is_reloading:
            reload_progress = (current_time - reload_start_time) / reload_duration
            reload_panel_w = 350
            reload_panel_x = (frame_width - reload_panel_w) // 2
            reload_panel_y = frame_height // 2 - 50

            overlay_reload = frame.copy()
            cv2.rectangle(overlay_reload, (reload_panel_x, reload_panel_y),
                         (reload_panel_x + reload_panel_w, reload_panel_y + 100),
                         (20, 20, 20), -1)
            frame = cv2.addWeighted(frame, 0.5, overlay_reload, 0.5, 0)
            cv2.rectangle(frame, (reload_panel_x, reload_panel_y),
                         (reload_panel_x + reload_panel_w, reload_panel_y + 100),
                         (0, 255, 255), 4)

            reload_text = f"RECHARGEMENT"
            cv2.putText(frame, reload_text, (reload_panel_x + 50, reload_panel_y + 35),
                       cv2.FONT_HERSHEY_DUPLEX, 0.9, (0, 255, 255), 2)

            percent_text = f"{int(reload_progress * 100)}%"
            cv2.putText(frame, percent_text, (reload_panel_x + 140, reload_panel_y + 70),
                       cv2.FONT_HERSHEY_DUPLEX, 1.0, (255, 255, 255), 2)

            # Barre de progression
            prog_bar_x = reload_panel_x + 20
            prog_bar_y = reload_panel_y + 75
            prog_bar_w = 310
            cv2.rectangle(frame, (prog_bar_x, prog_bar_y),
                         (prog_bar_x + prog_bar_w, prog_bar_y + 15),
                         (50, 50, 50), -1)
            progress_width = int(reload_progress * prog_bar_w)
            if progress_width > 0:
                cv2.rectangle(frame, (prog_bar_x, prog_bar_y),
                             (prog_bar_x + progress_width, prog_bar_y + 15),
                             (0, 255, 255), -1)
            cv2.rectangle(frame, (prog_bar_x, prog_bar_y),
                         (prog_bar_x + prog_bar_w, prog_bar_y + 15),
                         (100, 100, 100), 2)

        # Cibles restantes (coin droit)
        active_targets = len([t for t in targets if not t.hit])
        targets_text = f"CIBLES: {active_targets}"
        cv2.putText(frame, targets_text, (frame_width - 210, panel_ammo_y + 120),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 100, 100), 2)

        # Barre inférieure
        overlay_bottom = frame.copy()
        cv2.rectangle(overlay_bottom, (0, frame_height - 110),
                     (frame_width, frame_height), (15, 15, 15), -1)
        frame = cv2.addWeighted(frame, 0.65, overlay_bottom, 0.35, 0)

        # Avertissement munitions vides
        if ammo == 0 and not is_reloading:
            warning = "RECHARGEZ! (Levez le pouce)"
            warn_size = cv2.getTextSize(warning, cv2.FONT_HERSHEY_DUPLEX, 0.9, 2)[0]
            warn_x = (frame_width - warn_size[0]) // 2
            # Effet clignotant
            if int(current_time * 3) % 2 == 0:
                cv2.putText(frame, warning, (warn_x + 2, frame_height - 55),
                           cv2.FONT_HERSHEY_DUPLEX, 0.9, (0, 0, 0), 4)
                cv2.putText(frame, warning, (warn_x, frame_height - 57),
                           cv2.FONT_HERSHEY_DUPLEX, 0.9, (0, 0, 255), 3)

        # Panneau gestes (bas gauche)
        gesture_x, gesture_y = 15, frame_height - 105
        cv2.putText(frame, "COMMANDES:", (gesture_x, gesture_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.55, (150, 200, 255), 2)
        cv2.putText(frame, "Index pointe = Tirer", (gesture_x, gesture_y + 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        cv2.putText(frame, "Pouce leve = Recharger", (gesture_x, gesture_y + 48),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        # Bouton quitter (bas droit)
        cv2.putText(frame, "Q = QUITTER", (frame_width - 160, frame_height - 15),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
        cv2.rectangle(frame, (frame_width - 185, frame_height - 35),
                     (frame_width - 173, frame_height - 23), (200, 200, 200), 2)
        
        # Afficher le résultat
        cv2.imshow('AR - Jeu de Tir Laser', frame)
        
        # Quitter avec 'q'
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("👋 Fermeture du jeu...")
            print(f"🏆 Score final: {score}")
            break
    
    # Nettoyage
    hands.close()
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Merci d'avoir joué !")

if __name__ == "__main__":
    main()