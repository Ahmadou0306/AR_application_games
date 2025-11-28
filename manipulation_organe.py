"""
Version avec DÉTECTION AMÉLIORÉE
- Système de gestes plus fiable
- Détection robuste et intuitive
"""

import cv2
import numpy as np
import mediapipe as mp
import math
import sys

try:
    import pygame
    from pygame.locals import *
    from OpenGL.GL import *
    from OpenGL.GLU import *
    import trimesh
except ImportError:
    print("❌ pip install pygame PyOpenGL trimesh")
    exit(1)


# ═══════════════════════════════════════════════════════════════
#                    CONSTANTES DE CONFIGURATION
# ═══════════════════════════════════════════════════════════════

WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 500

DETECTION_SKIP_FRAMES = 2  # Plus fréquent pour meilleure réactivité
TARGET_FPS = 30

# === ACTIVATION DES FONCTIONNALITÉS ===
ENABLE_ZOOM = False  # True = Zoom actif | False = Zoom désactivé

# === SENSIBILITÉS ===
DEPTH_SENSITIVITY = 20
ROTATION_SENSITIVITY = 300
MOVE_SCALE = 7

OUTLINE_WIDTH = 2.0
OUTLINE_ALPHA = 0.3

COLOR_OUTLINE = (0, 255, 100)
COLOR_BACKGROUND_3D = (0.08, 0.08, 0.12)

# ═══════════════════════════════════════════════════════════════


