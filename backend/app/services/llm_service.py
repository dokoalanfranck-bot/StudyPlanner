import aiohttp
import asyncio
from typing import Optional
import os
import json

# Hugging Face API config
HF_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "hf_YOUR_API_KEY_HERE")
HF_API_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.1"

# Smart fallback responses basées sur contexte
FALLBACK_TEMPLATES = {
    # Tutoring
    "math": "Pour résoudre ce problème :\n1️⃣ Identifie ce qu'on demande\n2️⃣ Écris les données connues\n3️⃣ Choisis la formule appropriée\n4️⃣ Remplace et calcule\n\nEssaie avec ton problème! 📐",
    "science": "Petit truc pour comprendre:\n• Cherche d'abord la question principale\n• Divise le concept en petites parties\n• Fais un dessin ou un schéma\n• Teste avec des exemples\n\nTu peux me reposer si c'est pas clair! 🔬",
    "histoire": "Pour mémoriser:\n1. Comprendre le CONTEXTE (quand, où, pourquoi)\n2. Trouver les PERSONNAGES clés\n3. Noter les ÉVÉNEMENTS importants\n4. Voir les CONSÉQUENCES\n\nVeux que je te résume un peu? 📚",
    
    # Conseils d'étude
    "difficulté": "💡 Stratégie:\n• Étudie ce sujet DÉJÀ en créneaux libres\n• Fais+de breaks (5min tous les 25min)\n• Refais les exercices plusieurs fois\n• Demande de l'aide si tu bloques\n\nOn va réussir! 💪",
    "procrastination": "Pour vaincre la procrastination:\n✅ Commence par 5min seulement\n✅ Divise la tâche en mini-étapes\n✅ Récompense-toi après chaque étape\n✅ Étudie à la même heure (habitude)\n\nTu peux le faire! 🚀",
    "mémorisation": "Technique de mémorisation:\n🔁 Répétition espacée (révise après 1j, 3j, 1sem)\n📝 Écris à la main (plus efficace)\n🎨 Fais des cartes mentales\n🗣️ Explique à quelqu'un d'autre\n\nQuelle matière tu dois mémoriser? 🧠",
    "concentration": "Pour mieux te concentrer:\n🔕 Éteins ton téléphone (vraiment!)\n🎧 Mets une musique calme (or silence)\n⏱️ Fais des sessions de 25-30min\n💧 Bois de l'eau, pas de sucre\n\nTu vas être plus focus! ⚡",
}

def detect_query_type(message: str) -> str:
    """Détecte le type de question"""
    lower = message.lower()
    
    # Tutoring Math
    if any(w in lower for w in ["math", "calcul", "formule", "équation", "nombre", "géométrie", "trigonométrie", "algèbre", "dérivée", "intégrale"]):
        return "tutoring_math"
    
    # Tutoring Science (élargi)
    if any(w in lower for w in ["physique", "chimie", "atome", "réaction", "force", "photosynthèse", "biologie", "cellule", "virus", "bactérie", "acide", "base", "énergie", "molécule", "organisme", "écologie"]):
        return "tutoring_science"
    
    # Tutoring History/Geography
    if any(w in lower for w in ["histoire", "géographie", "politique", "guerre", "révolution", "empire", "roi", "reine", "période", "époque", "siècle", "civilisation"]):
        return "tutoring_history"
    
    # Tutoring French/Literature
    if any(w in lower for w in ["français", "littérature", "grammaire", "conjugaison", "poésie", "roman", "auteur", "écrivain", "style", "figure de style", "vocabulaire"]):
        return "tutoring_french"
    
    # Tutoring Languages
    if any(w in lower for w in ["anglais", "langue", "vocabulaire", "prononciation", "verbe", "traduction", "espagnol", "allemand", "italien"]):
        return "tutoring_language"
    
    # Study Advice - Difficulty
    if any(w in lower for w in ["difficile", "comprends pas", "trop dur", "compliqué", "pige pas", "pas claire", "confus", "perdu"]):
        return "advice_difficulty"
    
    # Study Advice - Motivation
    if any(w in lower for w in ["procrastine", "flemme", "paresseux", "motivé", "motivation", "envie", "pas le courage", "fatigue"]):
        return "advice_motivation"
    
    # Study Advice - Memory
    if any(w in lower for w in ["mémoriser", "retenir", "oublier", "mémorisation", "souvenir", "rappelle", "mémoire"]):
        return "advice_memory"
    
    # Study Advice - Focus
    if any(w in lower for w in ["concentr", "distrait", "focus", "attention", "déconcentr", "attention", "concentration"]):
        return "advice_focus"
    
    # Study Advice - General
    if any(w in lower for w in ["conseil", "aide", "tips", "truc", "astuce", "comment étudier", "comment apprendre", "technique"]):
        return "advice_general"
    
    return "general"


