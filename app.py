import streamlit as st
import os
import base64
# Убедитесь, что библиотеки установлены: pip install google-genai pillow
from google import genai
from google.genai import types
from PIL import Image

# --- 1. Настройка страницы ---
st.set_page_config(page_title="Bilge AI", page_icon="🦅", layout="centered")

# --- 2. Функция для подключения логотипа (Base64) ---
def get_base64_of_bin_file(bin_file):
    with open(bin_file, 'rb') as f:
        data = f.read()
    return base64.b64encode(data).decode()

# Проверяем наличие логотипа (поддерживаем и png, и jpg)
logo_filename = "logo.png"
if not os.path.exists(logo_filename) and os.path.exists("logo.jpg"):
    logo_filename = "logo.jpg"

logo_base64 = None

if os.path.exists(logo_filename):
    encoded_logo = get_base64_of_bin_file(logo_filename)
    logo_base64 = f"data:image/png;base64,{encoded_logo}"
else:
    st.sidebar.error(f"❌ Файл логотипа (logo.png или logo.jpg) не найден в папке проекта!")

# --- 3. ОБНОВЛЕННЫЙ CSS ---
css_code = f"""
    <style>
    /* Глобальные настройки фона и текста в черно-синем стиле */
    .stApp {{
        background: linear-gradient(180deg, #001f3f 0%, #050505 100%);
        color: #ffffff !important;
    }}

    h1, h2, h3, p, span, label {{
        color: #ffffff !important;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }}

    /* СТИЛИЗАЦИЯ ЗАГОЛОВКА */
    .bilge-header-container {{
        display: flex;
        align-items: center;
        gap: 20px;
        margin-bottom: 5px;
        margin-top: -30px;
    }}

    /* КОНТЕЙНЕР ЛОГОТИПА БЕЗ РАМОК И КРУГОВ */
    .bilge-logo-wrapper {{
        border: none !important; 
        background: transparent !important; 
        box-shadow: none !important; 
        display: flex;
        justify-content: center;
        align-items: center;
        width: 120px; 
        height: 120px;
        overflow: hidden;
    }}

    .bilge-logo-image {{
        background-image: url("{logo_base64 if logo_base64 else ''}");
        background-size: contain; 
        background-position: center;
        background-repeat: no-repeat;
        width: 100%;
        height: 100%;
        image-rendering: pixelated; 
        image-rendering: crisp-edges; 
        border-radius: 0 !important; 
    }}
    
    { '' if logo_base64 else '.bilge-logo-image::before { content: "🦅"; font-size: 60px; display: flex; justify-content: center; align-items: center; height: 100%; }' }

    .bilge-title {{
        font-size: 3.5rem;
        font-weight: 700;
        margin: 0;
    }}

    /* Стили полей ввода и сообщений */
    .stChatInput textarea {{
        background-color: #1a1a1a !important;
        color: #ffffff !important;
        border: 1px solid #00AFCA !important;
    }}

    .st-emotion-cache-1c7n2ka {{ 
        background-color: #003366 !important;
        border-left: 5px solid #00AFCA !important; 
    }}
    
    .st-emotion-cache-v06y8s {{
        background-color: #262626 !important;
    }}

    [data-testid="stSidebar"] {{
        background-color: #001529;
        border-right: 1px solid #00AFCA;
    }}
    
    .stSpinner i {{
        color: #00AFCA !important;
    }}
    </style>
"""
st.markdown(css_code, unsafe_allow_html=True)

# --- 4. ОТОБРАЖЕНИЕ ЗАГОЛОВКА ---
st.markdown(f"""
    <div class="bilge-header-container">
        <div class="bilge-logo-wrapper">
            <div class="bilge-logo-image"></div>
        </div>
        <div class="bilge-title">Bilge AI</div>
    </div>
""", unsafe_allow_html=True)

st.caption("🦅 Ваша мультимодальная интеллектуальная система | Курсовая работа")

# --- 5. ЛОГИКА ЧАТА (ВКЛЮЧЕН АНАЛИЗ МУЛЬТИМЕДИА) ---

# Получаем API_KEY из переменных окружения или Streamlit secrets
if "GEMINI_API_KEY" in st.secrets:
    API_KEY = st.secrets["GEMINI_API_KEY"]
else:
    API_KEY = os.getenv("GEMINI_API_KEY")
    
if not API_KEY:
    st.error("❌ API ключ не найден! Пожалуйста, установите переменную окружения GEMINI_API_KEY или добавьте её в Streamlit Secrets.")

with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/d/d3/Flag_of_Kazakhstan.svg", width=100)
    st.header("🦅 О проекте")
    st.markdown("""
    **Bilge** (с тюрк. «Мудрый») — это мультимодальный ИИ-ассистент, разработанный в рамках курсового проектирования.
    """)
    st.success("✅ Анализ мультимедиа включен. Вы можете загружать изображения для анализа.")
    
    # Добавляем виджет загрузки изображения в боковую панель
    uploaded_file = st.file_uploader("📸 Загрузить изображение для анализа:", type=["png", "jpg", "jpeg"])
    if uploaded_file:
        st.image(uploaded_file, caption="Загруженное изображение", use_container_width=True)

# История сообщений
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Поле ввода текста
if user_input := st.chat_input("Напишите Bilge или спросите об изображении..."):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Bilge анализирует данные..."):
            try:
                # Инициализация клиента Gemini
                client = genai.Client(api_key=API_KEY)
                
                # Формируем список контента для отправки в модель
                # Модель принимает массив, где могут одновременно находиться и текст, и картинки
                contents_payload = []
                
                # Если пользователь загрузил изображение, открываем его через PIL и добавляем в запрос
                if uploaded_file:
                    img = Image.open(uploaded_file)
                    contents_payload.append(img)
                
                # Добавляем текстовый вопрос пользователя
                contents_payload.append(user_input)
                
                # Запрос к мультимодальной модели Gemini 2.5 Flash
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=contents_payload,
                    config=types.GenerateContentConfig(
                        system_instruction=(
                            "Твое имя — Bilge. Ты — мудрый ассистент. "
                            "Ты умеешь анализировать как текст, так и загруженные пользователем изображения. "
                            "Давай развернутые, умные и точные ответы на основе предоставленных данных."
                        ),
                        temperature=0.7
                    )
                )
                ai_response = response.text
                
                # Вывод ответа в чат
                st.markdown(ai_response)
                st.session_state.messages.append({"role": "assistant", "content": ai_response})
                
            except Exception as e:
                st.error(f"Ошибка: {str(e)}")