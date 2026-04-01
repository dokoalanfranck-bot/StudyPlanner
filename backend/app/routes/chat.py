from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import json

from ..models import User, ChatMessage, UserPreference, CourseSchedule
from ..database import get_db
from ..auth import get_current_user
from ..services.llm_service import generate_response

router = APIRouter(prefix="/api/chat", tags=["chat"])


class MessageCreate(BaseModel):
    content: str
    schedule_id: Optional[str] = None


class MessageResponse(BaseModel):
    id: str
    user_message: str
    bot_response: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    message: str
    suggestions: Optional[List[str]] = None


# System prompt pour le chatbot
SYSTEM_PROMPT = """Tu es un assistant étudiant bienveillant et motivant pour une app de planning d'étude.

Ton rôle:
1. Aider à utiliser l'app (créer schedules, générer plans, etc.)
2. Expliquer les concepts d'étude
3. Donner des conseils et de la motivation
4. Répondre aux questions sur les sujets
5. Adapter aux préférences et au schedule de l'utilisateur si fournis

Sois:
- Amical et encourageant
- Concis (max 2-3 phrases)
- Pratique et actionnable
- En français

Si l'utilisateur demande quelque chose outside de ton scope, le dire poliment."""


@router.post("/message")
async def send_message(
    msg: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Envoyer un message au chatbot et recevoir une réponse"""
    try:
        # Récupérer contexte utilisateur
        try:
            prefs = db.query(UserPreference).filter_by(user_id=current_user.id).first()
            schedule = None
            if msg.schedule_id:
                schedule = db.query(CourseSchedule).filter_by(id=msg.schedule_id, user_id=current_user.id).first()

            # Construire contexte pour l'IA
            courses_count = len(schedule.courses) if schedule and schedule.courses else 0
            context = f"""Contexte utilisateur:
- Email: {current_user.email}
- Heure étude: {prefs.study_start_time if prefs else '08:00'} à {prefs.study_end_time if prefs else '20:00'}
- Cours: {courses_count}
"""
        except Exception as ctx_err:
            print(f"Context error: {ctx_err}")
            context = f"Utilisateur: {current_user.email}"
        
        # Générer réponse via Hugging Face (avec fallback)
        try:
            bot_response = await generate_response(
                user_message=msg.content,
                context=context,
                system_prompt=SYSTEM_PROMPT
            )
        except Exception as llm_err:
            print(f"LLM error: {llm_err}")
            # Fallback sans IA
            from app.services.llm_service import get_fallback_response
            bot_response = get_fallback_response(msg.content)
        
        # Sauvegarder le message
        try:
            chat_msg = ChatMessage(
                user_id=current_user.id,
                user_message=msg.content,
                bot_response=bot_response,
                schedule_id=msg.schedule_id if msg.schedule_id else None
            )
            db.add(chat_msg)
            db.commit()
            db.refresh(chat_msg)
        except Exception as db_err:
            print(f"DB error: {db_err}")
            db.rollback()

        return {
            "message": bot_response,
            "suggestions": get_suggestions(msg.content)
        }
    except Exception as e:
        print(f"Send message error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur: {str(e)}"
        )


@router.get("/history")
async def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 50
):
    """Récupérer l'historique de chat"""
    messages = db.query(ChatMessage).filter_by(
        user_id=current_user.id
    ).order_by(ChatMessage.created_at.desc()).limit(limit).all()
    
    return [
        {
            "id": m.id,
            "user_message": m.user_message,
            "bot_response": m.bot_response,
            "created_at": m.created_at
        }
        for m in reversed(messages)
    ]


@router.delete("/history/{message_id}")
async def delete_message(
    message_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Supprimer un message du chat"""
    msg = db.query(ChatMessage).filter_by(id=message_id, user_id=current_user.id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    
    db.delete(msg)
    db.commit()
    return {"ok": True}


def get_suggestions(user_message: str) -> List[str]:
    """Générer des suggestions de suivi basées sur le message"""
    lower = user_message.lower()
    
    if any(word in lower for word in ["comment", "créer", "comment ça marche", "aide"]):
        return ["📚 Voir tutoriel complet", "❓ FAQ", "🎓 Conseils étude"]
    elif any(word in lower for word in ["générer", "planning", "schedule"]):
        return ["⏰ Ajuster horaires", "📖 Ajouter cours", "🎯 Voir mon plan"]
    elif any(word in lower for word in ["difficile", "comprendre", "expliquer"]):
        return ["📝 Exemple détaillé", "🔗 Ressources", "💡 Autre explication"]
    else:
        return ["➕ Ajouter contexte", "📋 Voir infos", "💬 Continuer"]
