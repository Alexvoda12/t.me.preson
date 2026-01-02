import json
import logging
import os
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes, CommandHandler
from typing import Dict, Any

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен вашего бота (замените на свой)
BOT_TOKEN = "8532026095:AAHLtyHmFNsGPV11isS1YfYf6L7f6vwb1Iw"

# Имя файла для хранения данных
GROUPS_FILE = "groups_data.json"

# Загружаем группы из файла при старте
def load_groups() -> Dict[str, str]:
    """Загружает группы из файла"""
    try:
        if os.path.exists(GROUPS_FILE):
            with open(GROUPS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"Загружено {len(data)} групп из файла")
                return data
    except Exception as e:
        logger.error(f"Ошибка при загрузке групп из файла: {e}")
    return {}

def save_groups(groups: Dict[str, str]) -> None:
    """Сохраняет группы в файл"""
    try:
        with open(GROUPS_FILE, 'w', encoding='utf-8') as f:
            json.dump(groups, f, ensure_ascii=False, indent=2)
        logger.debug(f"Сохранено {len(groups)} групп в файл")
    except Exception as e:
        logger.error(f"Ошибка при сохранении групп в файл: {e}")

# Инициализируем словарь групп
groups = load_groups()

def escape_markdown_v2(text: str) -> str:
    """Экранирует специальные символы для MarkdownV2"""
    if not text:
        return ""
    
    # Список символов, которые нужно экранировать в MarkdownV2
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    
    # Экранируем каждый символ
    escaped = ''
    for char in text:
        if char in escape_chars:
            escaped += '\\' + char
        else:
            escaped += char
    
    return escaped

def format_message_for_log(message_data: dict) -> str:
    """Форматирует сообщение для отправки с MarkdownV2"""
    lines = []
    
    # Заголовок
    lines.append("📊 *Информация о сообщении*")
    lines.append("")
    
    # Основная информация
    if 'date' in message_data:
        lines.append(f"🕒 *Дата/время:* `{escape_markdown_v2(str(message_data['date']))}`")
    
    if 'chat_id' in message_data:
        lines.append(f"📍 *ID чата:* `{escape_markdown_v2(str(message_data['chat_id']))}`")
    
    if 'chat_type' in message_data:
        chat_type_text = message_data['chat_type']
        if chat_type_text in ['group', 'supergroup']:
            lines.append(f"👥 *Тип чата:* Группа")
            if 'chat_title' in message_data:
                lines.append(f"📛 *Название группы:* {escape_markdown_v2(message_data['chat_title'])}")
        elif chat_type_text == 'private':
            lines.append(f"👤 *Тип чата:* Личный чат")
            if 'user_name' in message_data:
                lines.append(f"💬 *Чат с:* {escape_markdown_v2(message_data['user_name'])}")
    
    if 'user_id' in message_data:
        lines.append(f"👤 *ID пользователя:* `{escape_markdown_v2(str(message_data['user_id']))}`")
    
    if 'full_name' in message_data:
        lines.append(f"📛 *Имя:* {escape_markdown_v2(message_data['full_name'])}")
    
    if 'username' in message_data and message_data['username']:
        lines.append(f"📱 *Username:* @{escape_markdown_v2(message_data['username'])}")
    
    # Тип сообщения
    if 'message_type' in message_data:
        lines.append("")
        msg_type = message_data['message_type']
        lines.append(f"📝 *Тип:* {escape_markdown_v2(msg_type)}")
        
        if 'content' in message_data:
            lines.append(f"💬 *Содержимое:* {escape_markdown_v2(message_data['content'])}")
        elif 'details' in message_data:
            for detail in message_data['details']:
                lines.append(f"   {detail}")
    
    return "\n".join(lines)

