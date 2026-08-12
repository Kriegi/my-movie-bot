import os
import telebot
import requests

# Токен от @BotFather и ключ от кинобазы TMDB теперь скрыты
# Программа будет брать их из настроек Render (Environment Variables)
BOT_TOKEN = os.getenv("BOT_TOKEN")
TMDB_API_KEY = os.getenv("TMDB_API_KEY")

bot = telebot.TeleBot(BOT_TOKEN)
BASE_URL = "https://api.themoviedb.org/3"

def get_movie_data(title):
    # 1. Сначала ищем как фильм
    search_url = f"{BASE_URL}/search/movie"
    params = {"api_key": TMDB_API_KEY, "query": title, "language": "ru-RU"}
    response = requests.get(search_url, params=params).json()
    
    media_type = "movie"
    item = response['results'][0] if response.get('results') else None
    
    # 2. Если как фильм не нашли, ищем как сериал
    if not item:
        search_url = f"{BASE_URL}/search/tv"
        response = requests.get(search_url, params=params).json()
        if response.get('results'):
            item = response['results'][0]
            media_type = "tv"
            
    if not item:
        return None

    item_id = item['id']
    release_date = item.get('release_date', item.get('first_air_date', '0000'))
    year = int(release_date.split('-')[0]) if release_date else 0
    genre_ids = item.get('genre_ids', [])
    
    # Считаем буквенную эпоху
    if year < 1990: era = "ретро"
    elif year < 2000: era = "девяностые"
    elif year < 2010: era = "нулевые"
    elif year < 2020: era = "десятые"
    else: era = "современность"
        
    # 3. Вытягиваем ключевые слова сообщества (Keywords)
    kw_url = f"{BASE_URL}/{media_type}/{item_id}/keywords"
    kw_response = requests.get(kw_url, params={"api_key": TMDB_API_KEY}).json()
    keywords_list = kw_response.get('keywords', kw_response.get('results', []))
    
    # Проверяем, есть ли среди ключевых слов маркер "anime"
    is_anime = any(kw['name'].lower() == 'anime' for kw in keywords_list)
    is_animation = 16 in genre_ids  # 16 — это официальный ID жанра "Animation" в TMDB
    
    # Точное определение формата тайтла
    if is_animation and is_anime:
        format_tag = "аниме"
    elif is_animation:
        format_tag = "анимация"
    elif media_type == "movie":
        format_tag = "фильм"
    else:
        format_tag = "сериал"
        
    # Собираем и форматируем теги сюжета (топ-5)
    tags = []
    for kw in keywords_list:
        word = kw['name'].lower()
        if word == 'anime':  # Пропускаем сам тег "anime", так как он уже ушел в формат
            continue
        formatted_word = word.replace(" ", "_")
        tags.append(f"#{formatted_word}")
        if len(tags) >= 5:
            break
        
    # Если ключевых слов в базе нет, оставляем строчку пустой
    tags_str = " ".join(tags) if tags else "#сюжет"
    
    return f"#{format_tag} | #{era} // {tags_str}"

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "Привет! Отправь мне точное название фильма, сериала или аниме, и я выдам хэштеги по консенсусу базы TMDB.")

@bot.message_handler(func=lambda message: True)
def handle_movie(message):
    bot.send_chat_action(message.chat.id, 'typing')
    result = get_movie_data(message.text)
    if result:
        bot.reply_to(message, result)
    else:
        bot.reply_to(message, "Не удалось найти этот тайтл в глобальной базе данных.")

bot.infinity_polling()
