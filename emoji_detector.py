import cv2
import numpy as np
import mediapipe as mp

mp_face_mesh = mp.solutions.face_mesh

class EmotionDetector:
    def __init__(self):
        self.emotion = "neutre"
        self.emoji = "Neutre"
        self.confidence = 0.0
    
    def detect_emotion(self, landmarks, w, h):
        lm = landmarks.landmark
        
        # BOUCHE - Landmarks optimaux
        ml_x, ml_y = int(lm[61].x*w), int(lm[61].y*h)
        mr_x, mr_y = int(lm[291].x*w), int(lm[291].y*h)
        mt_x, mt_y = int(lm[0].x*w), int(lm[0].y*h)  # Centre haut bouche
        mb_x, mb_y = int(lm[17].x*w), int(lm[17].y*h)  # Centre bas bouche
        
        # Largeur et hauteur bouche
        mw = abs(mr_x - ml_x)
        mh = abs(mb_y - mt_y)
        mar = mh / mw if mw > 5 else 0
        
        # Coins bouche pour détecter sourire (Y position)
        mouth_left_y = ml_y
        mouth_right_y = mr_y
        mouth_center_y = (mt_y + mb_y) // 2
        
        # Si les coins sont au-dessus du centre = sourire
        smile_curve = (mouth_left_y + mouth_right_y) / 2 - mouth_center_y
        
        # YEUX
        let_y = int(lm[159].y*h)
        leb_y = int(lm[145].y*h)
        ret_y = int(lm[386].y*h)
        reb_y = int(lm[374].y*h)
        
        leo = abs(let_y - leb_y)
        reo = abs(ret_y - reb_y)
        avg_eye = (leo + reo) / 2
        
        # SOURCILS
        left_brow_y = int(lm[70].y*h)
        left_eye_top_y = int(lm[159].y*h)
        brow_distance = left_eye_top_y - left_brow_y
        
        # DETECTION AMÉLIORÉE avec seuils plus sensibles
        
        # 1. SOURIRE (coins bouche remontent)
        if smile_curve < -5 and mw > 40:
            if mar > 0.2:  # Bouche ouverte + sourire
                self.emotion, self.emoji, self.confidence = "content", "CONTENT", 0.95
            else:
                self.emotion, self.emoji, self.confidence = "sourire", "SOURIRE", 0.9
        
        # 2. BOUCHE TRÈS OUVERTE
        elif mar > 0.4:
            if brow_distance > 30:
                self.emotion, self.emoji, self.confidence = "surprise", "SURPRISE", 0.9
            else:
                self.emotion, self.emoji, self.confidence = "etonne", "ETONNE", 0.85
        
        # 3. BOUCHE MOYENNEMENT OUVERTE
        elif mar > 0.25:
            self.emotion, self.emoji, self.confidence = "Oh!", "OH!", 0.8
        
        # 4. YEUX FERMÉS
        elif avg_eye < 4:
            self.emotion, self.emoji, self.confidence = "ferme", "FERME", 0.9
        
        # 5. CLIN D'OEIL
        elif abs(leo - reo) > 8:
            self.emotion, self.emoji, self.confidence = "clin", "CLIN", 0.85
        
        # 6. SOURCILS FRONCÉS
        elif brow_distance < 15:
            if mar < 0.1:
                self.emotion, self.emoji, self.confidence = "colere", "COLERE", 0.8
            else:
                self.emotion, self.emoji, self.confidence = "concentre", "CONCENTRE", 0.7
        
        # 7. TRISTE (bouche fermée, coins bas)
        elif smile_curve > 5 and mar < 0.12:
            self.emotion, self.emoji, self.confidence = "triste", "TRISTE", 0.75
        
        # 8. NEUTRE
        else:
            self.emotion, self.emoji, self.confidence = "neutre", "NEUTRE", 0.6
        
        return self.emotion, self.emoji, self.confidence