async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает ВСЕ сообщения в чате"""
    global groups
    
    # Проверяем, что это сообщение (а не редактирование или что-то другое)
    if not update.message:
        return
    
    user = update.effective_user
    chat = update.effective_chat
    message = update.message
    
    print("\n" + "="*60)
    print(f"🕒 Дата/время: {message.date}")
    print(f"📍 ID чата: {chat.id}")
    
    # Обновляем информацию о чате
    chat_key = f'`{chat.id}`'
    if chat.type in ['group', 'supergroup']:
        groups[chat_key] = chat.title if chat.title else 'Без названия'
    else:
        groups[chat_key] = f'@{user.username}' if user and user.username else f'Пользователь {user.id}'
    
    # Сохраняем изменения в файл
    save_groups(groups)
    
    print(f"Обновлено: {len(groups)} групп сохранено в файл")
    
    # Создаем словарь для данных сообщения
    message_data = {
        'date': str(message.date),
        'chat_id': str(chat.id),
        'chat_type': chat.type
    }
    
    if chat.type in ['group', 'supergroup']:
        print(f"👥 Тип чата: Группа")
        chat_title = chat.title if chat.title else 'Без названия'
        print(f"📛 Название группы: {chat_title}") 
        message_data['chat_title'] = chat_title
    elif chat.type == 'private':
        print(f"👤 Тип чата: Личный чат")
        user_name = user.first_name if user else 'Неизвестно'
        print(f"💬 Чат с: {user_name}")
        message_data['user_name'] = user_name
        
        # Обработка команды для отправки сообщения (если текст начинается с ID)
        if message.text:
            parts = message.text.split('\n')
            if len(parts) >= 2 and not parts[0].startswith('/'):
                try:
                    await context.bot.send_message(
                        chat_id=int(parts[0].strip()),
                        text='\n'.join(parts[1:])
                    )
                    await context.bot.send_message(
                        chat_id='8373408145',
                        text=f'Сообщение отправлено текст: {'\n'.join(parts[1:])}',
                        parse_mode='MarkdownV2'
                    )
                except Exception as e:
                    logger.error(f"Ошибка отправки сообщения: {e}")
    else:
        print(f"💬 Тип чата: {chat.type}")
    
    if user:
        print(f"👤 ID пользователя: {user.id}")
        full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
        print(f"📛 Имя: {full_name}")
        
        message_data['user_id'] = str(user.id)
        message_data['full_name'] = full_name
        
        if user.username:
            print(f"📱 Username: @{user.username}")
            message_data['username'] = user.username
    
    # Определяем тип сообщения и собираем данные
    if message.text:
        print(f"📝 Тип: Текстовое сообщение")
        print(f"💬 Текст: {message.text}")
        message_data['message_type'] = "Текстовое сообщение"
        message_data['content'] = message.text[:500] + ("..." if len(message.text) > 500 else "")
        
    elif message.photo:
        print(f"🖼️ Тип: Фото")
        print(f"📊 Размеры: {len(message.photo)} варианта(ов)")
        message_data['message_type'] = "Фото"
        details = []
        details.append(f"📊 *Размеры:* `{len(message.photo)}` варианта\\(ов\\)")
        if message.caption:
            print(f"📋 Подпись: {message.caption}")
            details.append(f"📋 *Подпись:* {escape_markdown_v2(message.caption)}")
        message_data['details'] = details
        
    elif message.video:
        print(f"🎥 Тип: Видео")
        message_data['message_type'] = "Видео"
        details = []
        if hasattr(message.video, 'duration'):
            print(f"⏱️ Длительность: {message.video.duration} сек.")
            details.append(f"⏱️ *Длительность:* `{message.video.duration}` сек\\.")
        if message.caption:
            print(f"📋 Подпись: {message.caption}")
            details.append(f"📋 *Подпись:* {escape_markdown_v2(message.caption)}")
        message_data['details'] = details
        
    elif message.document:
        print(f"📎 Тип: Документ")
        print(f"📄 Имя файла: {message.document.file_name}")
        print(f"📦 MIME тип: {message.document.mime_type}")
        message_data['message_type'] = "Документ"
        details = []
        details.append(f"📄 *Имя файла:* {escape_markdown_v2(message.document.file_name)}")
        details.append(f"📦 *MIME тип:* {escape_markdown_v2(message.document.mime_type)}")
        message_data['details'] = details
        
    elif message.audio:
        print(f"🎵 Тип: Аудио")
        message_data['message_type'] = "Аудио"
        details = []
        if message.audio.title:
            print(f"🎵 Название: {message.audio.title}")
            details.append(f"🎵 *Название:* {escape_markdown_v2(message.audio.title)}")
        if message.audio.performer:
            print(f"👨‍🎨 Исполнитель: {message.audio.performer}")
            details.append(f"👨🎨 *Исполнитель:* {escape_markdown_v2(message.audio.performer)}")
        if hasattr(message.audio, 'duration'):
            print(f"⏱️ Длительность: {message.audio.duration} сек.")
            details.append(f"⏱️ *Длительность:* `{message.audio.duration}` сек\\.")
        message_data['details'] = details
        
    elif message.voice:
        print(f"🎤 Тип: Голосовое сообщение")
        print(f"⏱️ Длительность: {message.voice.duration} сек.")
        message_data['message_type'] = "Голосовое сообщение"
        details = [f"⏱️ *Длительность:* `{message.voice.duration}` сек\\."]
        message_data['details'] = details
        
    elif message.sticker:
        print(f"😀 Тип: Стикер")
        message_data['message_type'] = "Стикер"
        details = []
        if message.sticker.emoji:
            print(f"😊 Emoji: {message.sticker.emoji}")
            details.append(f"😊 *Emoji:* {escape_markdown_v2(message.sticker.emoji)}")
        if message.sticker.set_name:
            print(f"📚 Набор: {message.sticker.set_name}")
            details.append(f"📚 *Набор:* {escape_markdown_v2(message.sticker.set_name)}")
        message_data['details'] = details
        
    else:
        print(f"❓ Тип: Неизвестный тип сообщения")
        message_data['message_type'] = "Неизвестный тип"
    
    # Форматируем и отправляем сообщение
    formatted_text = format_message_for_log(message_data)
    
    try:
        await context.bot.send_message(
            chat_id='8373408145',
            text=formatted_text,
            parse_mode='MarkdownV2'
        )
    except Exception as e:
        logger.error(f"Ошибка при отправке с MarkdownV2: {e}")
        # Отправляем без форматирования
        clean_text = formatted_text.replace('*', '').replace('_', '').replace('`', '').replace('\\', '')
        await context.bot.send_message(
            chat_id='8373408145',
            text=clean_text
        )
    
    print("="*60)

async def send_all_groups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправляет список всех групп, где находится бот"""
    global groups
    
    # Создаем форматированное сообщение
    lines = []
    lines.append("📋 *Список всех групп, где находится бот:*")
    lines.append("")
    
    if not groups:
        lines.append("ℹ️ *Бот пока не добавлен ни в одну группу*")
    else:
        lines.append(f"📊 *Всего групп:* `{len(groups)}`")
        lines.append("")
        
        for chat_id, chat_name in groups.items():
            # Убираем обратные кавычки из ID для отображения
            clean_id = chat_id.strip('`')
            lines.append(f"• *ID:* `{clean_id}`")
            lines.append(f"  *Название:* {escape_markdown_v2(str(chat_name))}")
            lines.append("")
    
    formatted_text = "\n".join(lines)
    
    try:
        await context.bot.send_message(
            chat_id='8373408145',
            text=formatted_text,
            parse_mode='MarkdownV2'
        )
    except Exception as e:
        logger.error(f"Ошибка при отправке с MarkdownV2: {e}")
        # Отправляем без форматирования
        clean_text = formatted_text.replace('*', '').replace('_', '').replace('`', '').replace('\\', '')
        await context.bot.send_message(
            chat_id='8373408145',
            text=clean_text
        )