async def generate_response(
    user_message: str,
    context: str = "",
    system_prompt: str = ""
) -> str:
    """
    Générer une réponse intelligente et contextualisée
    """
    
    query_type = detect_query_type(user_message)
    
    # Essayer avec Hugging Face en premier (seulement si clé valide)
    if HF_API_KEY != "hf_YOUR_API_KEY_HERE":
        try:
            # Augmenter le prompt pour meilleure réponse
            enhanced_prompt = _enhance_prompt(user_message, query_type, system_prompt, context)
            response = await call_huggingface_api(
                user_message=user_message,
                context=context,
                system_prompt=enhanced_prompt
            )
            return response
        except Exception as e:
            print(f"HF API error: {e}, using fallback")
    
    # Utiliser fallback intelligent
    return get_smart_fallback(user_message, query_type, context)


def _enhance_prompt(message: str, query_type: str, base_prompt: str, context: str) -> str:
    """Enrichir le prompt selon le type de question"""
    
    if query_type.startswith("tutoring"):
        return f"""{base_prompt}

Tu es un excellent professeur particulier très pédagogue. 
Pour chaque concept, tu:
1. Donnes une explication simple en français
2. Fais un exemple concret et compréhensible
3. Poses une question pour vérifier la compréhension

{context}
"""
    
    elif query_type.startswith("advice"):
        return f"""{base_prompt}

Tu es un coach d'étude bienveillant et motivant.
Pour chaque conseil tu:
1. Comprends le problème de l'étudiant
2. Donnes des stratégies concrètes et testées
3. Motives l'étudiant avec un message positif

{context}
"""
    else:
        return base_prompt


async def call_huggingface_api(
    user_message: str,
    context: str = "",
    system_prompt: str = ""
) -> str:
    """Appel à l'API Hugging Face avec meilleur prompt"""
    
    prompt = f"""{system_prompt}

{context}

Utilisateur: {user_message}
Assistant:"""
    
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": 300,  # Plus long pour plus de détails
            "temperature": 0.8,
            "top_p": 0.95,
        }
    }
    
    headers = {
        "Authorization": f"Bearer {HF_API_KEY}",
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                HF_API_URL,
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    if isinstance(data, list) and len(data) > 0:
                        generated_text = data[0].get("generated_text", "")
                        if "Assistant:" in generated_text:
                            answer = generated_text.split("Assistant:")[-1].strip()
                            sentences = answer.split(".")
                            answer = (sentences[0] + ".").strip() if sentences else answer
                            return answer[:800]  # Max 800 chars
                    raise Exception("Invalid response format")
                else:
                    raise Exception(f"API returned {response.status}")
    except asyncio.TimeoutError:
        raise Exception("API timeout")
    except Exception as e:
        raise Exception(f"API call failed: {str(e)}")


def get_smart_fallback(user_message: str, query_type: str, context: str = "") -> str:
    """Réponses intelligentes basées sur le type de question"""
    lower = user_message.lower()
    
    # Tutoring Math
    if query_type == "tutoring_math":
        if "pourcentage" in lower:
            return "Calcul de pourcentage:\n20% de 50 = (20/100) × 50 = 10\n\nFormule: (pourcentage/100) × nombre\n\nEssaie avec un exemple! 📊"
        return FALLBACK_TEMPLATES.get("math", "Je peux t'aider en maths! Pose ta question spécifique! 📐")
    
    # Tutoring Science
    if query_type == "tutoring_science":
        return FALLBACK_TEMPLATES.get("science", "Pour bien comprendre la science: comprends d'abord le 'pourquoi', puis le 'comment'! 🔬")
    
    # Tutoring History
    if query_type == "tutoring_history":
        return FALLBACK_TEMPLATES.get("histoire", "En histoire, retiens toujours: QUAND, OÙ, QUI, POURQUOI et CONSÉQUENCES! 📚")
    
    # Study Advice - Difficulty
    if query_type == "advice_difficulty":
        return FALLBACK_TEMPLATES.get("difficulté", "C'est normal de trouver dur! Décompose le sujet en parties plus petites. 💪")
    
    # Study Advice - Motivation
    if query_type == "advice_motivation":
        return FALLBACK_TEMPLATES.get("procrastination", "Rappelle-toi pourquoi tu étudies! Commence petit, sans pression! 🚀")
    
    # Study Advice - Memory
    if query_type == "advice_memory":
        return FALLBACK_TEMPLATES.get("mémorisation", "La répétition est la clé! Révise après 1 jour, 3 jours, une semaine. 🧠")
    
    # Study Advice - Focus
    if query_type == "advice_focus":
        return FALLBACK_TEMPLATES.get("concentration", "Utilise la technique Pomodoro: 25min d'étude + 5min de pause! ⏱️")
    
    # General advice
    if query_type == "advice_general":
        return "Mes conseils:\n1️⃣ Étudie régulièrement (peu chaque jour > beaucoup d'un coup)\n2️⃣ Fais des pauses\n3️⃣ Teste-toi toi-même\n4️⃣ Enseigne à quelqu'un\n\nTu veux des conseils spécifiques? 📚"
    
    # Default friendly response
    return "Je suis ton assistant d'étude! 📚\n• Pose-moi des questions sur tes sujets\n• Demande-moi des conseils d'étude\n• Je peux t'aider avec tes créneaux d'étude\n\nC'est quoi ta question? 🚀"