def draw_emoji_text(frame, text, x, y):
    """Afficher le texte de l'émotion avec design moderne"""
    pad = 25
    width = 220
    height = 90

    # Ombre portée du panneau
    shadow_offset = 6
    cv2.rectangle(frame, (x - pad + shadow_offset, y - pad + shadow_offset),
                 (x + width + pad + shadow_offset, y + height + pad + shadow_offset),
                 (30, 30, 30), -1)

    # Fond avec dégradé simulé (plusieurs rectangles)
    overlay = frame.copy()
    cv2.rectangle(overlay, (x - pad, y - pad),
                 (x + width + pad, y + height + pad), (245, 245, 255), -1)
    frame = cv2.addWeighted(frame, 0.3, overlay, 0.7, 0)

    # Bordure externe sombre
    cv2.rectangle(frame, (x - pad - 2, y - pad - 2),
                 (x + width + pad + 2, y + height + pad + 2), (40, 40, 40), 4)

    # Bordure colorée principale
    cv2.rectangle(frame, (x - pad, y - pad),
                 (x + width + pad, y + height + pad), (100, 150, 255), 5)

    # Barre de titre décorative
    cv2.rectangle(frame, (x - pad, y - pad),
                 (x + width + pad, y - pad + 25), (100, 150, 255), -1)
    cv2.putText(frame, "EMOTION", (x - pad + 8, y - pad + 18),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)

    # Texte de l'émotion avec ombre
    cv2.putText(frame, text, (x + 12, y + 57),
               cv2.FONT_HERSHEY_DUPLEX, 1.3, (0, 0, 0), 4)
    cv2.putText(frame, text, (x + 10, y + 55),
               cv2.FONT_HERSHEY_DUPLEX, 1.3, (50, 50, 200), 3)

