# Voix du narrateur (Qwen3-TTS, moteur de Voicebox)

- `narrateur.wav` + `narrateur.txt` : la référence clonée pour chaque épisode (même voix partout).
- Créée le 30/11/2026 **par description écrite** avec Qwen3-TTS VoiceDesign 1.7B (poids Apache-2.0, usage
  commercial autorisé) : aucune voix réelle copiée.
- Candidats (`candidats/`) : A = ado de 15 ans, rapide, pince-sans-rire (choisi : 6,6 % d'erreurs Whisper,
  français détecté à 100 %) ; B = jeune de 20 ans, énergique (6,6 %) ; C = 25 ans, grave et posé (14,5 %,
  « Teddy » mal prononcé). Pour changer : copier `candidats/narrateur_X.wav` sur `narrateur.wav`.
- Variables : `TTS_ENGINE=gemini` pour revenir à Gemini, `QWEN_TEMPO` (débit, défaut 1,08).
