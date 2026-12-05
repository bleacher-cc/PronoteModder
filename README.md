# PronoteModder

Outil de personnalisation visuelle et d'optimisation pour **Pronote Mobile** (Android), avec interface graphique Python (`tkinter`) et déploiement direct sur téléphone via **ADB**.

---

## Avant / Après

| Avant (Pronote d'origine) | Après (PronoteModder — Thème Gris Neutre) |
| :---: | :---: |
| ![Avant](before.png) | ![Après](after.png) |

## Aperçu des thèmes

> Les captures d'écran ont été anonymisées (nom/prénom masqués) pour la publication.

| Gris Neutre | Rose Pastel | Bleu Nuit | Vert Émeraude | Violet Améthyste |
| :---: | :---: | :---: | :---: | :---: |
| ![Gris](gray_home.png) | ![Rose](pink_home.png) | ![Bleu](blue_home.png) | ![Vert](green_home.png) | ![Violet](purple_home.png) |

---

## Contenu du dossier

- `pronote_modder.py` — Script Python avec interface graphique (choix du thème, cases à cocher, build, signature et installation ADB en un clic).
- `assets/rebuilt.apk` — APK de base unifié (sans split APK) prêt à être patché.
- `assets/index.html` — Page d'entrée Cordova qui charge `js/PronoteModder-mod.js`.
- `assets/PronoteModder.jks` — Keystore utilisé pour signer l'APK généré (`alias: PronoteModder`).
- `before.png` & `after.png` — Captures comparatives avant / après.

---

## Compatibilité

- Hôte : Windows (Python 3 + tkinter). Les outils sont détectés automatiquement (dépendances intégrées, SDK Android, `PATH`), donc portable sur la plupart des machines.
- Cible : Android 5.0+ (l'APK de base définit le `minSdk` ; le patch ne le modifie pas). Testé via `adb install -r` sur appareil physique.

## Prérequis

1. **Python 3** installé sur Windows (aucun module `pip` externe requis, `tkinter` est inclus).
2. **ADB** accessible dans le `PATH` (avec le **Débogage USB** activé sur le téléphone).
3. Les outils Android (`zipalign.exe`, `apksigner.bat`, `jre`) placés dans le dossier `dependencies/` à la racine du projet (détection automatique, sans chemin codé en dur).

---

## Utilisation

1. Branche ton téléphone en USB (avec le débogage USB autorisé).
2. Lance le script :
   ```powershell
   python pronote_modder.py
   ```
3. Vérifie que ton appareil apparaît bien en vert en haut à droite (**Rafraîchir ADB** si besoin).
4. Choisis ton **thème** parmi les 10 palettes disponibles :
   - Gris Neutre (Graphite), Noir OLED Pur, Bleu Nuit (Océan), Bleu Électrique, Rose Pastel / Néon, Vert Émeraude, Violet Améthyste, Rouge Crimson, Orange Ambre, Cyan / Menthe.
5. Coche ou décoche les **options** souhaitées :
   - **Cacher la photo de profil** (remplacée par une silhouette neutre).
   - **Mettre les notes en couleur** (vert ≥ 50%, orange ≥ 35%, rouge < 35%).
   - **Masquer la bannière "Droit à la déconnexion"**.
   - **Masquer Pense-bête & "Travail à faire" / "Voir tout"**.
   - **Masquer le footer légal Index Éducation**.
   - **Header compact (`52px`) + icônes Home/Menu agrandies (`23px`)**.
   - **Sidebar épurée** (tiroir compact sans nom/lycée/dernière connexion, avec boutons **Notifications**, **Contact** et **Disconnect** en bas).
   - **Animations rapides (`120ms`)** limitées à `transform` et `opacity` pour éviter tout flash de couleur.
   - **Remplacer `moyenne :` par `moyenne ->`**.
   - **Désactiver la télémétrie Firebase / HMS**.
6. Clique sur **Compiler, Signer & Installer sur le téléphone (ADB)** : l'APK est patché, aligné, signé et installé via `adb install -r` sans perdre ta session !

---

## Fonctionnement technique

1. **Injection Cordova + InAppBrowser (`PronoteModder-mod.js`) :**
   - Applique le thème localement au démarrage et accroche `cordova.InAppBrowser.open`.
   - Sur `loadstart`, injecte immédiatement la couleur de fond pour éviter tout flash blanc/vert au changement de page.
   - Sur `loadstop`, exécute le script complet (`PronoteModder-inject.js`) qui adapte les variables CSS `--theme-*`, injecte la feuille de style et observe les mutations DOM via une microtâche (`Promise.resolve().then(...)`).
2. **Compilation & Signature :**
   - `rebuilt.apk` est copié dans `build/patched-unsigned.apk` avec les nouveaux fichiers `assets/www/js/PronoteModder-mod.js` et `assets/www/index.html`.
   - `zipalign` aligne l'APK, puis `apksigner` le signe avec `assets/PronoteModder.jks`.
   - `adb install -r build/pronote-custom.apk` met à jour l'application directement sur le téléphone.