def draw_info_bar(frame, emotion, conf, x, y):
    """Barre de confiance avec design moderne"""
    # Panneau de fond pour la barre de confiance
    panel_w, panel_h = 250, 75
    overlay = frame.copy()
    cv2.rectangle(overlay, (x - 10, y - 10),
                 (x + panel_w, y + panel_h), (30, 30, 30), -1)
    frame = cv2.addWeighted(frame, 0.5, overlay, 0.5, 0)
    cv2.rectangle(frame, (x - 10, y - 10),
                 (x + panel_w, y + panel_h), (100, 150, 255), 3)

    # Titre de l'émotion
    cv2.putText(frame, emotion.upper(), (x, y + 18),
               cv2.FONT_HERSHEY_DUPLEX, 0.65, (0, 0, 0), 3)
    cv2.putText(frame, emotion.upper(), (x - 1, y + 17),
               cv2.FONT_HERSHEY_DUPLEX, 0.65, (255, 255, 255), 2)

    # Barre de confiance
    bw, bh = 220, 20
    bar_x, bar_y = x, y + 28

    # Fond de la barre
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bw, bar_y + bh),
                 (50, 50, 50), -1)
    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bw, bar_y + bh),
                 (100, 100, 100), 2)

    # Calcul de la largeur de progression
    cw = int(conf * bw)

    # Couleur selon confiance avec dégradé
    if conf > 0.8:
        col = (0, 255, 100)
        label = "EXCELLENT"
    elif conf > 0.6:
        col = (0, 200, 255)
        label = "BON"
    else:
        col = (0, 100, 255)
        label = "MOYEN"

    # Remplissage de la barre avec effet
    if cw > 0:
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + cw, bar_y + bh), col, -1)

        # Effet de brillance sur la barre
        overlay_bar = frame.copy()
        cv2.rectangle(overlay_bar, (bar_x, bar_y),
                     (bar_x + cw, bar_y + bh // 2), (255, 255, 255), -1)
        frame = cv2.addWeighted(frame, 0.85, overlay_bar, 0.15, 0)

    # Pourcentage et label
    percent_text = f"{int(conf * 100)}%"
    cv2.putText(frame, percent_text, (bar_x + bw // 2 - 25, bar_y + 15),
               cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 2)

    # Indicateur de qualité
    cv2.putText(frame, label, (x, y + 60),
               cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 1)

def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Erreur camera")
        return
    
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)
    
    fw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    fh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print("Camera activee!")
    print("Faites des expressions!")
    
    # Configuration moins stricte pour meilleure détection
    fm = mp_face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,  # Réactivé pour précision
        min_detection_confidence=0.5,  # Réduit
        min_tracking_confidence=0.5
    )
    
    det = EmotionDetector()
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame = cv2.flip(frame, 1)
        
        # Traiter chaque frame pour réactivité
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = fm.process(rgb)
        
        # === INTERFACE UTILISATEUR MODERNE ===

        # Barre supérieure avec dégradé
        overlay_top = frame.copy()
        cv2.rectangle(overlay_top, (0, 0), (fw, 90), (20, 20, 30), -1)
        frame = cv2.addWeighted(frame, 0.65, overlay_top, 0.35, 0)

        # Titre avec effet moderne
        title = "DETECTEUR D'EMOTIONS"
        title_size = cv2.getTextSize(title, cv2.FONT_HERSHEY_DUPLEX, 1.1, 3)[0]
        title_x = (fw - title_size[0]) // 2

        # Ombre portée du titre
        cv2.putText(frame, title, (title_x + 3, 48),
                   cv2.FONT_HERSHEY_DUPLEX, 1.1, (0, 0, 0), 5)
        # Titre principal avec dégradé cyan-magenta
        cv2.putText(frame, title, (title_x, 45),
                   cv2.FONT_HERSHEY_DUPLEX, 1.1, (255, 100, 200), 3)

        # Ligne décorative sous le titre
        cv2.rectangle(frame, (title_x, 58), (title_x + title_size[0], 61),
                     (100, 150, 255), -1)

        if res.multi_face_landmarks:
            for fl in res.multi_face_landmarks:
                # Détecter l'émotion
                emo, emj, conf = det.detect_emotion(fl, fw, fh)

                # Position à droite du visage
                fcx = int(fl.landmark[1].x * fw)
                fcy = int(fl.landmark[1].y * fh)

                # Dessiner le contour du visage avec effet
                face_points = []
                face_indices = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
                               397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
                               172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]

                for idx in face_indices:
                    x = int(fl.landmark[idx].x * fw)
                    y = int(fl.landmark[idx].y * fh)
                    face_points.append((x, y))

                # Contour du visage avec glow
                if len(face_points) > 0:
                    face_points_array = np.array(face_points, np.int32)
                    overlay_face = frame.copy()
                    cv2.polylines(overlay_face, [face_points_array], True,
                                 (100, 200, 255), 3)
                    frame = cv2.addWeighted(frame, 0.7, overlay_face, 0.3, 0)

                # Point central du visage avec effet pulsant
                pulse = int(3 * abs(np.sin(cv2.getTickCount() / 500000000)))
                cv2.circle(frame, (fcx, fcy), 10 + pulse, (0, 255, 150), -1)
                cv2.circle(frame, (fcx, fcy), 6, (255, 255, 255), -1)
                cv2.circle(frame, (fcx, fcy), 13 + pulse, (0, 255, 150), 2)

                # Emoji à droite du visage
                ex = min(fw - 280, fcx + 100)
                ey = max(90, fcy - 40)

                # Afficher l'émotion en texte
                draw_emoji_text(frame, emj, ex, ey)

                # Info en dessous
                draw_info_bar(frame, emo, conf, ex, ey + 120)

        else:
            # Panneau d'avertissement stylisé
            warn_w, warn_h = 400, 100
            warn_x = (fw - warn_w) // 2
            warn_y = (fh - warn_h) // 2

            overlay_warn = frame.copy()
            cv2.rectangle(overlay_warn, (warn_x, warn_y),
                         (warn_x + warn_w, warn_y + warn_h), (30, 30, 50), -1)
            frame = cv2.addWeighted(frame, 0.5, overlay_warn, 0.5, 0)
            cv2.rectangle(frame, (warn_x, warn_y),
                         (warn_x + warn_w, warn_y + warn_h), (255, 100, 100), 4)

            # Icône d'avertissement
            cv2.circle(frame, (warn_x + 50, warn_y + 50), 25, (255, 100, 100), 3)
            cv2.putText(frame, "!", (warn_x + 40, warn_y + 65),
                       cv2.FONT_HERSHEY_DUPLEX, 1.5, (255, 100, 100), 3)

            # Message
            cv2.putText(frame, "Aucun visage detecte",
                       (warn_x + 90, warn_y + 60),
                       cv2.FONT_HERSHEY_DUPLEX, 0.8, (255, 200, 200), 2)

        # Barre inférieure avec fond semi-transparent
        overlay_bottom = frame.copy()
        cv2.rectangle(overlay_bottom, (0, fh - 70), (fw, fh), (20, 20, 30), -1)
        frame = cv2.addWeighted(frame, 0.65, overlay_bottom, 0.35, 0)

        # Instructions avec icônes
        inst_y = fh - 45
        cv2.putText(frame, "Souriez, ouvrez la bouche, faites des grimaces!",
                   (25, inst_y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 255), 2)

        # Indicateur visuel pour les instructions
        cv2.circle(frame, (10, inst_y - 5), 5, (0, 255, 200), -1)

        # Bouton quitter
        cv2.putText(frame, "Q = Quitter", (fw - 145, fh - 15),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
        cv2.rectangle(frame, (fw - 170, fh - 35), (fw - 158, fh - 23),
                     (200, 200, 200), 2)
        
        cv2.imshow('Detecteur Emotions', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    fm.close()
    cap.release()
    cv2.destroyAllWindows()
    print("Termine!")

if __name__ == "__main__":
    main()