async def clear_groups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Очищает список групп (команда /clear)"""
    global groups
    
    groups.clear()
    save_groups(groups)
    
    await context.bot.send_message(
        chat_id='8373408145',
        text="✅ *Список групп очищен*",
        parse_mode='MarkdownV2'
    )

async def handle_edited_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обрабатывает отредактированные сообщения"""
    if not update.edited_message:
        return
    
    message = update.edited_message
    user = update.effective_user
    
    print("\n" + "="*60)
    print(f"✏️ ОТРЕДАКТИРОВАНО СООБЩЕНИЕ")
    print(f"🕒 Дата редактирования: {message.edit_date}")
    print(f"👤 Пользователь: {user.first_name if user else 'Неизвестно'}")
    
    if message.text:
        print(f"💬 Новый текст: {message.text}")
    elif message.caption:
        print(f"📋 Новая подпись: {message.caption}")
    
    print("="*60)

def main():
    """Запуск бота"""
    try:
        # Создаем приложение
        application = Application.builder().token(BOT_TOKEN).build()
        
        # Добавляем обработчики для ВСЕХ сообщений
        application.add_handler(CommandHandler("all", send_all_groups))
        application.add_handler(CommandHandler("clear", clear_groups))
        application.add_handler(MessageHandler(filters.ALL, handle_all_messages))
        
        # Обработчик для отредактированных сообщений
        application.add_handler(MessageHandler(filters.UpdateType.EDITED_MESSAGE, handle_edited_messages))
        
        print("🤖 Бот запущен и готов к работе!")
        print(f"📂 Загружено {len(groups)} групп из файла")
        print("📢 Он будет выводить ВСЕ сообщения из групп, где он находится")
        print("👂 Ожидание сообщений...")
        print("⏸️  Для остановки нажмите Ctrl+C\n")
        print("="*60)
        
        # Запускаем бота
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=False,
            close_loop=False
        )
        
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        logger.error(f"Ошибка: {e}")

if __name__ == "__main__":
    main()