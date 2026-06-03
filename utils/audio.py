# utils/audio.py
import os
import tempfile
from typing import Optional


def generate_audio(text: str, language: str = 'zh') -> Optional[str]:
    """Генерация аудиофайла произношения через gTTS"""
    try:
        from gtts import gTTS
        
        tts = gTTS(text=text, lang=language, slow=False)
        
        fd, filepath = tempfile.mkstemp(suffix='.mp3')
        os.close(fd)
        
        tts.save(filepath)
        return filepath
        
    except ImportError:
        print("gTTS не установлен. Установите: pip install gTTS")
        return None
    except Exception as e:
        print(f"Ошибка генерации аудио: {e}")
        return None


def cleanup_audio(filepath: str):
    """Удаление временного аудиофайла"""
    try:
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
    except Exception:
        pass