class Object3D:
    """Objet 3D optimisé"""
    def __init__(self, name, glb_path, position, scale=1.0):
        self.name = name
        self.position = np.array(position, dtype=float)
        self.rotation = np.array([0.0, 0.0, 0.0])
        self.scale = scale
        self.mesh = None
        self.selected = False
        self.color = [1.0, 0.8, 0.5]
        self.display_list = None
        self.outline_display_list = None
        self.load_glb(glb_path)
        
    def load_glb(self, path):
        """Charge et optimise le GLB"""
        try:
            print(f"  📦 {self.name}...", end=" ", flush=True)
            mesh = trimesh.load(path, force='mesh')
            
            original_verts = len(mesh.vertices)
            
            if original_verts > 5000:
                print(f"({original_verts}v→", end="", flush=True)
                target_faces = min(len(mesh.faces), 5000)
                step = max(1, len(mesh.faces) // target_faces)
                mesh.faces = mesh.faces[::step]
                mesh.remove_unreferenced_vertices()
                print(f"{len(mesh.vertices)}v)", end=" ", flush=True)
            
            size = max(mesh.bounds[1] - mesh.bounds[0])
            if size > 0:
                mesh.apply_scale(2.0 / size)
            mesh.vertices -= mesh.centroid
            mesh.fix_normals()
            
            self.mesh = mesh
            print(f"✓")
            return True
            
        except Exception as e:
            print(f"❌ {e}")
            self.mesh = trimesh.creation.box(extents=[1, 1, 1])
            return False
    
    def create_display_lists(self):
        """Crée les display lists"""
        if self.mesh is None:
            return
            
        if self.display_list is None:
            self.display_list = glGenLists(1)
            glNewList(self.display_list, GL_COMPILE)
            glBegin(GL_TRIANGLES)
            for face in self.mesh.faces:
                for vid in face:
                    glNormal3fv(self.mesh.vertex_normals[vid])
                    glVertex3fv(self.mesh.vertices[vid])
            glEnd()
            glEndList()
        
        if self.outline_display_list is None:
            self.outline_display_list = glGenLists(1)
            glNewList(self.outline_display_list, GL_COMPILE)
            
            edges = set()
            for face in self.mesh.faces:
                for i in range(3):
                    edge = tuple(sorted([face[i], face[(i+1)%3]]))
                    edges.add(edge)
            
            glBegin(GL_LINES)
            for edge in edges:
                glVertex3fv(self.mesh.vertices[edge[0]])
                glVertex3fv(self.mesh.vertices[edge[1]])
            glEnd()
            glEndList()
    
    def render(self, render_outline=False):
        """Rendu optimisé"""
        glPushMatrix()
        
        glTranslatef(*self.position)
        glRotatef(self.rotation[0], 1, 0, 0)
        glRotatef(self.rotation[1], 0, 1, 0)
        glRotatef(self.rotation[2], 0, 0, 1)
        glScalef(self.scale, self.scale, self.scale)
        
        if render_outline:
            glDisable(GL_LIGHTING)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(
                COLOR_OUTLINE[0]/255, 
                COLOR_OUTLINE[1]/255, 
                COLOR_OUTLINE[2]/255,
                OUTLINE_ALPHA
            )
            glLineWidth(OUTLINE_WIDTH)
            if self.outline_display_list:
                glCallList(self.outline_display_list)
            glDisable(GL_BLEND)
            glEnable(GL_LIGHTING)
        else:
            if self.selected:
                glColor3f(1.0, 0.95, 0.4)
            else:
                glColor3f(*self.color)
            
            if self.display_list:
                glCallList(self.display_list)
        
        glPopMatrix()


class ImprovedHandController:
    """Contrôleur avec détection améliorée"""
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
            model_complexity=0
        )
        
        # Historique pour lissage
        self.gesture_history = []
        self.history_size = 3
        
    def get_finger_states(self, hand):
        """Détecte l'état de chaque doigt (levé ou baissé)"""
        states = []
        
        # Pouce (différent des autres)
        thumb_tip = hand.landmark[4]
        thumb_ip = hand.landmark[3]
        thumb_extended = thumb_tip.x < thumb_ip.x - 0.05  # Main droite
        states.append(thumb_extended)
        
        # Autres doigts
        finger_tips = [8, 12, 16, 20]  # Index, majeur, annulaire, auriculaire
        finger_pips = [6, 10, 14, 18]
        
        for tip_id, pip_id in zip(finger_tips, finger_pips):
            tip = hand.landmark[tip_id]
            pip = hand.landmark[pip_id]
            # Doigt levé si le bout est plus haut que l'articulation
            extended = tip.y < pip.y - 0.03
            states.append(extended)
        
        return states  # [pouce, index, majeur, annulaire, auriculaire]
    
    def detect_gesture(self, hand):
        """
        Détecte le geste avec un système plus fiable:
        - POING FERMÉ (0 doigts) = SÉLECTION
        - INDEX SEUL (1 doigt) = DÉPLACEMENT  
        - MAIN OUVERTE (4-5 doigts) = ROTATION
        """
        states = self.get_finger_states(hand)
        extended_count = sum(states)
        
        # Patterns spécifiques
        thumb, index, middle, ring, pinky = states
        
        # POING FERMÉ = Sélection (aucun doigt levé)
        if extended_count == 0:
            return "SELECT"
        
        # INDEX SEUL = Déplacement
        if extended_count == 1 and index:
            return "MOVE"
        
        # INDEX + MAJEUR = Déplacement aussi (plus facile à maintenir)
        if extended_count == 2 and index and middle:
            return "MOVE"
        
        # MAIN OUVERTE (4-5 doigts) = Rotation
        if extended_count >= 4:
            return "ROTATE"
        
        # Par défaut, pas de geste reconnu
        return "NONE"
    
    def smooth_gesture(self, current_gesture):
        """Lisse les gestes pour éviter les faux positifs"""
        self.gesture_history.append(current_gesture)
        
        if len(self.gesture_history) > self.history_size:
            self.gesture_history.pop(0)
        
        # Retourner le geste le plus fréquent
        if len(self.gesture_history) >= 2:
            # Compter les occurrences
            from collections import Counter
            most_common = Counter(self.gesture_history).most_common(1)[0][0]
            return most_common
        
        return current_gesture
    
    def process(self, frame):
        """Traitement avec détection améliorée"""
        small = cv2.resize(frame, (320, 240))
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.hands.process(rgb)
        
        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            
            # Détecter le geste
            raw_gesture = self.detect_gesture(hand)
            gesture = self.smooth_gesture(raw_gesture)
            
            # Profondeur
            depth = sum([lm.z for lm in hand.landmark]) / len(hand.landmark)
            
            # Position de l'index (pour déplacement)
            index_pos = hand.landmark[8]
            
            # Position du centre de la main (pour rotation)
            center_x = sum([lm.x for lm in hand.landmark]) / len(hand.landmark)
            center_y = sum([lm.y for lm in hand.landmark]) / len(hand.landmark)
            
            return frame, {
                'gesture': gesture,
                'index_position': np.array([index_pos.x, index_pos.y, index_pos.z]),
                'hand_center': np.array([center_x, center_y, 0]),
                'depth': depth,
                'finger_count': sum(self.get_finger_states(hand))
            }
        
        return frame, None


