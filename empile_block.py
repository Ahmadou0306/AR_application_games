import cv2
import numpy as np
import mediapipe as mp
import random

# Initialiser MediaPipe Hands
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

class Brick:
    """Classe pour gérer une brique individuelle"""
    def __init__(self, x, y, img):
        self.x = x
        self.y = y
        self.img = img
        self.width = img.shape[1]
        self.height = img.shape[0]
        self.is_grabbed = False
        self.border_color = (0, 0, 255)  # Rouge par défaut
        
    def contains_point(self, px, py):
        """Vérifier si un point est dans la brique"""
        return (self.x <= px <= self.x + self.width and 
                self.y <= py <= self.y + self.height)
    
    def set_grabbed(self, grabbed):
        """Changer l'état de la brique (attrapée ou non)"""
        self.is_grabbed = grabbed
        self.border_color = (0, 255, 0) if grabbed else (0, 0, 255)  # Vert si attrapée, rouge sinon

def calculate_distance(point1, point2):
    """Calculer la distance euclidienne entre deux points"""
    return np.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)

def is_pinching(hand_landmarks, frame_width, frame_height):
    """
    Détecter si l'utilisateur fait un pincement (pouce + index)
    Retourne (is_pinching, pinch_x, pinch_y)
    """
    # Landmark 4 = bout du pouce, Landmark 8 = bout de l'index
    thumb_tip = hand_landmarks.landmark[4]
    index_tip = hand_landmarks.landmark[8]
    
    # Convertir en coordonnées pixel
    thumb_x = int(thumb_tip.x * frame_width)
    thumb_y = int(thumb_tip.y * frame_height)
    index_x = int(index_tip.x * frame_width)
    index_y = int(index_tip.y * frame_height)
    
    # Calculer la distance
    distance = calculate_distance((thumb_x, thumb_y), (index_x, index_y))
    
    # Point de pincement = milieu entre pouce et index
    pinch_x = (thumb_x + index_x) // 2
    pinch_y = (thumb_y + index_y) // 2
    
    # Seuil de pincement (ajustable)
    pinch_threshold = 40
    
    return distance < pinch_threshold, pinch_x, pinch_y

def overlay_transparent(background, overlay, x, y):
    """Superposer une image avec transparence"""
    h, w = overlay.shape[:2]
    
    # Vérifier les limites
    if x + w > background.shape[1]:
        w = background.shape[1] - x
        overlay = overlay[:, :w]
    if y + h > background.shape[0]:
        h = background.shape[0] - y
        overlay = overlay[:h, :]
    if x < 0 or y < 0:
        return background
    
    # Séparer les canaux
    if overlay.shape[2] == 4:
        overlay_rgb = overlay[:, :, :3]
        alpha = overlay[:, :, 3] / 255.0
        
        # Zone de destination
        roi = background[y:y+h, x:x+w]
        
        # Blending avec alpha
        for c in range(3):
            roi[:, :, c] = (alpha * overlay_rgb[:, :, c] + 
                           (1 - alpha) * roi[:, :, c])
        
        background[y:y+h, x:x+w] = roi
    else:
        background[y:y+h, x:x+w] = overlay
    
    return background

def draw_brick_with_border(frame, brick, glow_intensity=0.3):
    """Dessiner une brique avec bordure colorée et effets modernes"""
    x, y, w, h = brick.x, brick.y, brick.width, brick.height
    color = brick.border_color

    # Effet d'ombre portée sous la brique
    shadow_offset = 8 if brick.is_grabbed else 5
    shadow_color = (40, 40, 40)
    overlay_shadow = frame.copy()
    cv2.rectangle(overlay_shadow,
                 (x + shadow_offset, y + shadow_offset),
                 (x + w + shadow_offset, y + h + shadow_offset),
                 shadow_color, -1)
    frame = cv2.addWeighted(frame, 0.7, overlay_shadow, 0.3, 0)

    # Superposer l'image de la brique
    frame = overlay_transparent(frame, brick.img, x, y)

    # Bordure principale arrondie avec effet de profondeur
    thickness = 6 if brick.is_grabbed else 4

    # Bordure externe sombre pour profondeur
    cv2.rectangle(frame, (x-1, y-1), (x + w + 1, y + h + 1), (30, 30, 30), thickness + 2)

    # Bordure colorée principale
    cv2.rectangle(frame, (x, y), (x + w, y + h), color, thickness)

    # Bordure interne claire pour effet 3D
    if brick.is_grabbed:
        inner_color = tuple(min(c + 80, 255) for c in color)
        cv2.rectangle(frame, (x+3, y+3), (x + w - 3, y + h - 3), inner_color, 2)

    # Effet de glow amélioré (seulement si attrapée)
    if brick.is_grabbed:
        overlay = frame.copy()
        for i in range(4, 0, -1):
            alpha = 0.08 * i
            glow_color = tuple(min(c + 50, 255) for c in color)
            cv2.rectangle(overlay,
                         (x - i*4, y - i*4),
                         (x + w + i*4, y + h + i*4),
                         glow_color,
                         3)
        frame = cv2.addWeighted(frame, 0.75, overlay, 0.25, 0)

        # Particules scintillantes autour de la brique
        for _ in range(5):
            px = random.randint(x - 15, x + w + 15)
            py = random.randint(y - 15, y + h + 15)
            cv2.circle(frame, (px, py), 2, (255, 255, 255), -1)

    return frame

