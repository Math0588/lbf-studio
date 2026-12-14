# Voix du narrateur (Qwen3-TTS, moteur de Voicebox)

- `narrateur.wav` + `narrateur.txt` : la référence clonée pour chaque épisode (même voix partout).
- Toutes les voix ont été créées **par description écrite** avec Qwen3-TTS VoiceDesign 1.7B (poids Apache-2.0,
  usage commercial autorisé) : aucune voix réelle copiée.
- Depuis le 14/12/2026 (format court « Si X était maire ») : **F = voix de bande-annonce**, homme de 40 ans, grave
  et théâtral, chute sèche (5,7 % d'erreurs Whisper, français détecté à 100 %). Débit ×1,15 (`QWEN_TEMPO`).
- Candidats (`candidats/`), banc du 14/12 sur dfv-v101, au débit de production :
  A = ado de 15 ans, pince-sans-rire (ancien narrateur, 4,1 %, 32,7 s) ; D = présentateur de JT faussement
  sérieux (4,1 %, 39,4 s) ; E = conteuse Reels moqueuse (1,6 %, 41,8 s) ; F = bande-annonce (5,7 %, 41,0 s).
  B et C : essais du 30/11. Pour changer : copier `candidats/narrateur_X.wav` sur `narrateur.wav` (et, pour A, B
  ou C, remettre dans `narrateur.txt` le texte de `candidats/texte.txt`).
- Si le secret `ELEVENLABS_API_KEY` existe, ElevenLabs (voix Hugo) passe avant Qwen. Une narration ElevenLabs
  enregistrée à l'avance (`assets/voix/<id>.mp3`) passe avant tout.
- Variables : `TTS_ENGINE=gemini` pour revenir à Gemini, `QWEN_TEMPO` (débit).