class ImprovedARApp:
    """Application avec gestes améliorés"""
    def __init__(self, glb_files):
        self.width = WINDOW_WIDTH
        self.height = WINDOW_HEIGHT
        self.video_width = WINDOW_WIDTH // 2
        self.gl_width = WINDOW_WIDTH // 2
        
        print("🎥 Caméra...", end=" ", flush=True)
        self.cap = cv2.VideoCapture(0)

        # Résolution HD 720p pour meilleure qualité
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        # Paramètres de qualité améliorés
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 1)  # Autofocus activé
        self.cap.set(cv2.CAP_PROP_BRIGHTNESS, 0.5)  # Luminosité
        self.cap.set(cv2.CAP_PROP_CONTRAST, 0.5)  # Contraste
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        if not self.cap.isOpened():
            print("❌")
            sys.exit(1)
        print("✓")
        
        print("🤖 MediaPipe...", end=" ", flush=True)
        self.controller = ImprovedHandController()
        print("✓")
        
        self.glb_files = glb_files
        self.objects = []
        self.selected = None
        self.show_help = True
        self.prev_hand_pos = None
        self.frame_count = 0
        self.base_depth = None
        self.current_gesture = "NONE"
        self.last_valid_hand = None  # Garder le dernier état de la main
        
    def init_3d(self):
        """OpenGL"""
        print("🎨 OpenGL...", end=" ", flush=True)
        
        pygame.init()
        self.screen = pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL)
        pygame.display.set_caption("AR GLB - Détection Améliorée")
        
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
        glCullFace(GL_BACK)
        
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        
        glLightfv(GL_LIGHT0, GL_POSITION, [5, 5, 5, 1])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.4, 0.4, 0.4, 1])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.9, 0.9, 0.9, 1])
        
        glClearColor(*COLOR_BACKGROUND_3D, 1.0)
        
        print("✓")
        
    def load_objects(self):
        """Charge les objets"""
        print("\n📦 Chargement:")
        positions = [[-2.0, 0, 0], [2.0, 0, 0]]
        colors = [[1.0, 0.75, 0.85], [0.95, 0.4, 0.4]]
        
        for i, (path, pos, col) in enumerate(zip(self.glb_files, positions, colors)):
            obj = Object3D(f"Obj{i+1}", path, pos)
            obj.color = col
            self.objects.append(obj)
        
        print("\n💾 Display lists...", end=" ", flush=True)
        for obj in self.objects:
            obj.create_display_lists()
        print("✓")
        
    def select_object(self, screen_pos):
        """Sélection"""
        for obj in self.objects:
            obj.selected = False
        
        closest = None
        min_dist = 300
        
        for obj in self.objects:
            obj_x = (obj.position[0] + 3.5) / 7 * self.video_width
            dist = abs(screen_pos[0] - obj_x)
            
            if dist < min_dist:
                min_dist = dist
                closest = obj
        
        if closest:
            closest.selected = True
            self.selected = closest
            self.base_depth = None
    
    def update_selected(self, hand):
        """Mise à jour avec gestes améliorés"""
        if not self.selected or not hand:
            return
        
        gesture = hand['gesture']
        self.current_gesture = gesture
        
        # MOVE = Déplacement avec index
        if gesture == "MOVE":
            p = hand['index_position']
            self.selected.position[0] = (p[0] - 0.5) * MOVE_SCALE
            self.selected.position[1] = -(p[1] - 0.5) * (MOVE_SCALE - 1)
        
        # ROTATE = Rotation avec main ouverte
        elif gesture == "ROTATE" and self.prev_hand_pos is not None:
            center = hand['hand_center']
            dx = (center[0] - self.prev_hand_pos[0]) * ROTATION_SENSITIVITY
            dy = (center[1] - self.prev_hand_pos[1]) * ROTATION_SENSITIVITY
            self.selected.rotation[1] += dx
            self.selected.rotation[0] += dy * 0.5
            self.prev_hand_pos = center
        else:
            self.prev_hand_pos = hand['hand_center']
        
        # ZOOM = Actif SEULEMENT si activé ET si on n'est PAS en rotation
        if ENABLE_ZOOM and self.selected and gesture != "ROTATE":
            if self.base_depth is None:
                self.base_depth = hand['depth']
            
            depth_change = hand['depth'] - self.base_depth
            scale_factor = 1.0 - (depth_change * DEPTH_SENSITIVITY)
            self.selected.scale = np.clip(scale_factor, 0.3, 3.0)
        elif gesture == "ROTATE":
            # Reset la profondeur de base quand on commence à tourner
            self.base_depth = None
    
    def render_3d_scene(self):
        """Rendu 3D"""
        glViewport(self.video_width, 0, self.gl_width, self.height)
        
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, self.gl_width/self.height, 0.1, 50.0)
        
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glTranslatef(0, 0, -7)
        
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        for obj in self.objects:
            obj.render(render_outline=False)
        
        if self.selected:
            self.selected.render(render_outline=True)
    
    def render_video_overlay(self, frame, hand, fps):
        """Interface vidéo"""
        frame_resized = cv2.resize(frame, (self.video_width, self.height))
        
        # FPS
        fps_color = (0, 255, 0) if fps > 20 else (0, 200, 255) if fps > 15 else (0, 0, 255)
        cv2.rectangle(frame_resized, (5, 5), (100, 40), (20, 20, 20), -1)
        cv2.putText(frame_resized, f"FPS: {fps:.0f}", (15, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, fps_color, 2)
        
        # Geste actuel (pour debug) - Afficher uniquement si main détectée
        if hand:
            gesture_text = {
                "SELECT": "SELECTION",
                "MOVE": "DEPLACEMENT",
                "ROTATE": "ROTATION",
                "NONE": "En attente..."
            }.get(self.current_gesture, "?")
            
            # Couleur selon le geste
            gesture_colors = {
                "SELECT": (255, 100, 255),  # Magenta
                "MOVE": (100, 255, 100),    # Vert
                "ROTATE": (255, 200, 100),  # Orange
                "NONE": (150, 150, 150)     # Gris
            }
            color = gesture_colors.get(self.current_gesture, (100, 255, 255))
            
            cv2.rectangle(frame_resized, (5, 45), (220, 80), (30, 30, 40), -1)
            cv2.putText(frame_resized, f"Geste: {gesture_text}", (15, 68),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Panneau d'aide
        if self.show_help:
            help_w = 260
            help_h = 140
            y_start = 90
            
            overlay = frame_resized.copy()
            cv2.rectangle(overlay, (10, y_start), (10+help_w, y_start+help_h), (25, 25, 35), -1)
            cv2.addWeighted(overlay, 0.85, frame_resized, 0.15, 0, frame_resized)
            cv2.rectangle(frame_resized, (10, y_start), (10+help_w, y_start+help_h), (80, 80, 90), 2)
            
            cv2.putText(frame_resized, "CONTROLES", (20, y_start+25),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 255, 255), 2)
            
            controls = [
                "Poing ferme: Selectionner",
                "Index seul: Deplacer",
                "Main ouverte: Rotation",
            ]
            
            # Ajouter le zoom seulement s'il est activé
            if ENABLE_ZOOM:
                controls.append("Profondeur: Zoom*")
                controls.append("*pas actif en rotation")
            else:
                controls.append("Zoom: DESACTIVE")
            
            y = y_start + 50
            for i, ctrl in enumerate(controls):
                # Gris pour les notes
                if ctrl.startswith("*") or ctrl.startswith("Zoom: DESACTIVE"):
                    color = (120, 120, 120)
                    size = 0.35
                else:
                    color = (200, 200, 200)
                    size = 0.4
                    
                cv2.putText(frame_resized, ctrl, (20, y),
                           cv2.FONT_HERSHEY_SIMPLEX, size, color, 1)
                y += 22
        
        cv2.putText(frame_resized, "ESPACE: Aide | Q: Quitter", 
                   (10, self.height-10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (120, 120, 120), 1)
        
        # Convertir pour OpenGL
        frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
        frame_flipped = cv2.flip(frame_rgb, 0)
        
        glViewport(0, 0, self.video_width, self.height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, self.video_width, 0, self.height, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glRasterPos2i(0, 0)
        glDrawPixels(self.video_width, self.height, GL_RGB, GL_UNSIGNED_BYTE, frame_flipped)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
    
    def run(self):
        """Boucle principale"""
        print("\n" + "="*50)
        print("🚀 AR GLB - DÉTECTION AMÉLIORÉE")
        print("="*50)
        
        self.init_3d()
        self.load_objects()
        
        print("\n✅ PRÊT!\n")
        print("📋 CONTRÔLES AMÉLIORÉS:")
        print("   ✊ POING FERMÉ → Sélectionner objet")
        print("   ☝️  INDEX SEUL → Déplacer")
        print("   ✋ MAIN OUVERTE (4-5 doigts) → Rotation")
        
        if ENABLE_ZOOM:
            print("   📏 Profondeur → Zoom (sauf en rotation)")
        else:
            print("   📏 Zoom → DÉSACTIVÉ")
        
        print()
        
        clock = pygame.time.Clock()
        running = True
        
        import time
        last_time = time.time()
        fps = 0
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_q, pygame.K_ESCAPE):
                        running = False
                    elif event.key == pygame.K_SPACE:
                        self.show_help = not self.show_help
            
            ret, frame = self.cap.read()
            if not ret:
                continue
            
            frame = cv2.flip(frame, 1)
            
            # Détection plus fréquente
            hand = None
            if self.frame_count % DETECTION_SKIP_FRAMES == 0:
                frame, hand = self.controller.process(frame)
                if hand:
                    self.last_valid_hand = hand  # Garder le dernier état valide
            else:
                # Utiliser le dernier état connu entre les détections
                hand = self.last_valid_hand
            
            # Sélection avec poing fermé
            if hand and hand['gesture'] == "SELECT":
                x = int(hand['hand_center'][0] * self.video_width)
                self.select_object([x, 0])
            
            # Manipulation
            if hand and self.selected:
                self.update_selected(hand)
            
            # Rendu
            self.render_3d_scene()
            
            # FPS
            current_time = time.time()
            fps = 0.9 * fps + 0.1 * (1.0 / max(current_time - last_time, 0.001))
            last_time = current_time
            
            self.render_video_overlay(frame, hand, fps)
            
            pygame.display.flip()
            
            self.frame_count += 1
            clock.tick(TARGET_FPS)
        
        print("\n🔒 Fermeture...")
        self.cap.release()
        pygame.quit()
        print("✓")


def main():
    GLB_FILES = [
        "./images/human_brain.glb",
        "./images/realistic_human_heart.glb"
    ]
    
    import os
    for path in GLB_FILES:
        if not os.path.exists(path):
            print(f"❌ {path}")
            return
    
    print("\n✨ SYSTÈME DE DÉTECTION AMÉLIORÉ")
    print(f"⚙️  Résolution: {WINDOW_WIDTH}x{WINDOW_HEIGHT}")
    print(f"⚙️  Zoom par profondeur: {'ACTIVÉ ✓' if ENABLE_ZOOM else 'DÉSACTIVÉ ✗'}\n")
    
    try:
        app = ImprovedARApp(GLB_FILES)
        app.run()
    except KeyboardInterrupt:
        print("\n⚠️  Interrompu")


if __name__ == "__main__":
    main()