def main():
    """Application AR : Empilement de briques avec détection de main"""
    
    # Charger l'image de la brique
    brick_img = cv2.imread('./images/brique_created.png', cv2.IMREAD_UNCHANGED)
    
    if brick_img is None:
        print("❌ Erreur : Impossible de charger l'image de la brique")
        return
    
    print("✅ Image de brique chargée !")
    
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
    
    # Créer 3 briques à des positions aléatoires
    n_bricks = 3
    bricks = []
    brick_width = brick_img.shape[1]
    brick_height = brick_img.shape[0]
    
    random.seed(42)  # Pour avoir les mêmes positions à chaque lancement
    for i in range(n_bricks):
        # Position aléatoire mais dans la zone visible
        x = random.randint(50, frame_width - brick_width - 50)
        y = random.randint(100, frame_height - brick_height - 100)
        bricks.append(Brick(x, y, brick_img.copy()))
    
    print(f"🧱 {n_bricks} briques créées à des positions aléatoires !")
    print("✋ Pincez (pouce + index) pour attraper et déplacer les briques")
    print("🎮 Appuyez sur 'q' pour quitter")
    
    # Initialiser MediaPipe Hands
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )
    
    grabbed_brick = None
    offset_x = 0
    offset_y = 0
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("❌ Erreur de lecture de la frame")
            break
        
        # Flip horizontal pour effet miroir
        frame = cv2.flip(frame, 1)
        
        # Convertir en RGB pour MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Détecter les mains
        results = hands.process(rgb_frame)
        
        is_pinch = False
        pinch_x, pinch_y = 0, 0
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Dessiner les landmarks de la main
                mp_drawing.draw_landmarks(
                    frame, 
                    hand_landmarks, 
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                    mp_drawing.DrawingSpec(color=(0, 255, 255), thickness=2)
                )
                
                # Détecter le pincement
                is_pinch, pinch_x, pinch_y = is_pinching(hand_landmarks, frame_width, frame_height)
                
                # Visualiser le point de pincement avec effet moderne
                if is_pinch:
                    # Point de pincement avec effet de glow
                    cv2.circle(frame, (pinch_x, pinch_y), 18, (0, 255, 100), -1)
                    cv2.circle(frame, (pinch_x, pinch_y), 25, (0, 255, 100), 3)
                    cv2.circle(frame, (pinch_x, pinch_y), 12, (255, 255, 255), -1)
                    # Croix au centre
                    cv2.line(frame, (pinch_x - 5, pinch_y), (pinch_x + 5, pinch_y), (0, 0, 0), 2)
                    cv2.line(frame, (pinch_x, pinch_y - 5), (pinch_x, pinch_y + 5), (0, 0, 0), 2)
                else:
                    # Indicateur de visée désactivé
                    cv2.circle(frame, (pinch_x, pinch_y), 12, (100, 150, 255), 2)
                    cv2.circle(frame, (pinch_x, pinch_y), 8, (150, 200, 255), 1)
        
        # Gestion de l'interaction avec les briques
        if is_pinch:
            if grabbed_brick is None:
                # Chercher une brique à attraper
                for brick in bricks:
                    if brick.contains_point(pinch_x, pinch_y):
                        grabbed_brick = brick
                        grabbed_brick.set_grabbed(True)
                        # Calculer l'offset pour un déplacement fluide
                        offset_x = pinch_x - brick.x
                        offset_y = pinch_y - brick.y
                        print(f"🟢 Brique attrapée à ({brick.x}, {brick.y})")
                        break
            else:
                # Déplacer la brique attrapée
                grabbed_brick.x = pinch_x - offset_x
                grabbed_brick.y = pinch_y - offset_y
        else:
            # Relâcher la brique
            if grabbed_brick is not None:
                grabbed_brick.set_grabbed(False)
                print(f"🔴 Brique relâchée à ({grabbed_brick.x}, {grabbed_brick.y})")
                grabbed_brick = None
        
        # Afficher toutes les briques
        for brick in bricks:
            glow_intensity = 0.5 if brick.is_grabbed else 0.3
            frame = draw_brick_with_border(frame, brick, glow_intensity)
        
        # === INTERFACE UTILISATEUR MODERNE ===

        # Barre supérieure avec dégradé
        overlay_top = frame.copy()
        cv2.rectangle(overlay_top, (0, 0), (frame_width, 100), (20, 20, 20), -1)
        frame = cv2.addWeighted(frame, 0.7, overlay_top, 0.3, 0)

        # Titre avec effet moderne
        font = cv2.FONT_HERSHEY_DUPLEX
        title = "AR - EMPILEMENT DE BRIQUES"
        title_size = cv2.getTextSize(title, font, 1.0, 3)[0]
        title_x = (frame_width - title_size[0]) // 2

        # Ombre portée du titre
        cv2.putText(frame, title, (title_x + 3, 48), font, 1.0, (0, 0, 0), 5)
        # Dégradé de couleur (effet cyan-jaune)
        cv2.putText(frame, title, (title_x, 45), font, 1.0, (255, 200, 0), 3)

        # Barre décorative sous le titre
        cv2.rectangle(frame, (title_x, 55), (title_x + title_size[0], 58), (0, 255, 255), -1)

        # Panneau d'informations en haut à gauche avec fond semi-transparent
        panel_x, panel_y = 15, 70
        panel_w, panel_h = 220, 90
        overlay_panel = frame.copy()
        cv2.rectangle(overlay_panel, (panel_x, panel_y),
                     (panel_x + panel_w, panel_y + panel_h), (30, 30, 30), -1)
        frame = cv2.addWeighted(frame, 0.6, overlay_panel, 0.4, 0)
        cv2.rectangle(frame, (panel_x, panel_y),
                     (panel_x + panel_w, panel_y + panel_h), (0, 255, 255), 2)

        # Titre du panneau
        cv2.putText(frame, "LEGENDE", (panel_x + 10, panel_y + 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        # Légende avec icônes colorées
        cv2.circle(frame, (panel_x + 20, panel_y + 48), 8, (0, 0, 255), -1)
        cv2.circle(frame, (panel_x + 20, panel_y + 48), 9, (255, 255, 255), 1)
        cv2.putText(frame, "Libre", (panel_x + 38, panel_y + 53),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)

        cv2.circle(frame, (panel_x + 20, panel_y + 73), 8, (0, 255, 0), -1)
        cv2.circle(frame, (panel_x + 20, panel_y + 73), 9, (255, 255, 255), 1)
        cv2.putText(frame, "Attrapee", (panel_x + 38, panel_y + 78),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)

        # Barre inférieure avec fond semi-transparent
        overlay_bottom = frame.copy()
        cv2.rectangle(overlay_bottom, (0, frame_height - 85), (frame_width, frame_height),
                     (20, 20, 20), -1)
        frame = cv2.addWeighted(frame, 0.65, overlay_bottom, 0.35, 0)

        # Compteur de briques avec icône
        counter_text = f"Briques: {n_bricks}"
        cv2.putText(frame, counter_text, (25, frame_height - 50),
                   cv2.FONT_HERSHEY_DUPLEX, 0.8, (255, 200, 0), 2)
        cv2.putText(frame, counter_text, (23, frame_height - 52),
                   cv2.FONT_HERSHEY_DUPLEX, 0.8, (0, 0, 0), 3)

        # État du pincement avec indicateur visuel
        if grabbed_brick:
            status = "BRIQUE ATTRAPEE!"
            status_color = (0, 255, 100)
            # Indicateur lumineux qui pulse
            pulse_size = 8 + int(3 * abs(np.sin(cv2.getTickCount() / 300000000)))
            cv2.circle(frame, (25, frame_height - 17), pulse_size, status_color, -1)
        else:
            status = "Pincez pour attraper"
            status_color = (150, 200, 255)
            cv2.circle(frame, (25, frame_height - 17), 6, (100, 100, 100), -1)

        cv2.circle(frame, (25, frame_height - 17), 8, status_color, 2)
        cv2.putText(frame, status, (42, frame_height - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.65, status_color, 2)

        # Instructions avec icône
        quit_text = "Q = Quitter"
        cv2.putText(frame, quit_text, (frame_width - 155, frame_height - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
        cv2.rectangle(frame, (frame_width - 175, frame_height - 25),
                     (frame_width - 163, frame_height - 13), (200, 200, 200), 1)
        
        # Afficher le résultat
        cv2.imshow('AR - Empilement de Briques avec Landmark', frame)
        
        # Quitter avec 'q'
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("👋 Fermeture du programme...")
            break
    
    # Nettoyage
    hands.close()
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Programme terminé avec succès !")

if __name__ == "__main__":
    main()