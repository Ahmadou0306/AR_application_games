# AR Application Games - Guide Pratique

## Qu'est-ce que la Réalité Augmentée (AR) ?

La RA superpose des éléments virtuels sur le monde réel en temps réel. Ce projet démontre une **AR sans marqueur** utilisant la détection de squelette (mains/visage) - pas besoin d'images ou de QR codes.

**Avantages pour vos projets :**
- Interactions naturelles et intuitives
- Pas de hardware spécialisé (webcam suffit)
- Applications gaming, éducation, médical, etc.

---

## Architecture du Projet

```
AR_application_games/
├── emoji_detector.py        # Détection d'émotions faciales
├── gun_hands.py             # Jeu de tir avec gestes
├── empile_block.py          # Manipulation de briques
├── manipulation_organe.py   # Manipulation 3D d'organes
├── requirements.txt
└── images/                  # Assets (sprites, modèles 3D)
```

---

## Librairies Clés

| Librairie | Usage |
|-----------|-------|
| **MediaPipe** | Détection landmarks mains (21 pts) / visage (468 pts) |
| **OpenCV** | Capture vidéo, rendu 2D, overlays |
| **PyOpenGL** | Rendu 3D pour modèles GLB |
| **trimesh** | Chargement modèles 3D |
| **NumPy** | Calculs géométriques |

### Installation
```bash
pip install -r requirements.txt
```

---

## Méthodes AR Essentielles

### 1. Détection de Gestes (Pincement)
```python
def is_pinching(hand_landmarks, w, h):
    thumb = hand_landmarks.landmark[4]
    index = hand_landmarks.landmark[8]
    distance = sqrt((thumb.x - index.x)**2 + (thumb.y - index.y)**2) * w
    return distance < 40  # Seuil en pixels
```

### 2. Reconnaissance d'Émotions
```python
def detect_emotion(landmarks, w, h):
    # Ratio d'ouverture bouche
    mouth_open = landmarks[0].y - landmarks[17].y
    mar = mouth_open / mouth_width

    if mar > 0.4:
        return "Surprise"
```

### 3. Overlay Transparent
```python
def overlay_transparent(background, overlay, x, y):
    alpha = overlay[:, :, 3] / 255.0
    for c in range(3):
        roi[c] = alpha * overlay[c] + (1 - alpha) * background[c]
```

### 4. Détection Finger Gun
```python
def is_finger_gun(hand_landmarks):
    index_extended = landmarks[8].y < landmarks[6].y
    others_retracted = landmarks[12].y > landmarks[10].y
    return index_extended and others_retracted
```

---

## Applications Détaillées

### `emoji_detector.py` - Détection d'Émotions
- **Technique:** Analyse géométrique des landmarks faciaux
- **Émotions:** Sourire, Surprise, Colère, Tristesse, Clin d'oeil
- **Calculs:** Ratio bouche, distance sourcils, asymétrie yeux

### `gun_hands.py` - Jeu de Tir
- **Gestes:** Index étendu (tir), Pouce levé (recharge)
- **Physique:** Trajectoire laser avec angle `arctan2(dy, dx)`
- **Collision:** Distance euclidienne < rayon cible

### `empile_block.py` - Manipulation d'Objets
- **Interaction:** Pincement pour grab, drag-and-drop
- **Feedback:** Changement couleur, ombres, particules

### `manipulation_organe.py` - 3D Interactif
- **Gestes:**
  - Poing fermé → Sélection
  - Index seul → Déplacement
  - Main ouverte → Rotation
- **3D:** Chargement GLB, rendu OpenGL split-screen

---

## Patterns Techniques Importants

### Boucle Principale AR
```python
while True:
    ret, frame = cap.read()
    frame = cv2.flip(frame, 1)  # Effet miroir

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = detector.process(rgb)

    if results.multi_hand_landmarks:
        # Traiter gestes
        pass

    cv2.imshow('AR App', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break
```

### Conversion Coordonnées
```python
# MediaPipe → Pixels
x_px = int(landmark.x * frame_width)
y_px = int(landmark.y * frame_height)
```

### Effets Visuels (Glow)
```python
overlay = frame.copy()
cv2.circle(overlay, center, radius, color, -1)
frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
```

---

## Configuration MediaPipe

```python
# Mains
mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)

# Visage
mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5
)
```

---

## Points Clés pour votre TP

1. **Landmarks sont normalisés (0-1)** - Multipliez par dimensions frame
2. **Flip horizontal** - Pour effet miroir naturel
3. **Seuils à ajuster** - Distance pincement, angles, etc. selon conditions
4. **Performance** - Sautez des frames (`if frame_count % 2 == 0`)
5. **Cleanup** - Fermez caméra et détecteurs en fin

---

## Lancer les Applications

```bash
python emoji_detector.py
python gun_hands.py
python empile_block.py
python manipulation_organe.py
```

**Contrôles:** `Q` pour quitter

---

## Ressources

- [MediaPipe Hands](https://google.github.io/mediapipe/solutions/hands.html)
- [MediaPipe Face Mesh](https://google.github.io/mediapipe/solutions/face_mesh.html)
- [OpenCV Documentation](https://docs.opencv.org/)
